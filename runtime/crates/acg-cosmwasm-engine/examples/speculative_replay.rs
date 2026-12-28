//! Exercise the real receipt validator with a small native contract and a serial oracle.
use acg_cosmwasm_engine::{
    Address, BlockContext, CanonicalTransaction, CanonicalTxDisposition, CosmWasmEngine,
    ExecutionRequest, NativeCallContext, NativeContract, TransactionId,
};
use cosmwasm_std::{Binary, Empty, Env, MessageInfo, Response};
use std::{error::Error, sync::Arc};

struct Registers;

impl NativeContract for Registers {
    fn instantiate(
        &self,
        ctx: &mut NativeCallContext,
        _: Env,
        _: MessageInfo,
        _: Binary,
    ) -> Result<Response<Empty>, String> {
        ctx.storage_set(b"x", b"10");
        Ok(Response::new())
    }

    fn execute(
        &self,
        ctx: &mut NativeCallContext,
        _: Env,
        _: MessageInfo,
        msg: Binary,
    ) -> Result<Response<Empty>, String> {
        match msg.as_slice() {
            b"x=15" => ctx.storage_set(b"x", b"15"),
            b"y=30" => ctx.storage_set(b"y", b"30"),
            b"z=x" => {
                let x = ctx.storage_get(b"x").ok_or("missing x")?;
                ctx.storage_set(b"z", x.clone());
                return Ok(Response::new().set_data(x));
            }
            _ => return Err("unknown register operation".into()),
        }
        Ok(Response::new())
    }

    fn query(&self, _: &mut NativeCallContext, _: Env, _: Binary) -> Result<Binary, String> {
        Err("no queries".into())
    }
}

fn setup() -> Result<(CosmWasmEngine, Address), Box<dyn Error>> {
    let engine = CosmWasmEngine::try_new(Default::default())?;
    let code = engine.register_native("registers", Arc::new(Registers))?;
    let address = engine
        .instantiate(
            TransactionId(0),
            BlockContext::default(),
            Address::from("alice"),
            code,
            None,
            "registers".into(),
            vec![],
            Binary::default(),
        )?
        .contract;
    Ok((engine, address))
}

fn main() -> Result<(), Box<dyn Error>> {
    let (engine, contract) = setup()?;
    let (serial, reference) = setup()?;
    assert_eq!(contract, reference);
    let operations = ["x=15", "y=30", "z=x"];
    let mut block = Vec::new();
    let mut expected = Vec::new();
    let mut receipts = Vec::new();
    let snapshot = engine.snapshot();
    for (i, op) in operations.iter().enumerate() {
        let context = BlockContext {
            transaction_index: Some(i as u32),
            ..Default::default()
        };
        let request = ExecutionRequest::Execute {
            transaction_id: TransactionId(i as u64 + 1),
            sender: Address::from("alice"),
            contract: contract.clone(),
            funds: vec![],
            msg: Binary::from(op.as_bytes()),
        };
        expected.push(serial.execute_request(context.clone(), request.clone())?);
        // T2 is absent from the candidate block. T3 sees x before T1 commits.
        if i != 1 {
            receipts.push(engine.execute_speculative(
                &snapshot,
                context.clone(),
                request.clone(),
            )?);
        }
        block.push(CanonicalTransaction::new(context, request));
    }
    assert!(snapshot.same_world_state(&engine.snapshot()));
    let result = engine.execute_canonical_with_speculation(block, receipts)?;
    assert_eq!(result.transactions.len(), operations.len());
    use CanonicalTxDisposition::{Canonical, Replayed, ReusedSpeculative};
    for (i, tx) in result.transactions.into_iter().enumerate() {
        assert_eq!(tx.disposition, [ReusedSpeculative, Canonical, Replayed][i]);
        let actual = tx.result?;
        assert_eq!(actual.events, expected[i].events);
        assert_eq!(actual.data, expected[i].data);
        println!("T{} {}: {:?}", i + 1, operations[i], tx.disposition);
    }
    assert!(engine.snapshot().same_world_state(&serial.snapshot()));
    let z = engine.raw_storage(&contract, b"z").ok_or("missing z")?;
    assert_eq!(z, b"15");
    println!(
        "z = {}. State, events and data match serial execution.",
        std::str::from_utf8(&z)?
    );
    Ok(())
}

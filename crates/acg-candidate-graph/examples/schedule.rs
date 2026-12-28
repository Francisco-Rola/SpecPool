//! Schedule three calls to one contract using the checked-in ConflictLab profile.
use std::{error::Error, hint::black_box, time::Instant};

use acg_candidate_graph::{CandidateGraphBuilder, CandidateTransaction, RiskBoundedScheduler};
use acg_core::{ContractCodeHash, InstanceId, RuntimeId, TxId, TxIndex};
use acg_predicate::InputBindings;
use acg_profile_graph::{ProfileGraph, ProfileGraphArtifact};
use acg_symbolic_json::{normalize_document, parse_slice, IngestionContext};
use serde_json::json;

fn main() -> Result<(), Box<dyn Error>> {
    let source = include_bytes!("../../../benchmarks/symbolic/conflictlab.symbolic.json");
    // Fixture identity only. No Wasm binary is loaded by the planner.
    let context = IngestionContext::new(RuntimeId::new("cosmwasm")?, ContractCodeHash([9; 32]), 1);
    let profiles = normalize_document(parse_slice(source)?, &context)?;
    let artifact = ProfileGraphArtifact::compile(profiles, &Default::default())?;
    let graph = ProfileGraph::load(artifact, Default::default())?;
    let credit = graph
        .profiles()
        .iter()
        .find(|p| p.definition.entrypoint_name == "execute::Credit")
        .ok_or("missing Credit profile")?;
    let accounts = ["alice", "alice", "bob"];
    let calls = accounts
        .iter()
        .enumerate()
        .map(|(i, account)| CandidateTransaction {
            tx_id: TxId(i as u64 + 1),
            predicted_position: i as u32,
            inclusion_probability: 1.0,
            profile_id: credit.id,
            instance_id: InstanceId(1),
            input_bindings: InputBindings::from_value(json!({"account":account})),
            estimated_execution_cost: 1,
        })
        .collect();
    let candidate = CandidateGraphBuilder::new(&graph).build(calls)?;
    let scheduler = RiskBoundedScheduler::new(Default::default())?;
    let plan = scheduler.schedule(&candidate)?;
    plan.validate_against(&candidate, scheduler.config())?;
    for (i, account) in accounts.iter().enumerate() {
        let level = plan
            .wave_for(TxIndex(i as u32))
            .ok_or("unscheduled transaction")?;
        println!("T{} credit {account}: level {level}", i + 1);
        assert_eq!(level, [0, 1, 0][i]);
    }
    if let Some(arg) = std::env::args().nth(1) {
        let rounds = arg.parse::<std::num::NonZeroU32>()?.get();
        let start = Instant::now();
        for _ in 0..rounds {
            black_box(scheduler.schedule(black_box(&candidate))?);
        }
        let elapsed = start.elapsed();
        println!(
            "{rounds} scheduler calls on the same three transactions: {elapsed:?} total, {:?} mean",
            elapsed / rounds
        );
    }
    Ok(())
}

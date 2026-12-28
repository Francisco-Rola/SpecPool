# Execution runtime

From the repository root, `make demo` runs the [three-transaction example](crates/acg-cosmwasm-engine/examples/speculative_replay.rs)
against the Rust engine. Use `make test-runtime` for this Cargo workspace.

| Responsibility | Crates |
| --- | --- |
| Transactions, snapshots, MVCC and replay | [CosmWasm engine](crates/acg-cosmwasm-engine/src/) |
| Candidate admission and decided blocks | [Validator simulation](crates/acg-validator-sim/src/) |
| Convert observations into scheduling inputs | [Adapter](crates/acg-cosmwasm-adapter/src/) and [runtime feedback](crates/acg-runtime-feedback/src/) |
| Pass plans and feedback across the C ABI | [Wasmd scheduler bridge](crates/acg-wasmd-scheduler-ffi/) |
| Controlled workloads and baselines | [Harness](crates/acg-benchmark-harness/src/), [MiniWarehouse](crates/acg-miniwarehouse-workload/src/) and [native trace executor](crates/acg-vegeta-native-s3-executor/src/) |
| Experiment records and acceptance checks | [Evaluation](crates/acg-evaluation/src/) |

The [Wasmd evaluator](../benchmarks/cosmos-wasmd-blockstm-s3/) has a separate
Go storage and validation implementation. Use `make test-integration` to
exercise its Rust bridge. See [correctness](../docs/correctness.md) for
different failure and ordering assumptions in the two environments.

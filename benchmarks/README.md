# Contracts, profiles and evaluators

Use [the experiment index](../evaluation/README.md) to select a workflow.
This directory contains its inputs and the two Go evaluators.

| Location | Purpose |
| --- | --- |
| [contracts](contracts/) | CosmWasm contract workspace with synthetic fixtures and native workload ports |
| [symbolic](symbolic/) | Access profiles consumed by the planner, including [source provenance](symbolic/native-s3/README.md) |
| [corpora](corpora/) | Trace preparation notes and local inputs, with generated data excluded from Git |
| [cosmos-blockstm-s3](cosmos-blockstm-s3/) | Cosmos SDK access replay |
| [cosmos-wasmd-blockstm-s3](cosmos-wasmd-blockstm-s3/) | Wasmd contract execution, Rust planner integration, validation and comparisons |

Run `make test-contracts` for the Rust packages and `make test-integration`
for both Go modules. Preserve frozen contract source hashes and line windows.
Current ConflictLab grids live in [evaluation](../evaluation/grids/conflictlab/).
Historical regression matrices live in [test fixtures](../tools/tests/fixtures/conflictlab/).

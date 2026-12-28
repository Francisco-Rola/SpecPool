# Validation

Use [development](docs/development.md) for toolchains and setup. Run commands
from the repository root with the Python environment activated.

| Goal | Command |
| --- | --- |
| Check scheduling and serial equivalence on two small fixtures | `make smoke` |
| Verify Rust formatting, Clippy and script syntax | `make check` |
| Run all groups, including the linked Wasmd bridge | `make test` |
| Run the same suite with smaller build jobs and test debug information disabled | `make test-low-memory` |
| See the individual groups | `make help` |

The repository gate uses `bash scripts/test-all.sh`. A successful smoke test
covers only the examples. The full gate includes S1, S3 and S4 manifest
checks but does not require the external trace bundles or reproduce figures.

See [correctness](docs/correctness.md) for the invariant-to-test map and
[reproduction](docs/reproducibility.md) for experiments. Historical S4 family
review instructions live with the [workload tools](tools/vegeta/s4-closure.md).

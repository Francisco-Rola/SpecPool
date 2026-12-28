# Workload and analysis tools

Start an experiment through the [evaluation index](../evaluation/README.md).
Use this directory when preparing input data, validating a translation or
debugging an experiment.

| Location | Role |
| --- | --- |
| [vegeta](vegeta/README.md) | Trace collection, classification, native translation, validation and summaries |
| [internal](internal/) | Manifest generation, calibration checks, aggregation and diagnostics |
| [legacy-scripts](legacy-scripts/README.md) | Helpers retained for current wrappers and regression fixtures |
| [tests](tests/) | Python unit tests and deterministic fixtures |

Run `make test-tooling` at the repository root to verify scripts, profiles
and both Python test suites. See the [S4 closure notes](vegeta/s4-closure.md)
for historical family review steps. These require prepared inputs.

# SpecPool (Extended)

A speculative execution engine for CosmWasm smart contracts. It starts work
before consensus fixes the transaction order, then checks each transaction’s
reads against the state left by earlier transactions. If a read is stale, the
engine reruns that transaction.

This repository extends [SpecPool: Storage-Layer Speculation for Parallel Smart Contract Execution](https://ieeexplore.ieee.org/abstract/document/11619058),
published at **IEEE ICDCS 2026**.

## What changed

The original SpecPool algorithm groups transactions that touch the same
contract. Two transfers through a token contract can still access entirely
different accounts. The extension uses an **Adaptive Conflict Graph (ACG)**
to predict dependencies from storage access profiles and call arguments.
Runtime feedback refines those predictions for later blocks.

**Francisco Rola** implemented the extension, including the Rust scheduler and
execution engine, the Go integration with Wasmd, and the Python evaluation tools.

[Quick start](#try-it-locally) · [Code tour](#read-the-implementation) · [Architecture](docs/architecture.md) · [Experiments](evaluation/README.md)

## Try it locally

From the repository root on Linux, use rustup with the pinned Rust 1.75.0
toolchain, a C/C++ toolchain and Make. The first build downloads dependencies.
The planner is the smaller build. Neither example requires Go, a node or traces.

```sh
make smoke
```

Run `make schedule` or `make demo` to try either example separately.

All three credits use the same contract. The scheduler reads the checked-in
ConflictLab profile to distinguish accounts. The two credits to
Alice land on different dependency levels. Bob’s credit is ready immediately.

```text
T1 credit alice: level 0
T2 credit alice: level 1
T3 credit bob: level 0
```

The second example runs a native fixture through the Rust engine. It starts
with x = 10 and prepares T1 and T3 on the same snapshot. T2 appears only in
the decided block. T3 must read the new x before it can write z.

```text
T1 x=15: ReusedSpeculative
T2 y=30: Canonical
T3 z=x: Replayed
z = 15. State, events and data match serial execution.
```

The example checks isolation before commit and compares the result with a
separate serial engine. These examples exercise two stages independently.
The [Wasmd evaluator](benchmarks/cosmos-wasmd-blockstm-s3/) runs real Wasm
through the Go infrastructure with a Rust scheduler.

### Testing changes in transaction order

A [differential test](runtime/crates/acg-cosmwasm-engine/tests/validation_replay.rs)
uses two writers to the same key and one transaction that reads it. It checks
all six possible orders, all eight subsets of predicted transactions, and both
one and three workers. Across those 96 cases it compares transaction IDs,
events, return data and final state with serial execution.

## How it works

```mermaid
flowchart TD
  P["Symbolic profiles"] --> G["Transaction conflict graph"]
  C["Candidate calls"] --> G
  G --> S["Risk-bounded scheduler"]
  S --> X["Dependency-ready execution"]
  X --> R["Isolated receipts and deltas"]
  R --> V{"Valid against canonical prefix?"}
  B["Decided block"] --> V
  V -->|Yes| U["Reuse"]
  V -->|Stale or absent| E["Execute in order"]
  U --> K["Update canonical state"]
  E --> K
  K --> F["Feedback for later blocks"]
  F --> G
```

## Repository map

| Location | Responsibility |
| --- | --- |
| [crates](crates/) | Rust profile compiler, conflict predicates, graph builder, scheduler and feedback |
| [runtime](runtime/README.md) | Execution engine, validator simulation and Rust bridge |
| [benchmarks](benchmarks/README.md) | CosmWasm fixtures, symbolic evidence and Go evaluators |
| [evaluation](evaluation/README.md) | Workload generation, experiment drivers and figures |
| [tools](tools/README.md) | Dataset preparation, diagnostics and research utilities |
| [docs](docs/README.md) | Engineering guides, design decisions and historical context |

## Read the implementation

| Question | Starting point |
| --- | --- |
| How do profile identities survive graph reloads? | [Identity decision](docs/adr/0001-profile-identity.md) |
| How are conflicts and execution order predicted? | [Scheduler](crates/acg-candidate-graph/src/scheduler.rs) and [example](crates/acg-candidate-graph/examples/schedule.rs) |
| What invalidates a receipt? | [Validation](runtime/crates/acg-cosmwasm-engine/src/validation.rs) and [replay example](runtime/crates/acg-cosmwasm-engine/examples/speculative_replay.rs) |
| What happens when the block changes? | [Differential tests](runtime/crates/acg-cosmwasm-engine/tests/validation_replay.rs) and [parallel tests](runtime/crates/acg-cosmwasm-engine/tests/parallel_execution.rs) |
| Who owns the VM and memory? | [Architecture](docs/architecture.md) and [FFI](runtime/crates/acg-wasmd-scheduler-ffi/src/lib.rs) |

## Verification and measurement

```sh
make help
make test-core
make test-runtime
make benchmark
```

For a full local run, install the [development dependencies](docs/development.md)
and run `make test-low-memory`. It covers all three Rust workspaces, Python
tooling and both Go modules, including the Rust bridge. To check the feedback
timing model alone, run `make test-feedback` with NumPy installed.

The benchmark times scheduling on a fixed three-call graph. It excludes graph
construction, VM execution, consensus and commit. See [development](docs/development.md)
for the full test matrix and [reproduction](docs/reproducibility.md) for
controlled experiments, external inputs and timing definitions.

## Scope and limitations

The experiments use a controlled ordering window.
The ordinary Wasmd runner uses the candidate order for commitment. Changed
orders are evaluated separately. The Rust reuse model assumes contracts are
independent of transaction position. See [correctness and limitations](docs/correctness.md)
before interpreting equivalence or performance claims.

The [experiment guide](evaluation/README.md) describes the workloads and external inputs. The [figure guide](evaluation/middleware/plots/README.md)
explains how to render results from an existing run.

[Contributing](CONTRIBUTING.md) · [Source attribution](docs/provenance.md) · [MIT](LICENSE-MIT) · [Apache 2.0](LICENSE-APACHE)

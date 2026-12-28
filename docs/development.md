# Development

Start at the repository root. The root Cargo workspace builds the planner,
runtime/Cargo.toml builds execution and integration crates, and benchmarks/Cargo.toml
builds contract packages. Each has a lockfile. A root Cargo test covers only
the first workspace.

## Linux prerequisites

- Install rustup, a system C/C++ build toolchain, pkg-config, Make and Bash.
  The root toolchain file selects Rust 1.75.0, rustfmt and Clippy.
- For Go tests use Go 1.26.5 as declared by both modules. By default, Go 1.21+ can
  fetch the required toolchain on demand. A first download requires network
  access. Set ACG_GO_TOOLCHAIN=local to require an installed toolchain.
  An explicit ACG_GO_TOOLCHAIN takes precedence over GOTOOLCHAIN. The tagged Wasmd build also requires CGO and a
  working native linker. Run from a checkout whose path contains no spaces.
- For tooling use Python 3.12, GNU coreutils and GNU time. Set GNU_TIME to
  the full path of GNU time if it is outside /usr/bin. Use a virtual
  environment with the plotting dependencies for the Middleware tests.
- Only contract Wasm builds need the wasm32-unknown-unknown target. Paper
  experiments can require further external inputs and a clean Git checkout.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r evaluation/middleware/plots/requirements.txt
```

| Command | Coverage |
| --- | --- |
| make help | Show commands without building anything |
| make list-plots | List figure scripts, including local additions |
| make schedule | Symbolic profile to three scheduled calls |
| make demo | Native fixture, speculative receipts and serial comparison |
| make smoke | Both examples |
| make test-core | Core formatting, lint, targets and documentation tests |
| make test-runtime | Rust VM, simulation, FFI and workload crates |
| make test-contracts | All contract tests and editable package checks |
| make test-feedback | Feedback timing and planning cases with NumPy only |
| make test-tooling | Syntax, S1/S3/S4 profile provenance and both Python suites |
| make test-integration | Access replay, release static library, stub and linked Wasmd tests |
| make test-low-memory | Same suite with two Cargo jobs, test debug info off and two Go build jobs unless GOFLAGS is set |
| make test | All five test groups, excluding research campaigns |
| make check | Rust formatting and lint checks plus shell and Python syntax |
| make fmt | Explicitly rewrite editable Rust sources |
| make benchmark ROUNDS=10000 | Release scheduler microbenchmark |

Without Make, use these equivalent entry points.

```sh
cargo run --locked -p acg-candidate-graph --example schedule
cargo run --locked --manifest-path runtime/Cargo.toml -p acg-cosmwasm-engine --example speculative_replay
bash scripts/test-all.sh core runtime contracts tooling integration
```

The native S1/S3 contract trees are excluded from automated formatting.
Changes to frozen sources require deliberate analysis regeneration and review.
A missing release library usually means the integration target has not built
the Rust static library. Keep the default runtime target path for CGO.
On memory-constrained machines reduce CARGO_BUILD_JOBS and use GOFLAGS=-p=2.
Run the stub build with the Go race detector when changing bridge ownership.

```sh
(cd benchmarks/cosmos-wasmd-blockstm-s3 && go test -mod=readonly -race -run TestBeacon ./...)
```

CI runs independent groups. A green local example provides no evidence about
the other execution environment or the paper campaign.

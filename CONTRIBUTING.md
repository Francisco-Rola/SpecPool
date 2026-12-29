# Contributing

Start with [development](docs/development.md) and [correctness](docs/correctness.md). Add a serial comparison for execution changes. Preserve frozen contract sources. Use `make fmt` only when formatting intentionally.

Keep symbolic scheduling policy in Rust and concrete execution/correctness enforcement in the runtime/Wasmd layer. Preserve stable profile identities, deterministic graph construction, conservative Unknown semantics, and serial-equivalent commit behavior. Changes to graph construction, feedback, scheduling, MVCC visibility or reconciliation must include focused tests.

Run the full suite before committing.

```bash
make test
```

Run performance campaigns separately using the commands in `evaluation/README.md`.

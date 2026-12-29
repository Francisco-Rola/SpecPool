# Source and research provenance

## Original paper

Francisco Rola, Miguel Matos, Michał Nazarewicz and Paolo Romano.
[SpecPool: Storage-Layer Speculation for Parallel Smart Contract Execution](https://ieeexplore.ieee.org/abstract/document/11619058).
IEEE International Conference on Distributed Computing Systems (ICDCS), 2026.

This repository contains Francisco Rola’s extension of SpecPool. The paper
describes the original system. Use the revision recorded with each benchmark
run to identify the implementation behind its measurements.

## Reading benchmark labels

- **SpecPool** (`contract-reuse`) reconstructs the original grouping algorithm
  in the shared Wasmd evaluator. The [native experiment guide](../evaluation/middleware/README.md)
  lists the differences from the original system.
- **Adaptive Conflict Graph** (`symbolic` in the native experiments and `Rust-ACG` in trace
  summaries) identifies the adaptive scheduler developed in this extension.

Some plots use internal experiment labels. Match runs using the mode identifiers above.

## Sources and dependencies

| Material | Origin and release check |
| --- | --- |
| Adaptive scheduling, speculative runtime, adapters and experiments | Extended implementation. See the [architecture](architecture.md) for the boundary between the Rust runtime and Go evaluator. |
| CosmWasm, Wasmd, Cosmos SDK and Block-STM | Upstream dependencies and benchmark integrations. Consult Cargo.lock and both go.mod/go.sum pairs. Preserve notices for redistributed material. |
| AriaFB and Vegeta comparisons | Evaluator implementations of research mechanisms. Retain original citations, adaptation notes and baseline limitations. |
| Original SpecPool algorithm | The evaluator reimplements Algorithm 1 from the paper above. The original binary is not distributed here. |
| Native contract families and profiles | Check each source adaptation and redistribution grant. Profiles include LLM-assisted source evidence and line windows. Preserve source bytes and analysis metadata together. |
| Engine testdata | Verify the upstream notice and redistribution terms of the encoded Hackatom Wasm fixture. |
| Ethereum-derived data | External corpora and derived execution bundles. Review data-provider and redistribution terms separately. |
| Historical CosmosSE fork | Referenced by the earlier audit in docs/audits. The default Rust engine depends on upstream CosmWasm 2.0.9. The optional patched backend is outside the default build. |

## Licensing

The workspace declares MIT OR Apache-2.0. See the [MIT](../LICENSE-MIT)
and [Apache 2.0](../LICENSE-APACHE) texts. Dependencies, adapted contracts,
fixtures and datasets may have separate terms. Check redistribution rights,
institutional permissions and required notices before sharing these materials.

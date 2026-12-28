# Source and research provenance

Beacon is the maintained implementation in this tree. The supplied archive
identifies snapshot `92c6b45507cbecb0f44984f5bcda030261e7e26a`. Its Git
history is unavailable here. A snapshot identifies the review base but cannot
establish individual authorship or the exact source of a paper measurement.

| Material | Origin and release check |
| --- | --- |
| Adaptive scheduling, speculative runtime, adapters and experiments | Project code. Confirm contributions and institutional permissions against history before attributing individual changes. |
| CosmWasm, Wasmd, Cosmos SDK and Block-STM | Upstream dependencies and benchmark integrations. Consult Cargo.lock and both go.mod/go.sum pairs. Preserve notices for redistributed material. |
| AriaFB and Vegeta comparisons | Evaluator implementations of research mechanisms. Retain original citations, adaptation notes and baseline limitations. |
| Historical grouping comparator | Reimplementation of Algorithm 1 from *SpecPool: Storage-Layer Speculation for Parallel Smart Contract Execution*, Francisco Rola, Miguel Matos, Michał Nazarewicz and Paolo Romano, ICDCS 2026. No original binary or separate supported implementation is distributed here. |
| Native contract families and profiles | Check each source adaptation and redistribution grant. Profiles include LLM-assisted source evidence and line windows. Preserve source bytes and analysis metadata together. |
| Engine testdata | Verify the upstream notice and redistribution terms of the encoded Hackatom Wasm fixture. |
| Ethereum-derived data | External corpora and derived execution bundles. Review data-provider and redistribution terms separately. |
| Historical CosmosSE fork | Referenced by the earlier audit in docs/audits. The default Rust engine depends on upstream CosmWasm 2.0.9. The optional patched backend is outside the default build. |

The workspace declares MIT OR Apache-2.0. Existing license texts are preserved.
Their presence does not establish permissions for every component. Before
publishing, verify third-party notices, co-author and institutional permissions,
submission anonymity, artifact and dataset rights, and the complete history for
credentials, RPC URLs and private infrastructure. The existing license identifies
a contributor. This checkout is unsuitable for anonymous distribution as-is.

The Beacon manuscript is under review. Do not assign a publication venue,
acceptance date or DOI until confirmed. Verify the final citation and the
permitted public artifact with the research team before release.

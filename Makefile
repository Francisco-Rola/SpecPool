.PHONY: test-feedback help list-plots test test-low-memory test-core test-runtime test-contracts test-tooling test-integration check fmt schedule demo smoke benchmark

test:
	bash scripts/test-all.sh

test-feedback:
	cd evaluation/middleware && python3 -B -m unittest test_feedback_tail

test-low-memory:
	CARGO_BUILD_JOBS=2 CARGO_PROFILE_TEST_DEBUG=0 GOFLAGS="$${GOFLAGS:--p=2}" bash scripts/test-all.sh

test-core test-runtime test-contracts test-tooling test-integration:
	bash scripts/test-all.sh $(@:test-%=%)

check fmt:
	bash scripts/test-all.sh $@

schedule:
	cargo run --locked -p acg-candidate-graph --example schedule

demo:
	cargo run --locked --manifest-path runtime/Cargo.toml -p acg-cosmwasm-engine --example speculative_replay

smoke: schedule demo

ROUNDS ?= 10000
benchmark:
	cargo run --release --locked -p acg-candidate-graph --example schedule -- "$(ROUNDS)"

help:
	@printf '%s\n' \
	  'Examples      make schedule | demo | smoke' \
	  'Validation    make test | test-low-memory | check' \
	  'Test groups   make test-core | test-runtime | test-contracts | test-feedback | test-tooling | test-integration' \
	  'Measurement   make benchmark ROUNDS=10000' \
	  'Figures       make list-plots' \
	  'Editing       make fmt (rewrites editable Rust files)'

# Discover local figure scripts without importing them or opening datasets.
list-plots:
	@printf '%s\n' evaluation/middleware/plots/plot_*.py

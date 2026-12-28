#!/usr/bin/env bash
# All groups leave tracked sources alone, except the explicit "fmt" action.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
export GOTOOLCHAIN="${ACG_GO_TOOLCHAIN:-${GOTOOLCHAIN:-auto}}"
export PYTHONDONTWRITEBYTECODE=1

# Native S1/S3 source bytes and line windows are frozen analysis evidence.
editable=( -p acg-benchmark-conflictlab -p acg-benchmark-miniwarehouse -p acg-benchmark-vegeta-trace )

workspace() {
  local manifest="$1" mode="$2"
  local packages=(--workspace) format=(--all)
  if [[ "$manifest" == benchmarks/Cargo.toml ]]; then
    packages=("${editable[@]}")
    format=("${editable[@]}")
  fi
  if [[ "$mode" == fmt ]]; then
    cargo fmt --manifest-path "$manifest" "${format[@]}"
    return
  fi
  cargo fmt --manifest-path "$manifest" "${format[@]}" -- --check
  cargo clippy --locked --manifest-path "$manifest" "${packages[@]}" --all-targets -- -D warnings
  if [[ "$mode" == test ]]; then
    cargo test --locked --manifest-path "$manifest" --workspace --all-targets
    cargo test --locked --manifest-path "$manifest" --workspace --doc
  fi
}

syntax() {
  while IFS= read -r -d '' file; do
    case "$file" in
      *.sh) bash -n "$file" ;;
      *.py) python3 -c 'import sys; p=sys.argv[1]; compile(open(p,"rb").read(),p,"exec")' "$file" ;;
    esac
  done < <(find scripts evaluation tools benchmarks runtime crates -type d \( -name target -o -name .venv \) -prune -o -type f \( -name '*.sh' -o -name '*.py' \) -print0)
}

# Check before a potentially long Rust build. Do not install into the
# caller's Python environment or replace locally edited plotting scripts.
check_tooling() {
  if ! python3 -c 'import numpy, pandas, matplotlib.pyplot'; then
    cat >&2 <<'HELP'
The Middleware tests import plotting dependencies. From the repository root:
  python3 -m venv .venv    # only if you need a new environment
  source .venv/bin/activate
  python3 -m pip install -r evaluation/middleware/plots/requirements.txt
  make test-tooling
HELP
    return 1
  fi
}

tooling() {
  syntax
  local dataset plan
  for dataset in s1 s3 s4; do
    plan="benchmarks/corpora/vegeta-ethereum/$dataset/native-plan"
    python3 tools/vegeta/validate-native-s3-implementation.py \
      --manifest "evaluation/vegeta/$dataset-native-implementation-manifest.v1.json" \
      --final-map "$plan/final-native-family-map.v2.json" \
      --selector-map "$plan/selector-semantic-map.json"
  done
  python3 -m unittest discover -s tools/tests -p 'test_*.py'
  (cd evaluation/middleware && python3 -m unittest discover -p 'test_*.py')
}

integration() {
  (cd benchmarks/cosmos-blockstm-s3 && go test -mod=readonly ./...)
  cargo build --locked --manifest-path runtime/Cargo.toml -p acg-wasmd-scheduler-ffi --release
  (
    cd benchmarks/cosmos-wasmd-blockstm-s3
    go test -mod=readonly ./...
    CGO_ENABLED=1 go test -mod=readonly -tags acg_rust ./...
  )
}

if (( $# == 0 )); then set -- all; fi
for group in "$@"; do
  if [[ "$group" == all || "$group" == tooling ]]; then check_tooling; fi
  case "$group" in
    core) workspace Cargo.toml test ;;
    runtime) workspace runtime/Cargo.toml test ;;
    contracts) workspace benchmarks/Cargo.toml test ;;
    check|fmt|all)
      mode="$group"
      if [[ "$group" == all ]]; then mode=test; fi
      for manifest in Cargo.toml runtime/Cargo.toml benchmarks/Cargo.toml; do
        workspace "$manifest" "$mode"
      done
      if [[ "$group" == check ]]; then syntax; fi
      if [[ "$group" == all ]]; then tooling; integration; fi ;;
    tooling) tooling ;;
    integration) integration ;;
    *) echo "Unknown validation group: $group" >&2; exit 2 ;;
  esac
done

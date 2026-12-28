//! Validate block membership and DAG constraints before launching any workers.
use std::collections::{BTreeMap, BTreeSet};

use crate::{
    CanonicalTransaction, EngineError, EngineResult, ParallelExecutionConfig,
    SpeculativeDependency, SpeculativeDependencyClass, SpeculativeWave, TransactionId,
};

pub(crate) struct ValidatedDependencyPlan {
    pub(crate) remaining_predecessors: Vec<usize>,
    pub(crate) successors: Vec<Vec<usize>>,
    pub(crate) hard_dependency_count: usize,
}

pub(crate) fn validate_speculative_dependency_plan(
    config: ParallelExecutionConfig,
    transactions: &[CanonicalTransaction],
    waves: &[SpeculativeWave],
    dependencies: &[SpeculativeDependency],
) -> EngineResult<ValidatedDependencyPlan> {
    let canonical_bindings = validate_speculative_wave_plan(config, transactions, waves)?;
    let index_by_id = transactions
        .iter()
        .enumerate()
        .map(|(index, transaction)| (transaction.transaction_id(), index))
        .collect::<BTreeMap<_, _>>();
    debug_assert_eq!(canonical_bindings.len(), index_by_id.len());

    let wave_by_id = waves
        .iter()
        .enumerate()
        .flat_map(|(wave_index, wave)| {
            wave.transaction_ids
                .iter()
                .copied()
                .map(move |transaction_id| (transaction_id, wave_index))
        })
        .collect::<BTreeMap<_, _>>();

    let mut remaining_predecessors = vec![0_usize; transactions.len()];
    let mut successors = vec![Vec::new(); transactions.len()];
    let mut seen = BTreeSet::new();
    let mut hard_dependency_count = 0;

    for dependency in dependencies {
        let predecessor = *index_by_id.get(&dependency.predecessor).ok_or_else(|| {
            EngineError::InvalidConfiguration(format!(
                "speculative dependency references unknown predecessor transaction ID {}",
                dependency.predecessor.0
            ))
        })?;
        let successor = *index_by_id.get(&dependency.successor).ok_or_else(|| {
            EngineError::InvalidConfiguration(format!(
                "speculative dependency references unknown successor transaction ID {}",
                dependency.successor.0
            ))
        })?;
        if predecessor >= successor {
            return Err(EngineError::InvalidConfiguration(format!(
                "speculative dependency {} -> {} does not follow canonical block order",
                dependency.predecessor.0, dependency.successor.0
            )));
        }
        if !seen.insert((predecessor, successor)) {
            return Err(EngineError::InvalidConfiguration(format!(
                "duplicate speculative dependency {} -> {}",
                dependency.predecessor.0, dependency.successor.0
            )));
        }
        let predecessor_wave = wave_by_id[&dependency.predecessor];
        let successor_wave = wave_by_id[&dependency.successor];
        if predecessor_wave >= successor_wave {
            return Err(EngineError::InvalidConfiguration(format!(
                "speculative dependency {} -> {} is not represented by increasing scheduler levels ({predecessor_wave} -> {successor_wave})",
                dependency.predecessor.0, dependency.successor.0
            )));
        }
        remaining_predecessors[successor] += 1;
        successors[predecessor].push(successor);
        if dependency.class == SpeculativeDependencyClass::Hard {
            hard_dependency_count += 1;
        }
    }
    for next in &mut successors {
        next.sort_unstable();
        next.dedup();
    }

    Ok(ValidatedDependencyPlan {
        remaining_predecessors,
        successors,
        hard_dependency_count,
    })
}

fn validate_speculative_wave_plan(
    config: ParallelExecutionConfig,
    transactions: &[CanonicalTransaction],
    waves: &[SpeculativeWave],
) -> EngineResult<BTreeMap<TransactionId, CanonicalTransaction>> {
    if config.workers == 0 {
        return Err(EngineError::InvalidConfiguration(
            "parallel speculative worker count must be greater than zero".to_owned(),
        ));
    }

    let mut canonical_bindings = BTreeMap::new();
    for transaction in transactions {
        let transaction_id = transaction.transaction_id();
        if canonical_bindings
            .insert(transaction_id, transaction.clone())
            .is_some()
        {
            return Err(EngineError::InvalidConfiguration(format!(
                "duplicate canonical transaction ID {}",
                transaction_id.0
            )));
        }
    }

    let mut scheduled = BTreeSet::new();
    for (wave_index, wave) in waves.iter().enumerate() {
        if wave.is_empty() {
            return Err(EngineError::InvalidConfiguration(format!(
                "speculative wave {wave_index} is empty"
            )));
        }
        for transaction_id in &wave.transaction_ids {
            if !canonical_bindings.contains_key(transaction_id) {
                return Err(EngineError::InvalidConfiguration(format!(
                    "speculative wave {wave_index} references transaction ID {} that is not in the canonical block",
                    transaction_id.0
                )));
            }
            if !scheduled.insert(*transaction_id) {
                return Err(EngineError::InvalidConfiguration(format!(
                    "transaction ID {} appears in more than one speculative wave",
                    transaction_id.0
                )));
            }
        }
    }

    if scheduled.len() != transactions.len() {
        let missing = transactions
            .iter()
            .filter_map(|transaction| {
                let transaction_id = transaction.transaction_id();
                (!scheduled.contains(&transaction_id)).then_some(transaction_id.0)
            })
            .collect::<Vec<_>>();
        return Err(EngineError::InvalidConfiguration(format!(
            "speculative wave plan does not cover canonical transaction IDs {missing:?}"
        )));
    }

    Ok(canonical_bindings)
}

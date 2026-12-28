package main

import "sort"

// rustCanonicalWriteIndex supports key-driven post-consensus validation. Exact
// reads ask for the latest canonical writer by fingerprint; range reads only
// scan keys in the matching store rather than every earlier transaction.
type rustCanonicalWriteIndex struct {
	exact     map[accessID]int
	locations map[storeID]map[string]int
	// Allocated only after distinct concrete keys share a fingerprint.
	previous map[accessID][]int
}

func newRustCanonicalWriteIndex() *rustCanonicalWriteIndex {
	return &rustCanonicalWriteIndex{
		exact:     make(map[accessID]int, 128),
		locations: make(map[storeID]map[string]int, 16),
	}
}

func (x *rustCanonicalWriteIndex) add(transaction int, writes writeSet) {
	if x == nil {
		return
	}
	add := func(id accessID, loc writeLocation) {
		keys := x.locations[loc.store]
		if keys == nil {
			keys = make(map[string]int)
			x.locations[loc.store] = keys
		}
		// Before the first alias, a repeated fingerprint is an ordinary
		// overwrite iff this exact store/key already has a writer. After an
		// alias, conservatively check all writers for that fingerprint.
		if prior, seen := x.exact[id]; seen {
			_, sameKey := keys[string(loc.key)]
			if !sameKey || x.previous[id] != nil {
				if x.previous == nil {
					x.previous = make(map[accessID][]int)
				}
				x.previous[id] = append(x.previous[id], prior)
			}
		}
		x.exact[id] = transaction
		keys[string(loc.key)] = transaction
	}
	for id, loc := range writes.exact {
		add(id, loc)
	}
	for id, collisions := range writes.collisions {
		for _, loc := range collisions {
			add(id, loc)
		}
	}
}

func rustWriterInvalid(writer, reader int, visible rustVisibilityMask, replayed []bool) bool {
	return writer >= 0 && writer < reader && (!visible.contains(writer) || replayed[writer])
}

func (x *rustCanonicalWriteIndex) invalidating(reader int, tracker *accessTracker, visible rustVisibilityMask, replayed []bool) []int {
	if x == nil || tracker == nil {
		return nil
	}
	causes := make(map[int]struct{})
	for id := range tracker.reads {
		for _, writer := range x.previous[id] {
			if rustWriterInvalid(writer, reader, visible, replayed) {
				causes[writer] = struct{}{}
			}
		}
		if writer, ok := x.exact[id]; ok && rustWriterInvalid(writer, reader, visible, replayed) {
			causes[writer] = struct{}{}
		}
	}
	for _, readRange := range tracker.ranges {
		for raw, writer := range x.locations[readRange.store] {
			if !rustWriterInvalid(writer, reader, visible, replayed) {
				continue
			}
			if keyInRange([]byte(raw), readRange.start, readRange.end) {
				causes[writer] = struct{}{}
			}
		}
	}
	out := make([]int, 0, len(causes))
	for writer := range causes {
		out = append(out, writer)
	}
	sort.Ints(out)
	return out
}

// Include the locations of discarded speculative writes in the invalidation
// footprint. They are metadata only: never apply these writes to canonical state.
func rustReplayInvalidationWrites(canonical, speculative writeSet) writeSet {
	out := newWriteSet(len(canonical.exact) + len(speculative.exact))
	out.merge(canonical)
	out.merge(speculative)
	return out
}

func rustInvalidatingByScan(reader int, receipt rustReadyReceipt, footprints []writeSet, replayed []bool) []int {
	var invalidating []int
	for predecessor := 0; predecessor < reader; predecessor++ {
		if receipt.visible.contains(predecessor) && !replayed[predecessor] {
			continue
		}
		if readsConflictWithWrites(receipt.store.tracker, &footprints[predecessor]) {
			invalidating = append(invalidating, predecessor)
		}
	}
	return invalidating
}

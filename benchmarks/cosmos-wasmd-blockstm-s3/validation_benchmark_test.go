package main

import "testing"

// Fixed, distinct keys. Include index construction and all point validations,
// excluding transaction generation and VM execution.
func BenchmarkBeaconValidation(b *testing.B) {
	const n = 384
	writes := make([]writeSet, n)
	readers := make([]*accessTracker, n)
	for i := range writes {
		key := []byte{byte(i >> 8), byte(i)}
		writes[i] = newWriteSet(1)
		writes[i].add(1, key)
		readers[i] = newAccessTracker(nil)
		readers[i].read(1, key)
	}
	visible := rustVisibilityMask{words: make([]uint64, n/64)}
	replayed := make([]bool, n)
	b.ReportAllocs()
	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		index := newRustCanonicalWriteIndex()
		for j, w := range writes {
			index.add(j, w)
		}
		for j, r := range readers {
			causes := index.invalidating(n, r, visible, replayed)
			if len(causes) != 1 || causes[0] != j {
				b.Fatal("incorrect writer")
			}
		}
	}
}

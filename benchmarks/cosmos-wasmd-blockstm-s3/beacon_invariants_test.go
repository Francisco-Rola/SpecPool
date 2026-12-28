package main

import (
	"slices"
	"sync"
	"testing"
)

// Inject an alias directly. This checks identity handling independently of
// the fingerprint implementation and the order in which writes arrive.
func TestBeaconAliasedWriterCannotHideInvisibleWrite(t *testing.T) {
	index := newRustCanonicalWriteIndex()
	const id accessID = 5
	reader := newAccessTracker(nil)
	reader.readID(id)
	for i, key := range []string{"x", "y", "y"} {
		w := newWriteSet(1)
		w.addLocation(id, writeLocation{store: 1, key: []byte(key)})
		index.add(i, w)
	}
	visible := rustVisibilityFromCompleted([]uint64{6}, 3)
	if got := index.invalidating(3, reader, visible, make([]bool, 4)); !slices.Equal(got, []int{0}) {
		t.Fatalf("invisible writer lost: %v", got)
	}
}

func TestBeaconAmbiguousStoreCannotBeCaptured(t *testing.T) {
	parent, child := newStoreIDRegistry(), newStoreIDRegistry()
	parent.bind(1, testStoreKey("a"))
	child.bind(1, testStoreKey("b"))
	parent.merge(child)
	parent.bind(1, testStoreKey("a"))
	if _, ok := parent.key(1); ok {
		t.Fatal("ambiguous store resolved")
	}
}

// With distinct writers the full scan and index must agree on every cause.
// For overwritten keys the scan can conservatively report extra predecessors.
func TestBeaconIndexedAgainstScan(t *testing.T) {
	index := newRustCanonicalWriteIndex()
	writes := make([]writeSet, 4)
	for i, key := range []string{"a", "b", "c", "d"} {
		writes[i] = newWriteSet(1)
		writes[i].add(1, []byte(key))
		index.add(i, writes[i])
	}
	tracker := newAccessTracker(nil)
	tracker.read(1, []byte("a"))
	tracker.readRange(1, []byte("c"), []byte("e"))
	for mask := 0; mask < 256; mask++ {
		visible := rustVisibilityFromCompleted([]uint64{uint64(mask & 15)}, 4)
		replay := make([]bool, 5)
		for i := range writes {
			replay[i] = mask&(16<<i) != 0
		}
		receipt := rustReadyReceipt{store: &trackingMultiStore{tracker: tracker}, visible: visible}
		want := rustInvalidatingByScan(4, receipt, writes, replay)
		if got := index.invalidating(4, tracker, visible, replay); !slices.Equal(got, want) {
			t.Fatalf("mask=%08b: index=%v scan=%v", mask, got, want)
		}
	}
}

type blockingScheduler struct {
	middlewareDeferredFakeFFI
	entered, release chan struct{}
	closes           int
}

func (f *blockingScheduler) feedback(rustFeedbackRequest) (rustFeedbackResponse, error) {
	close(f.entered)
	<-f.release
	return rustFeedbackResponse{}, nil
}

func (f *blockingScheduler) close() { f.closes++ }

func TestBeaconCloseWaitsForBorrowedHandle(t *testing.T) {
	f := &blockingScheduler{entered: make(chan struct{}), release: make(chan struct{})}
	b := &RustSymbGraphBridge{ffi: f}
	var wg sync.WaitGroup
	wg.Add(3)
	go func() {
		defer wg.Done()
		if _, err := b.Feedback(rustFeedbackRequest{}); err != nil {
			t.Error(err)
		}
	}()
	<-f.entered
	if b.mu.TryLock() {
		b.mu.Unlock()
		t.Error("foreign call did not hold handle lock")
	}
	for i := 0; i < 2; i++ {
		go func() { defer wg.Done(); b.Close() }()
	}
	close(f.release)
	wg.Wait()
	if f.closes != 1 {
		t.Fatalf("freed %d times", f.closes)
	}
	if _, err := b.Plan(ExecutionBlock{}, nil); err == nil {
		t.Fatal("plan accepted after close")
	}
	if _, err := b.Feedback(rustFeedbackRequest{}); err == nil {
		t.Fatal("feedback accepted after close")
	}
}

func TestBeaconLatestWriterSupersedesInvisibleVersion(t *testing.T) {
	index := newRustCanonicalWriteIndex()
	writes := newWriteSet(1)
	writes.add(1, []byte("x"))
	index.add(0, writes)
	index.add(1, writes)
	reader := newAccessTracker(nil)
	reader.read(1, []byte("x"))
	visible := rustVisibilityFromCompleted([]uint64{2}, 2)
	if got := index.invalidating(2, reader, visible, []bool{false, false}); len(got) != 0 {
		t.Fatalf("earlier version superseded: %v", got)
	}
	if got := index.invalidating(2, reader, visible, []bool{false, true}); !slices.Equal(got, []int{1}) {
		t.Fatalf("replayed latest writer missing: %v", got)
	}
}

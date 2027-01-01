package native

// HERESY 3592 (28.12.2026: numpy 2.6.0 came out, numba refused it, and no new Windows install found its packages; the box said «on a slow or broken line
// most often» and asked to start again): setup_win.py's exit 6, a package with no version that fits. The box and the next start's question say whose it
// is to mend, and a folder that holds another version since asks as if nothing had been said.

import (
	"context"
	"os"
	"strings"
	"testing"
)

func TestNoVersionFitsIsNotTheLine(t *testing.T) {
	f, ui := newFake(), &fakeUI{}
	s, l := winStudio(t, f, ui)
	f.install = func(Layout) (int, error) { return 6, nil }
	err := s.Ensure(context.Background())
	if err == nil || !strings.Contains(err.Error(), "no version that fits this Studio") || !strings.Contains(err.Error(), "ours to mend, not your internet line") ||
		!strings.Contains(err.Error(), "logs\\install.log") || !strings.Contains(err.Error(), "release page") {
		t.Fatalf("the box after exit 6: %v", err)
	}
	if strings.Contains(err.Error(), "slow") || strings.Contains(err.Error(), "Start Ruach Studio again") || f.count("lab") != 0 {
		t.Fatalf("it still blames the line, or sends the reader round again: %v", err)
	}
	_ = s.Ensure(context.Background())
	if q := ui.askedIn[len(ui.askedIn)-1]; !strings.Contains(q, "ours to mend") || strings.Contains(q, "slow or broken line") {
		t.Fatalf("the next start's question: %q", q)
	}
	// the fix unpacked over it: another version, and the old word is not said of it
	if err := os.WriteFile(l.at("VERSION"), []byte("9.9.9\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	_ = s.Ensure(context.Background())
	if q := ui.askedIn[len(ui.askedIn)-1]; strings.Contains(q, "ours to mend") || !strings.Contains(q, "Go on with it now?") {
		t.Fatalf("the question in a folder with a newer version: %q", q)
	}
	// 2.2.3's mark held the code alone
	_ = os.WriteFile(l.InstallStopped(), []byte("3\n"), 0o644)
	if c := l.stoppedCode(); c != "3" {
		t.Fatalf("the mark of an older launcher: %q", c)
	}
}

package native

// HERESY 3593: one file named RuachStudio beside the exe (an update takes the older version's RuachStudio.cmd away, and nobody else's), and the lab is started
// so that a fall from inside says where it stood.

import (
	"context"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestOldCmdGoesOnlyWhenOurs(t *testing.T) {
	const ours = "@echo off\r\nrem HERESY 2649 (the native Windows port): Ruach Studio on Windows\r\n"
	for _, c := range []struct {
		what, body string
		moved      bool
		gone       bool
	}{{"ours, the new one here", ours, true, true}, {"ours, no new one", ours, false, false}, {"somebody's own", "@echo off\r\nstart notepad\r\n", true, false}} {
		f, ui := newFake(), &fakeUI{}
		s, l := winStudio(t, f, ui)
		old := l.at("RuachStudio.cmd")
		_ = os.WriteFile(old, []byte(c.body), 0o644)
		if c.moved {
			_ = os.MkdirAll(l.at("launcher"), 0o755)
			_ = os.WriteFile(filepath.Join(l.at("launcher"), "RuachStudio-console.cmd"), []byte(ours), 0o644)
		}
		_ = s.Ensure(context.Background())
		if _, err := os.Stat(old); os.IsNotExist(err) != c.gone {
			t.Fatalf("%s: gone %v, wanted %v", c.what, os.IsNotExist(err), c.gone)
		}
	}
}

func TestLabSaysWhereItFell(t *testing.T) {
	f, ui := newFake(), &fakeUI{}
	s, _ := winStudio(t, f, ui)
	lab, engine := s.services()
	if !strings.Contains(strings.Join(lab.Spec.Env, " "), "PYTHONFAULTHANDLER=1") {
		t.Fatalf("the lab's environment: %v", lab.Spec.Env)
	}
	if strings.Contains(strings.Join(engine.Spec.Env, " "), "PYTHONFAULTHANDLER") {
		t.Fatalf("the engine's too: %v", engine.Spec.Env)
	}
}

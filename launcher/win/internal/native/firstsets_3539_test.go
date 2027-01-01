package native

import (
	"context"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

// HERESY 3539: the first start in two buttons, their sizes from launcher/first-sets.tsv for this card, the choice kept and handed to the install
func TestFirstStartTwoButtons(t *testing.T) {
	table, err := os.ReadFile(filepath.Join("..", "..", "..", "first-sets.tsv"))
	if err != nil {
		t.Skip("no launcher/first-sets.tsv beside launcher/win:", err)
	}
	for _, c := range []struct {
		name, smi, now, whole, set string
		pick                       int
	}{
		{"a 24 GB card, the first button", "24576\n", "[Sing now · 6.2 GB]", "[Everything · 16.3 GB]", "song", 0},
		{"a 12 GB card, the second", "12288\n", "[Sing now · 6.2 GB]", "[Everything · 12.9 GB]", "all", 1},
		{"a 6 GB card", "6144\n", "[Sing now · 5.1 GB]", "[Everything · 11.0 GB]", "song", 0},
		{"no NVIDIA card", "", "[Sing now · 4 to 6.2 GB]", "[Everything · 7 to 12.9 GB]", "song", 0},
	} {
		f, ui := newFake(), &fakeUI{pick: c.pick}
		st := studio(t, f, ui, true)
		l := st.Cfg.Layout
		l.Win = false
		if err := os.WriteFile(filepath.Join(l.Root, "launcher", "first-sets.tsv"), table, 0o644); err != nil {
			t.Fatal(err)
		}
		f.smi = &c.smi
		f.install = func(l Layout) (int, error) {
			_ = os.MkdirAll(filepath.Dir(l.Python()), 0o755)
			return 0, os.WriteFile(l.Python(), nil, 0o755)
		}
		ctx, cancel := context.WithTimeout(context.Background(), 20*time.Second)
		if err := st.Ensure(ctx); err != nil {
			t.Fatalf("%s: %v", c.name, err)
		}
		cancel()
		st.Stop()
		if len(ui.askedIn) != 1 || !strings.Contains(ui.askedIn[0], c.now) || !strings.Contains(ui.askedIn[0], c.whole) {
			t.Errorf("%s: asked %q, want %s and %s", c.name, ui.askedIn, c.now, c.whole)
		}
		if got := l.KeptSet(); got != c.set {
			t.Errorf("%s: kept %q, want %q", c.name, got, c.set)
		}
		if env := strings.Join(f.instEnv, " "); !strings.Contains(env, "RUACH_SET="+c.set) {
			t.Errorf("%s: the install's environment has no RUACH_SET=%s: %s", c.name, c.set, env)
		}
	}
}

// a no presses none: nothing installed, nothing kept
func TestFirstStartDeclined(t *testing.T) {
	f, ui := newFake(), &fakeUI{answers: []bool{false}}
	st := studio(t, f, ui, true)
	f.install = func(Layout) (int, error) { t.Fatal("installed after a no"); return 0, nil }
	if err := st.Ensure(context.Background()); err == nil {
		t.Fatal("no error after a no")
	}
	if got := st.Cfg.Layout.KeptSet(); got != "" {
		t.Errorf("kept %q after a no", got)
	}
}

// HERESY 3595: no model of ours at Q5_K_M: the button does not promise one to a small card, nor «ours» beside it
func TestFirstQuestionNamesTheModelThatComes(t *testing.T) {
	for _, c := range []struct{ mb, has, not string }{
		{"24576\n", "The Studio's own model and its decoders:", "small enough"},
		{"4096\n", "m-a-p's YuE2-3B, small enough for this card", "beside ours"},
		{"", "without a graphics card m-a-p's YuE2-3B", "small enough"},
	} {
		f, ui := newFake(), &fakeUI{}
		f.smi = &c.mb
		s, _ := winStudio(t, f, ui)
		q := s.firstQuestion()
		said := q.Buttons[0].Note + " " + q.Buttons[1].Note
		if !strings.Contains(said, c.has) || strings.Contains(said, c.not) {
			t.Fatalf("a card of %q MiB: %s", c.mb, said)
		}
	}
}

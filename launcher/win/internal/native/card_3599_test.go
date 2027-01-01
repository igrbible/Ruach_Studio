package native

import (
	"context"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

// HERESY 3599: a card that answers beside the processor's packages: its own are offered, and whatever is answered, the Studio starts
func TestCardThatCameAfterTheInstall(t *testing.T) {
	const new3090 = "8.6, NVIDIA GeForce RTX 3090\n"
	for _, c := range []struct {
		name, torch, caps string
		answers           []bool
		pick, code        int
		asked, installed  int
		said              string
	}{
		{"brought", "+cpu", new3090, nil, 0, 0, 1, 1, ""},
		{"the window closed", "+cpu", new3090, []bool{false}, 0, 0, 1, 0, ""},
		{"never again", "+cpu", new3090, nil, 1, 0, 1, 0, ""},
		{"the packages did not come", "+cpu", new3090, nil, 0, 3, 1, 1, "exit 3"},
		{"packages for the card already", "+cu128", new3090, nil, 0, 0, 0, 0, ""},
		{"no card", "+cpu", "", nil, 0, 0, 0, 0, ""},
		{"a card older than PyTorch's CUDA 12.8", "+cpu", "6.1, NVIDIA GeForce GTX 1080 Ti\n", nil, 0, 0, 0, 0, ""},
		{"a driver that names no capability", "+cpu", "[N/A], NVIDIA\nFailed to initialize NVML\n", nil, 0, 0, 0, 0, ""},
		{"an old card beside a new one", "+cpu", "6.1, NVIDIA GeForce GTX 1080 Ti\n" + new3090, nil, 0, 0, 1, 1, ""},
	} {
		f, ui := newFake(), &fakeUI{answers: c.answers, pick: c.pick}
		s, l := winStudio(t, f, ui)
		f.caps = c.caps
		_ = os.MkdirAll(l.at(".venv", "Lib", "site-packages", "torch-2.11.0"+c.torch+".dist-info"), 0o755)
		_ = os.WriteFile(l.InstallDone(), []byte(l.Version()+"\n"), 0o644)
		installs := 0
		f.install = func(Layout) (int, error) { installs++; return c.code, nil }
		if err := s.Ensure(context.Background()); err != nil || f.count("lab") != 1 {
			t.Fatalf("%s: the Studio did not start: %v, lab %d", c.name, err, f.count("lab"))
		}
		if len(ui.asked) != c.asked || installs != c.installed {
			t.Errorf("%s: asked %d times and installed %d times, want %d and %d", c.name, len(ui.asked), installs, c.asked, c.installed)
		}
		if c.asked > 0 && !strings.Contains(ui.askedIn[0], "Your NVIDIA GeForce RTX 3090 answers now") {
			t.Errorf("%s: the card is not named: %q", c.name, ui.askedIn[0])
		}
		if env := strings.Join(f.instEnv, " "); installs > 0 && !strings.Contains(env, "RUACH_NO_MODELS=1") {
			t.Errorf("%s: the install was not told to leave the models: %s", c.name, env)
		}
		if got := strings.Join(ui.infos, " "); !strings.Contains(got, c.said) || (c.said == "" && got != "") {
			t.Errorf("%s: said %q, want %q", c.name, got, c.said)
		}
		if l.InstalledFor() != l.Version() {
			t.Errorf("%s: the install's mark is gone: the next start would ask to go on with it", c.name)
		}
		s.Stop()
		if _, err := os.Stat(filepath.Join(l.Root, "user", "card-packages-no")); (err == nil) != (c.pick == 1) {
			t.Errorf("%s: the mark «do not ask again»: %v", c.name, err)
		}
		before := len(ui.asked)
		if c.pick == 1 {
			if err := s.Ensure(context.Background()); err != nil || len(ui.asked) != before {
				t.Errorf("%s: asked again after «do not ask again» (%v)", c.name, err)
			}
			s.Stop()
		}
	}
}

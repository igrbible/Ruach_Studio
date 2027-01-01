package native

import (
	"context"
	"errors"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"github.com/igrbible/ruach-launcher/internal/app"
)

// HERESY 3302 (the 2.1.2 Windows VM round 3, 07.12.2026): an install that stopped goes on from every way in (Up: the start, a second start, the
// icon's Open and Restart), one at a time; its question says what is missing by the stopped install's exit code; the status line says it stopped
// (was: «installing» long after); a «no» and an engine that fails are said there too.

func lastStatus(u *fakeUI) string {
	u.mu.Lock()
	defer u.mu.Unlock()
	if len(u.status) == 0 {
		return ""
	}
	return u.status[len(u.status)-1]
}

// winStudio: a Windows layout whose .venv was made (its Python there), no mark yet
func winStudio(t *testing.T, f *fakePlat, ui *fakeUI) (*Studio, Layout) {
	s := studio(t, f, ui, true)
	s.Cfg.Layout.Win = true
	l := s.Cfg.Layout
	_ = os.MkdirAll(filepath.Dir(l.Python()), 0o755)
	_ = os.WriteFile(l.Python(), nil, 0o755)
	return s, l
}

func TestStoppedInstallSaysWhatIsMissing(t *testing.T) {
	f, ui := newFake(), &fakeUI{}
	s, l := winStudio(t, f, ui)
	codes := []int{3, 5, 1, 0}
	f.install = func(Layout) (int, error) { c := codes[0]; codes = codes[1:]; return c, nil }

	err := s.Ensure(context.Background())
	if err == nil || !strings.Contains(err.Error(), "install stopped (exit 3)") || !strings.Contains(err.Error(), "Python packages did not all come") ||
		!strings.Contains(err.Error(), "Open Ruach Studio from its icon") || f.count("lab") != 0 {
		t.Fatalf("the packages stopped: %v, lab %d", err, f.count("lab"))
	}
	if st := lastStatus(ui); !strings.HasPrefix(st, "the install stopped") {
		t.Fatalf("the status after a stopped install: %q (was «installing» long after)", st)
	}
	if b, _ := os.ReadFile(l.InstallStopped()); strings.TrimSpace(string(b)) != "3\n"+l.Version() {
		t.Fatalf("the stop's code not kept: %q", b)
	}
	// the next start asks about the packages
	err = s.Ensure(context.Background())
	if q := ui.askedIn[len(ui.askedIn)-1]; !strings.Contains(q, "Python packages did not all come") || strings.Contains(q, "were not downloaded") {
		t.Fatalf("the question after the packages stopped: %q", q)
	}
	if err == nil || !strings.Contains(err.Error(), "were not downloaded") {
		t.Fatalf("the models declined: %v", err)
	}
	// and after the models were declined, about the models
	err = s.Ensure(context.Background())
	if q := ui.askedIn[len(ui.askedIn)-1]; !strings.Contains(q, "the models a song needs were not downloaded") {
		t.Fatalf("the question after the models were declined: %q", q)
	}
	if err == nil || !strings.Contains(err.Error(), "install stopped (exit 1)") {
		t.Fatalf("exit 1: %v", err)
	}
	// a stop by any other code: either is named
	err = s.Ensure(context.Background())
	if q := ui.askedIn[len(ui.askedIn)-1]; !strings.Contains(q, "Python packages or the models a song needs") {
		t.Fatalf("the question after exit 1: %q", q)
	}
	if err != nil || f.count("lab") != 1 {
		t.Fatalf("the install that ended whole: %v, lab %d", err, f.count("lab"))
	}
	if _, e := os.Stat(l.InstallStopped()); e == nil {
		t.Fatal("the stop's code left after an install that ended whole")
	}
	if l.InstalledFor() != "2.1.0" {
		t.Fatalf("the mark: %q", l.InstalledFor())
	}
}

func TestDeclinedAndFailedStartSaidOnTheStatusLine(t *testing.T) {
	f, ui := newFake(), &fakeUI{answers: []bool{false}}
	s, _ := winStudio(t, f, ui)
	if err := s.Ensure(context.Background()); !errors.Is(err, app.ErrDeclined) || !strings.HasPrefix(lastStatus(ui), "not started") {
		t.Fatalf("a no: %v, status %q", err, lastStatus(ui))
	}
	f2, ui2 := newFake(), &fakeUI{}
	f2.roles["engine"] = role{say: "missing models", life: time.Millisecond, code: 1}
	s2 := studio(t, f2, ui2, false)
	if err := s2.Ensure(context.Background()); err == nil || !strings.HasPrefix(lastStatus(ui2), "not running") {
		t.Fatalf("an engine given up: %v, status %q (was «starting the Studio»)", err, lastStatus(ui2))
	}
}

// the VM's own way: the install stops on the packages, then a second start (or the icon's Open) goes through Up: asked, installed, started
func TestUpGoesOnWithAStoppedInstall(t *testing.T) {
	f, ui := newFake(), &fakeUI{}
	s, _ := winStudio(t, f, ui)
	codes := []int{3, 0}
	f.install = func(Layout) (int, error) { c := codes[0]; codes = codes[1:]; return c, nil }
	if show, err := s.Up(context.Background(), true, false); err == nil || show {
		t.Fatalf("the first start: %v, show %v", err, show)
	}
	show, err := s.Up(context.Background(), true, false)
	if err != nil || !show || f.count("lab") != 1 || f.count("engine") != 1 || len(ui.asked) != 2 || ui.asked[1] != "Ruach Studio's install" {
		t.Fatalf("a second start: %v, show %v, lab %d engine %d, asked %v", err, show, f.count("lab"), f.count("engine"), ui.asked)
	}
	// the icon's Restart: both stopped, both started again, no page asked
	before := f.stopped
	show, err = s.Up(context.Background(), false, true)
	if err != nil || show || f.count("lab") != 2 || f.count("engine") != 2 || f.stopped <= before {
		t.Fatalf("Restart: %v, show %v, lab %d engine %d, stopped %d→%d", err, show, f.count("lab"), f.count("engine"), before, f.stopped)
	}
	// everything up: a second start's Up only shows the page, nothing asked or started
	show, err = s.Up(context.Background(), true, false)
	if err != nil || !show || f.count("lab") != 2 || len(ui.asked) != 2 {
		t.Fatalf("all running: %v, show %v, lab %d, asked %v", err, show, f.count("lab"), ui.asked)
	}
}

// one at a time: while the install's console is open, a second start or the icon's Open starts nothing more, and the page it asked for is shown
// when the install and the start end
func TestUpOneAtATime(t *testing.T) {
	f, ui := newFake(), &fakeUI{}
	s, _ := winStudio(t, f, ui)
	inInstall, release := make(chan struct{}), make(chan struct{})
	installs := 0
	f.install = func(Layout) (int, error) { installs++; close(inInstall); <-release; return 0, nil }
	type res struct {
		show bool
		err  error
	}
	first := make(chan res)
	go func() { sh, err := s.Up(context.Background(), false, false); first <- res{sh, err} }()
	<-inInstall
	if sh, err := s.Up(context.Background(), true, false); !errors.Is(err, ErrUnderWay) || sh {
		t.Fatalf("a second start during the install: %v, show %v", err, sh)
	}
	if sh, err := s.Up(context.Background(), false, true); !errors.Is(err, ErrUnderWay) || sh {
		t.Fatalf("Restart during the install: %v, show %v", err, sh)
	}
	close(release)
	r := <-first
	if r.err != nil || !r.show || installs != 1 || f.count("lab") != 1 || f.stopped != 0 {
		t.Fatalf("the first Up: %v, show %v (asked for by the second start), installs %d, lab %d, stopped %d", r.err, r.show, installs, f.count("lab"), f.stopped)
	}
	if sh, err := s.Up(context.Background(), false, false); err != nil || sh {
		t.Fatalf("a later Up of its own: %v, show %v (the page wish does not outlive its Up)", err, sh)
	}
}

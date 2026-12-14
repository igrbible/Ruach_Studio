package native

import (
	"archive/zip"
	"context"
	"io"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"testing"
	"time"
)

// HERESY 3301 (the 2.1.2 Windows VM round 3, 07.12.2026: launcher.log said only «install: exit 1», the Tester's report nothing of uv's timeout):
// install.ps1 keeps its console in logs\install.log; the launcher's box names its last lines (this run's only), and the report carries the file.

const ps1Run = "==== 2026-12-07 10:13:45 install.ps1 ended, exit 1\r\n" +
	"Ruach Studio 2.1.2 - C:\\RuachStudio-clean\\RuachStudio\r\n" +
	"-- uv 0.6.14 (the Python manager, 17 MB from github.com), into tmp\\uv: on a slow line this takes minutes\r\n" +
	"   Resolving dependencies...\r\n" +
	"error: Failed to fetch `https://download.pytorch.org/whl/cpu/torch/`\r\n" +
	"  Caused by: operation timed out\r\n" +
	"ruach install stopped: the Python packages did not install (the lines above say which). Start Ruach Studio again to go on: what came already stays\r\n\r\n"

func TestInstallLogInTheBox(t *testing.T) {
	f, ui := newFake(), &fakeUI{}
	s, l := winStudio(t, f, ui)
	f.install = func(l Layout) (int, error) {
		_ = os.MkdirAll(l.Logs(), 0o755)
		old := "==== 2026-12-06 09:00:00 install.ps1 ended, exit 0\r\nan older run's line\r\n\r\n"
		return 3, os.WriteFile(l.InstallLog(), []byte(old+ps1Run), 0o644)
	}
	err := s.Ensure(context.Background())
	if err == nil {
		t.Fatal("no error after exit 3")
	}
	m := err.Error()
	for _, want := range []string{"Its last lines (logs\\install.log)", "Failed to fetch `https://download.pytorch.org/whl/cpu/torch/`", "operation timed out", "ruach install stopped"} {
		if !strings.Contains(m, want) {
			t.Errorf("the box lacks %q:\n%s", want, m)
		}
	}
	if strings.Contains(m, "an older run's line") || strings.Contains(m, "====") || strings.Contains(m, "\r") {
		t.Errorf("the box quotes more than this run's text:\n%q", m)
	}
	// a log older than this install says nothing of it
	f.install = func(l Layout) (int, error) {
		past := time.Now().Add(-time.Hour)
		return 1, os.Chtimes(l.InstallLog(), past, past)
	}
	if err := s.Ensure(context.Background()); err == nil || strings.Contains(err.Error(), "Its last lines") {
		t.Fatalf("a stale install.log quoted: %v", err)
	}
	if got := installSaid(filepath.Join(t.TempDir(), "none.log"), time.Now(), 8); got != "" {
		t.Fatalf("no file: %q", got)
	}
	_ = l
}

func TestReportCarriesInstallLog(t *testing.T) {
	f, ui := newFake(), &fakeUI{}
	s := studio(t, f, ui, false)
	l := s.Cfg.Layout
	_ = os.MkdirAll(l.Logs(), 0o755)
	_ = os.WriteFile(l.InstallLog(), []byte(ps1Run), 0o644)
	_ = os.WriteFile(Rotated(l.InstallLog()), []byte("==== an older install\r\n"), 0o644)
	p, err := s.Report(context.Background(), filepath.Join(t.TempDir(), "Desktop"))
	if err != nil {
		t.Fatal(err)
	}
	z, err := zip.OpenReader(p)
	if err != nil {
		t.Fatal(err)
	}
	defer z.Close()
	got := map[string]string{}
	for _, e := range z.File {
		r, _ := e.Open()
		b, _ := io.ReadAll(r)
		r.Close()
		got[e.Name] = string(b)
	}
	if !strings.Contains(got["logs/install.log"], "operation timed out") || got["logs/install.1.log"] == "" {
		t.Fatalf("the report's install logs: %v", func() []string {
			var n []string
			for k := range got {
				n = append(n, k)
			}
			return n
		}())
	}
	if !strings.Contains(got["report.txt"], "the install's") {
		t.Fatal("report.txt's notice does not name the install's log")
	}
}

// install.ps1's half: its console read back into logs\install.log at its end, whatever ends it (an exception, uv's exit, setup_win.py's), and
// nothing of that can change the install's own exit code. PowerShell does not run here: its text is read.
func TestInstallPs1KeepsItsConsole(t *testing.T) {
	b, err := os.ReadFile(filepath.Join("..", "..", "..", "install.ps1"))
	if err != nil {
		t.Skip("no launcher/install.ps1 beside launcher/win:", err)
	}
	if len(b) < 3 || string(b[:3]) != "\xef\xbb\xbf" {
		t.Fatal("install.ps1 lost its UTF-8 BOM (HERESY 2998)")
	}
	ps := string(b[3:])
	for i, r := range ps {
		if r > 127 {
			t.Fatalf("install.ps1 is not ASCII after its BOM at %d: %q", i, ps[max(0, i-40):i+4])
		}
	}
	fn, try, fin := strings.Index(ps, "function Save-InstallLog"), strings.Index(ps, "\n$code = 1\ntry {"), strings.Index(ps, "} finally {\n    Save-InstallLog $code\n}")
	if fn < 0 || try < fn || fin < try || !strings.HasSuffix(strings.TrimSpace(ps), "exit $code") {
		t.Fatalf("the shape: function %d, try %d, finally %d, ends with exit $code %v", fn, try, fin, strings.HasSuffix(strings.TrimSpace(ps), "exit $code"))
	}
	if regexp.MustCompile(`(?m)(^\s*|[;{]\s*)exit\b`).MatchString(ps[try:fin]) {
		t.Fatal("an exit inside the install's try: its stops are thrown, so the catch sets the code and the finally keeps the console")
	}
	for _, want := range []string{`Join-Path $Root "logs"`, `"install.log"`, `"install.1.log"`, "GetBufferContents", "install.ps1 ended, exit $Code", "} catch {\n    Write-Host \"ruach install stopped: $($_.Exception.Message)\"\n    $code = 1\n"} {
		if !strings.Contains(ps, want) {
			t.Errorf("install.ps1 lacks %q", want)
		}
	}
	save := ps[fn:try]
	if strings.Count(save, "try {") != 2 || strings.Count(save, "} catch {") != 2 {
		t.Error("Save-InstallLog's two halves (reading the console, writing the file) each guarded")
	}
}

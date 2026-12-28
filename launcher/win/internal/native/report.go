package native

import (
	"archive/zip"
	"bufio"
	"context"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"regexp"
	"runtime"
	"strings"
	"time"
)

// ReportLogMax: each log goes into the report as its last 4 MB (a day's engine log is far less; a month's is not).
const ReportLogMax = 4 << 20

// ReportNotice is what the tester reads before the report is made, and what report.txt says of itself.
const ReportNotice = "The report gathers the Studio's logs (the launcher's, the install's, the lab's, the engine's and the Broadcaster's, the last 4 MB of each), the package's BUILD.txt, and this computer's Windows version, processor, memory, free disk and graphics cards (an NVIDIA card's nvidia-smi, and the lab's look at every card it reads, AMD and Intel ones too, with the names of the programs that hold its memory). No songs, no models, and no lyrics, styles or scores: they are cut out of the logs. The logs may name your takes, their titles and your folders. It is saved as one .zip and nothing is sent anywhere: you send it yourself."

// songWords: the engine prints each song's request as JSON into engine.log, its style, lyrics and score whole, and testers attach the report to
// a public issue (HERESY 3549: the notice said there were no lyrics in it, and there were). Their values are cut out of every log, as
// lab/debugbundle.py's FIELD does for the journal the page makes.
var songWords = regexp.MustCompile(`("(?:style|lyrics|lyric|abc|prompt|negative|negative_prompt|text|words|caption|semantic_tokens|source_tokens)"\s*:\s*)"(?:[^"\\]|\\.)*"`)

func withoutSongWords(b []byte) []byte {
	return songWords.ReplaceAll(b, []byte(`${1}"[removed]"`))
}

// Summary is report.txt's text: what runs where, as one page a person reads first. --status prints it too.
func (s *Studio) Summary(ctx context.Context) string {
	l := s.Cfg.Layout
	var b strings.Builder
	row := func(k, v string) { fmt.Fprintf(&b, "%-12s %s\n", k, v) }
	ver := l.Version()
	if ver == "" {
		ver = "? (no VERSION)"
	}
	n := PathLength(l.Root)
	room := fmt.Sprintf("%d characters", n)
	if l.Win && n > PathBudget {
		room += fmt.Sprintf(", over the %d that leave the install room under Windows' 260", PathBudget)
	}
	row("launcher", s.Cfg.Version+" · "+runtime.GOOS+"/"+runtime.GOARCH+" · native")
	row("Studio", ver+" · "+l.Root+" ("+room+")")
	for _, f := range s.P.Facts(l.Root) {
		row(f.Name, f.Value)
	}
	if isFile(l.Python()) {
		v, err := s.P.Output(15*time.Second, l.Python(), "--version")
		if err != nil {
			v = "does not start: " + err.Error()
		}
		row("Python", rel(l, l.Python())+" · "+firstLine(v))
	} else {
		row("Python", "not installed yet (the first start brings it into .venv)")
	}
	var eng []string
	for _, k := range []string{"cuda", "vulkan", "cpu"} { // HERESY 3109: engine\vulkan, the beta for AMD and other Vulkan GPUs
		p := filepath.Join(l.Root, "engine", k, "yue-server.exe")
		if st, err := os.Stat(p); err == nil {
			eng = append(eng, fmt.Sprintf("%s %.1f MB", rel(l, p), float64(st.Size())/(1<<20)))
		}
	}
	if len(eng) == 0 {
		eng = []string{"none in engine\\cuda, engine\\vulkan or engine\\cpu"}
	}
	row("engines", strings.Join(eng, " · "))
	for _, t := range BundledTools { // HERESY 3006: one row a program the package brings, its path and the first line it says of its version
		row(t.Name, s.toolRow(l, t))
	}
	if out, err := s.P.Output(20*time.Second, "nvidia-smi", "--query-gpu=index,name,driver_version,memory.total,memory.used,compute_cap", "--format=csv,noheader"); err == nil && strings.TrimSpace(out) != "" {
		for i, line := range strings.Split(strings.TrimSpace(out), "\n") {
			k := ""
			if i == 0 {
				k = "card"
			}
			row(k, strings.TrimSpace(line))
		}
	} else {
		row("card", "nvidia-smi does not answer ("+errOrEmpty(err)+"): no NVIDIA card or driver, so the engine runs on the processor, or on Vulkan (beta) where engine\\vulkan is here and finds a GPU; engine.log's start says which, and the lab's look at the cards below names each card it reads")
	}
	for _, v := range s.Services() {
		if v.Health == "" { // HERESY 3519: the Radio's keeper opens no port
			row(v.Spec.Name, v.State())
			continue
		}
		code, body, err := s.Get(ctx, v.Health)
		h := fmt.Sprintf("%s → %d", v.Health, code)
		if err != nil {
			h = v.Health + " does not answer"
		}
		row(v.Spec.Name, h+" · "+v.State())
		_ = body
	}
	if said := engineSays(filepath.Join(l.Logs(), "engine.log")); said != "" {
		b.WriteString("\nThe engine's last start said:\n" + said)
	}
	// HERESY 3114: the lab's look at the cards (GET /gpus/read): which reader reads which card here (nvidia-smi, amdgpu's sysfs, Windows' GPU counters,
	// the engine's memory report), what each number it cannot give and why, and what the readers saw (the registry's adapters, the DRM cards)
	for _, p := range []struct {
		name, url string
		max       int
	}{{"The lab's health", s.Cfg.LabURL() + "health", 3000}, {"The engine's hardware", s.Cfg.URL() + "hardware", 3000},
		{"The lab's look at the cards", s.Cfg.LabURL() + "gpus/read", 12000}} {
		if code, body, err := s.Get(ctx, p.url); err == nil && code == 200 {
			t := strings.TrimSpace(string(body))
			if len(t) > p.max {
				t = t[:p.max] + " …"
			}
			fmt.Fprintf(&b, "\n%s (%s):\n%s\n", p.name, p.url, t)
		}
	}
	return b.String()
}

// BundledTool is a program the Windows package brings beside the Studio (HERESY 3006, the Windows tools' critic of 25.11.2026: the report showed
// none): 2989's runtime\<name>\ (FFmpeg, FluidSynth) and 2992's natives beside the engine (engine\cuda, then engine\cpu). Args make it say its
// version and end; a program with none it is safe to start for that (a server, a tool that only prints its usage) is named by its size.
type BundledTool struct {
	Name string   // the program, without .exe
	Dir  []string // under the Studio's folder; nil: beside the engine
	Args []string // nil: not started for the report
	What string   // what brings it when it is missing
}

var BundledTools = []BundledTool{
	{"ffmpeg", []string{"runtime", "ffmpeg"}, []string{"-hide_banner", "-version"}, "Engine → Models → Windows programs brings it"},
	{"ffprobe", []string{"runtime", "ffmpeg"}, []string{"-hide_banner", "-version"}, "Engine → Models → Windows programs brings it"},
	{"fluidsynth", []string{"runtime", "fluidsynth"}, []string{"--version"}, "Engine → Models → Windows programs brings it"},
	{"llama-server", nil, []string{"--version"}, "the Windows package brings it"},
	{"llama-mtmd-cli", nil, []string{"--version"}, "the Windows package brings it"},
	{"ruach-muscriptor", nil, nil, "the Windows package brings it"},
	{"audiocpp_server", nil, nil, "the Windows package brings it"},
}

// toolRow: where t is (each copy, the first one asked) and what it says of its version; where it is missing, where it was looked for and what
// brings it. A program that does not start says why, never an empty row.
func (s *Studio) toolRow(l Layout, t BundledTool) string {
	dirs := [][]string{t.Dir}
	if t.Dir == nil {
		dirs = [][]string{{"engine", "cuda"}, {"engine", "cpu"}}
	}
	var found, looked []string
	for _, d := range dirs {
		p := l.at(append(append([]string{}, d...), t.Name+".exe")...)
		looked = append(looked, strings.Join(d, "\\"))
		if isFile(p) {
			found = append(found, p)
		}
	}
	if len(found) == 0 {
		return "not in " + strings.Join(looked, " or ") + ": " + t.What
	}
	where := make([]string, len(found))
	for i, p := range found {
		where[i] = rel(l, p)
	}
	var said string
	if t.Args == nil {
		st, _ := os.Stat(found[0])
		said = fmt.Sprintf("%.1f MB (not started for the report: it has no version to say)", float64(st.Size())/(1<<20))
	} else {
		// HERESY 3015: each copy asked in turn until one says its version: engine\cuda's needs the driver's nvcuda.dll, so on a computer with
		// no NVIDIA driver it cannot start (0xc0000135) while engine\cpu's, the one the Studio runs there, answers; rc3's first Windows run's
		// report said «does not start» of a llama-server that ran. The copies that did not answer are said beside the one that did
		var failed []string
		for i, p := range found {
			out, err := s.P.Output(15*time.Second, p, t.Args...)
			if line := firstLine(out); line != "" {
				said = line
				if i > 0 {
					said += " (" + where[i] + "; " + strings.Join(failed, "; ") + ")"
				}
				break
			}
			why := "says nothing of its version"
			if err != nil {
				why = "does not start: " + err.Error()
			}
			failed = append(failed, where[i]+" "+why)
		}
		if said == "" && len(found) == 1 {
			said = strings.TrimPrefix(failed[0], where[0]+" ")
		} else if said == "" {
			said = strings.Join(failed, "; ")
		}
	}
	return strings.Join(where, " + ") + " · " + said
}

func rel(l Layout, p string) string {
	if r, err := filepath.Rel(l.Root, p); err == nil && !strings.HasPrefix(r, "..") {
		return r
	}
	return p
}

func firstLine(s string) string {
	s = strings.TrimSpace(s)
	if i := strings.IndexByte(s, '\n'); i >= 0 {
		return strings.TrimSpace(s[:i])
	}
	return s
}

// engineSays: start.py's own lines from the engine's last start (the card, the backbones, the engine it picked, a model missing).
func engineSays(path string) string {
	b, _, err := tailFile(path, 512<<10)
	if err != nil {
		return ""
	}
	lines := strings.Split(strings.ReplaceAll(string(b), "\r\n", "\n"), "\n")
	start := 0
	for i := len(lines) - 1; i >= 0; i-- {
		if strings.HasPrefix(lines[i], "Ruach Studio ") && strings.Contains(lines[i], "http://") {
			start = i
			break
		}
	}
	var out []string
	for _, s := range lines[start:] {
		for _, p := range []string{"Ruach Studio ", "  gpu", "  matmul", "  backbones", "  engine", "guard ", "missing ", "no ", "the engine comes", "the page is missing"} {
			if strings.HasPrefix(s, p) {
				out = append(out, "  "+strings.TrimSpace(s))
				break
			}
		}
		if len(out) >= 12 {
			break
		}
	}
	if len(out) == 0 {
		return ""
	}
	return strings.Join(out, "\n") + "\n"
}

// tailFile reads the last max bytes of path from a line's start; skipped is how many bytes were left out before them.
func tailFile(path string, max int64) ([]byte, int64, error) {
	f, err := os.Open(path)
	if err != nil {
		return nil, 0, err
	}
	defer f.Close()
	st, err := f.Stat()
	if err != nil {
		return nil, 0, err
	}
	off := int64(0)
	if st.Size() > max {
		off = st.Size() - max
	}
	if _, err := f.Seek(off, io.SeekStart); err != nil {
		return nil, 0, err
	}
	r := bufio.NewReader(f)
	if off > 0 {
		skip, _ := r.ReadBytes('\n')
		off += int64(len(skip))
	}
	b, err := io.ReadAll(r)
	return b, off, err
}

// Report gathers the tester's report into dir as RuachStudio-report-<date>-<time>.zip (whole or not at all) and returns its path.
func (s *Studio) Report(ctx context.Context, dir string) (string, error) {
	l := s.Cfg.Layout
	now := time.Now()
	if err := os.MkdirAll(dir, 0o755); err != nil {
		return "", err
	}
	name := filepath.Join(dir, "RuachStudio-report-"+now.Format("20060102-150405")+".zip")
	part := name + ".part"
	f, err := os.Create(part)
	if err != nil {
		return "", err
	}
	z := zip.NewWriter(f)
	put := func(n string, b []byte) error {
		w, err := z.CreateHeader(&zip.FileHeader{Name: n, Method: zip.Deflate, Modified: now})
		if err != nil {
			return err
		}
		_, err = w.Write(b)
		return err
	}
	head := fmt.Sprintf("Ruach Studio · a tester's report · %s\n%s\n\n", now.Format("2006-01-02 15:04:05 -0700"), ReportNotice)
	werr := put("report.txt", []byte(strings.ReplaceAll(head+s.Summary(ctx), "\n", "\r\n")))
	var logs []string
	// HERESY 3301 (the 2.1.2 Windows VM round 3: the report made right after an install stopped said nothing of why): install.ps1's console
	// as it kept it (logs\install.log)
	for _, n := range []string{"launcher", "install", "lab", "engine", "radio"} { // HERESY 3553: the Broadcaster's keeper too
		p := filepath.Join(l.Logs(), n+".log")
		logs = append(logs, Rotated(p), p)
	}
	// and what its tower and the air of each channel said; not the words of a stream sent elsewhere (send-*.log): where to is the owner's own matter
	for _, n := range []string{"tower.log", "air-*.log"} {
		more, _ := filepath.Glob(l.at("user", "radio", "run", "log", n))
		logs = append(logs, more...)
	}
	for _, p := range logs {
		if werr != nil {
			break
		}
		b, skipped, err := tailFile(p, ReportLogMax)
		if err != nil {
			continue
		}
		b = withoutSongWords(b)
		if skipped > 0 {
			b = append([]byte(fmt.Sprintf("[the first %.1f MB of this log left out]\n", float64(skipped)/(1<<20))), b...)
		}
		werr = put("logs/"+filepath.Base(p), b)
	}
	if b, err := os.ReadFile(filepath.Join(l.Root, "BUILD.txt")); err == nil && werr == nil {
		werr = put("BUILD.txt", b)
	}
	if out, err := s.P.Output(20*time.Second, "nvidia-smi"); err == nil && werr == nil {
		werr = put("nvidia-smi.txt", []byte(out))
	}
	if err := z.Close(); werr == nil {
		werr = err
	}
	if err := f.Close(); werr == nil {
		werr = err
	}
	if werr != nil {
		_ = os.Remove(part)
		return "", werr
	}
	if err := os.Rename(part, name); err != nil {
		return "", err
	}
	s.say("tester's report: %s", name)
	return name, nil
}

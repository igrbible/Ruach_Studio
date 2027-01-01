// Package winos is the native launcher's Windows: services started hidden in a job object, the install in a console of its own,
// Edge's app window, Explorer, message boxes, one instance at a time. The files without a build tag build everywhere, so the
// decisions run on Linux in tests (testdata/e2e-native.sh); the *_windows.go files are Windows-only.
package winos

import (
	"fmt"
	"os"
	"strings"

	"github.com/igrbible/ruach-launcher/internal/app"
)

// Console UI: questions are answered by RUACH_LAUNCHER_ANSWER (yes/no, default yes), so a scripted run decides.
type ConsoleUI struct{}

func (ConsoleUI) Status(m string)   { fmt.Println("[status]", m) }
func (ConsoleUI) Info(t, m string)  { fmt.Printf("[info] %s: %s\n", t, oneline(m)) }
func (ConsoleUI) Error(t, m string) { fmt.Printf("[error] %s: %s\n", t, oneline(m)) }
func (ConsoleUI) Ask(t, m string) bool {
	yes := os.Getenv("RUACH_LAUNCHER_ANSWER") != "no"
	fmt.Printf("[ask] %s: %s → %v\n", t, oneline(m), yes)
	return yes
}

// Choose: RUACH_LAUNCHER_ANSWER again: no is none of them, all the second, else the first
func (ConsoleUI) Choose(q app.Question) int {
	n := 0
	switch os.Getenv("RUACH_LAUNCHER_ANSWER") {
	case "no":
		n = -1
	case "all":
		n = 1
	}
	fmt.Printf("[choose] %s: %s", q.Title, oneline(q.Head+" "+q.Text))
	for _, b := range q.Buttons {
		fmt.Printf(" [%s: %s]", b.Label, oneline(b.Note))
	}
	fmt.Printf(" %s → %d\n", q.Foot, n)
	return n
}

func oneline(s string) string { return strings.Join(strings.Fields(s), " ") }

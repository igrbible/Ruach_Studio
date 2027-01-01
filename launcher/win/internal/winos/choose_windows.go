//go:build windows

package winos

// choose_windows.go (HERESY 3539): a question with ways of its own, Windows' task dialog with command links (comctl32 6, which the manifest names).
// Where it cannot be had, a message box asks the same: Yes the first way, No the second, Cancel none.

import (
	"encoding/binary"
	"runtime"
	"strings"
	"unsafe"

	"golang.org/x/sys/windows"

	"github.com/igrbible/ruach-launcher/internal/app"
)

const (
	tdfAllowCancel  = 0x0008
	tdfCommandLinks = 0x0010
	tdcbfCancel     = 0x0008
	mbYesNoCancel   = 0x3
	idNo            = 7
	firstLink       = 1000
)

var procTaskDialogIndirect = windows.NewLazySystemDLL("comctl32.dll").NewProc("TaskDialogIndirect")

// TASKDIALOGCONFIG and TASKDIALOG_BUTTON are packed to one byte (commctrl.h: pshpack1), which a Go struct cannot be: 160 and 12 bytes on x64,
// written field by field
const (
	configSize = 160
	buttonSize = 12
)

// dialogKeep holds what the dialog's config points to by number. A package's variable, so all of it lies on the heap: small slices that do not escape
// lie on the goroutine's stack (Go 1.25 and later), and a stack that grows moves, leaving Windows with an address where nothing is any more
// (the check of 3539: the compiler put the buttons there).
var dialogKeep struct {
	words   []*uint16
	buttons []byte
}

func (BoxUI) Choose(q app.Question) int {
	if n, ok := taskDialog(q); ok {
		return n
	}
	var b strings.Builder
	b.WriteString(q.Head + "\n\n" + q.Text)
	for i, w := range q.Buttons {
		if i < 2 {
			b.WriteString("\n\n" + [...]string{"Yes: ", "No: "}[i] + w.Label + ". " + w.Note)
		}
	}
	b.WriteString("\n\n" + q.Foot)
	switch messageBox(q.Title, b.String(), mbYesNoCancel|mbIconQuestion) {
	case idYes:
		return 0
	case idNo:
		return 1
	}
	return -1
}

func taskDialog(q app.Question) (int, bool) {
	if unsafe.Sizeof(uintptr(0)) != 8 || procTaskDialogIndirect.Find() != nil {
		return 0, false
	}
	dialogKeep.words = nil // every string lives until the dialog is closed
	str := func(s string) uint64 {
		p, err := windows.UTF16PtrFromString(s)
		if err != nil {
			return 0
		}
		dialogKeep.words = append(dialogKeep.words, p)
		return uint64(uintptr(unsafe.Pointer(p)))
	}
	le := binary.LittleEndian
	buttons := make([]byte, buttonSize*len(q.Buttons))
	dialogKeep.buttons = buttons
	for i, b := range q.Buttons {
		le.PutUint32(buttons[i*buttonSize:], uint32(firstLink+i))
		le.PutUint64(buttons[i*buttonSize+4:], str(b.Label+"\n"+b.Note)) // a command link: its note after the line's end
	}
	c := make([]byte, configSize)
	le.PutUint32(c[0:], configSize)                                    // cbSize
	le.PutUint32(c[20:], tdfAllowCancel|tdfCommandLinks)               // dwFlags
	le.PutUint32(c[24:], tdcbfCancel)                                  // dwCommonButtons
	le.PutUint64(c[28:], str(q.Title))                                 // pszWindowTitle
	le.PutUint64(c[44:], str(q.Head))                                  // pszMainInstruction
	le.PutUint64(c[52:], str(q.Text))                                  // pszContent
	le.PutUint32(c[60:], uint32(len(q.Buttons)))                       // cButtons
	le.PutUint64(c[64:], uint64(uintptr(unsafe.Pointer(&buttons[0])))) // pButtons
	le.PutUint32(c[72:], firstLink)                                    // nDefaultButton
	le.PutUint64(c[132:], str(q.Foot))                                 // pszFooter
	var pressed int32
	hr, _, _ := procTaskDialogIndirect.Call(uintptr(unsafe.Pointer(&c[0])), uintptr(unsafe.Pointer(&pressed)), 0, 0)
	runtime.KeepAlive(c)
	if int32(hr) < 0 {
		return 0, false
	}
	if n := int(pressed) - firstLink; n >= 0 && n < len(q.Buttons) {
		return n, true
	}
	return -1, true
}

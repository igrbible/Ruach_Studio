//go:build windows

package winos

// winos_windows.go: the launcher's Windows beside native_windows.go: a console program started hidden, Edge's app window, one instance at a time,
// message boxes. (The WSL package's UAC elevation, RunOnce resume and wsl.exe consoles went out with it: HERESY 2990.)

import (
	"errors"
	"os"
	"os/exec"
	"path/filepath"
	"sync"
	"syscall"
	"time"
	"unsafe"

	"golang.org/x/sys/windows"
	"golang.org/x/sys/windows/registry"
)

const (
	createNoWindow   = 0x08000000
	createNewConsole = 0x00000010
	mbOK             = 0x0
	mbYesNo          = 0x4
	mbIconError      = 0x10
	mbIconQuestion   = 0x20
	mbIconInfo       = 0x40
	mbSetForeground  = 0x10000 // HERESY 3302: a box asked for by a second start comes to the front
	idYes            = 6
	asfwAny          = 0xFFFFFFFF
)

var (
	user32         = windows.NewLazySystemDLL("user32.dll")
	procMessageBox = user32.NewProc("MessageBoxW")
	// HERESY 3208: the Studio's window found, brought forward and sized (fit.go)
	procGetWindowTextW      = user32.NewProc("GetWindowTextW")
	procGetWindowRect       = user32.NewProc("GetWindowRect")
	procSetWindowPos        = user32.NewProc("SetWindowPos")
	procShowWindow          = user32.NewProc("ShowWindow")
	procSetForegroundWindow = user32.NewProc("SetForegroundWindow")
	procIsIconic            = user32.NewProc("IsIconic")
	procIsZoomed            = user32.NewProc("IsZoomed")
	procMonitorFromWindow   = user32.NewProc("MonitorFromWindow")
	procGetMonitorInfoW     = user32.NewProc("GetMonitorInfoW")
	procGetDpiForWindow     = user32.NewProc("GetDpiForWindow")
	// HERESY 3302: a second start lets the launcher it wakes bring its box or the Studio's window forward
	procAllowSetForegroundWindow = user32.NewProc("AllowSetForegroundWindow")
)

// hideWindow: the launcher is a GUI program; a console program it starts would flash a console window without this.
func hideWindow(c *exec.Cmd) {
	c.SysProcAttr = &syscall.SysProcAttr{HideWindow: true, CreationFlags: createNoWindow}
}

// edgePath: Edge's App Paths entry, else its usual places.
func edgePath() string {
	for _, root := range []registry.Key{registry.CURRENT_USER, registry.LOCAL_MACHINE} {
		if k, err := registry.OpenKey(root, `SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe`, registry.QUERY_VALUE); err == nil {
			p, _, err := k.GetStringValue("")
			k.Close()
			if err == nil && fileExists(p) {
				return p
			}
		}
	}
	for _, env := range []string{"ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"} {
		p := filepath.Join(os.Getenv(env), `Microsoft\Edge\Application\msedge.exe`)
		if fileExists(p) {
			return p
		}
	}
	return ""
}

func fileExists(p string) bool { st, err := os.Stat(p); return err == nil && !st.IsDir() }

// OpenApp shows the page in Edge's app window (no tabs, no address bar: the PWA's own look); without Edge, the default browser.
// HERESY 3208: the Studio's window already open is brought forward, not a second one opened beside it; a new one is sized (fit.go) when it
// shows, waited for up to 20 s (OpenApp runs off the tray's loop, in its own goroutine, or as a second launcher's last act).
func (NativePlatform) OpenApp(url string) error {
	if h := studioWindow(); h != 0 {
		raise(h)
		fit(h)
		return nil
	}
	if e := edgePath(); e != "" {
		c := exec.Command(e, "--app="+url)
		if err := c.Start(); err == nil {
			rel := c.Process.Release()
			for end := time.Now().Add(20 * time.Second); time.Now().Before(end); time.Sleep(250 * time.Millisecond) {
				if h := studioWindow(); h != 0 {
					fit(h)
					break
				}
			}
			return rel
		}
	}
	return exec.Command("rundll32", "url.dll,FileProtocolHandler", url).Start()
}

const (
	swRestore               = 9
	swpNoZOrder             = 0x0004
	swpNoActivate           = 0x0010
	monitorDefaultToNearest = 2
)

type monitorInfo struct {
	Size    uint32
	Monitor windows.Rect
	Work    windows.Rect
	Flags   uint32
}

var (
	enumOnce sync.Once
	enumCB   uintptr
	enumMu   sync.Mutex
	enumHit  windows.HWND
)

// studioWindow: the Studio's own window, an Edge (Chromium) app window shown and titled as the page; 0 when none is open. A browser's tab of
// the page is not it: its window's title carries the browser's name after the page's.
func studioWindow() windows.HWND {
	enumOnce.Do(func() {
		enumCB = windows.NewCallback(func(h windows.HWND, _ uintptr) uintptr {
			if !windows.IsWindowVisible(h) {
				return 1
			}
			cls := make([]uint16, 64)
			if n, _ := windows.GetClassName(h, &cls[0], int32(len(cls))); n == 0 || windows.UTF16ToString(cls[:n]) != "Chrome_WidgetWin_1" {
				return 1
			}
			t := make([]uint16, 128)
			n, _, _ := procGetWindowTextW.Call(uintptr(h), uintptr(unsafe.Pointer(&t[0])), uintptr(len(t)))
			if windows.UTF16ToString(t[:n]) == StudioTitle {
				enumHit = h
				return 0
			}
			return 1
		})
	})
	enumMu.Lock()
	defer enumMu.Unlock()
	enumHit = 0
	_ = windows.EnumWindows(enumCB, nil)
	return enumHit
}

// raise: a minimized window restored, then brought to the front (the tray's click gives the launcher the right to).
func raise(h windows.HWND) {
	if r, _, _ := procIsIconic.Call(uintptr(h)); r != 0 {
		procShowWindow.Call(uintptr(h), swRestore)
	}
	procSetForegroundWindow.Call(uintptr(h))
}

// fit: the window grown as fitBox says on the screen it stands on, at that screen's scale; a maximized one left as it is.
func fit(h windows.HWND) {
	if r, _, _ := procIsZoomed.Call(uintptr(h)); r != 0 {
		return
	}
	var cur windows.Rect
	if r, _, _ := procGetWindowRect.Call(uintptr(h), uintptr(unsafe.Pointer(&cur))); r == 0 {
		return
	}
	m, _, _ := procMonitorFromWindow.Call(uintptr(h), monitorDefaultToNearest)
	mi := monitorInfo{Size: uint32(unsafe.Sizeof(monitorInfo{}))}
	if m == 0 {
		return
	}
	if r, _, _ := procGetMonitorInfoW.Call(m, uintptr(unsafe.Pointer(&mi))); r == 0 {
		return
	}
	dpi := 96
	if procGetDpiForWindow.Find() == nil {
		if d, _, _ := procGetDpiForWindow.Call(uintptr(h)); d > 0 {
			dpi = int(d)
		}
	}
	to, ok := fitBox(box{int(cur.Left), int(cur.Top), int(cur.Right), int(cur.Bottom)},
		box{int(mi.Work.Left), int(mi.Work.Top), int(mi.Work.Right), int(mi.Work.Bottom)}, dpi)
	if !ok {
		return
	}
	procSetWindowPos.Call(uintptr(h), 0, uintptr(to.L), uintptr(to.T), uintptr(to.R-to.L), uintptr(to.B-to.T), swpNoZOrder|swpNoActivate)
}

// SingleInstance holds a named mutex; already is true when another launcher holds it.
func SingleInstance(name string) (release func(), already bool) {
	n, _ := windows.UTF16PtrFromString(`Local\` + name)
	h, err := windows.CreateMutex(nil, false, n)
	if errors.Is(err, windows.ERROR_ALREADY_EXISTS) {
		if h != 0 {
			windows.CloseHandle(h)
		}
		return func() {}, true
	}
	return func() { windows.CloseHandle(h) }, false
}

// Wakes: HERESY 3302 (the 2.1.2 Windows VM round 3, 07.12.2026: after an install that stopped, a second start of RuachStudio.exe only opened a
// page saying the Studio was not running, while the first launcher held the single instance in the tray): the launcher that holds it listens
// on a named event of its own, and each time a second start sets it, one value comes on the channel (nil when the event cannot be made).
func Wakes(name string) <-chan struct{} {
	n, err := windows.UTF16PtrFromString(`Local\` + name + "-wake")
	if err != nil {
		return nil
	}
	h, _ := windows.CreateEvent(nil, 0, 0, n) // auto-reset; ERROR_ALREADY_EXISTS still gives the handle
	if h == 0 {
		return nil
	}
	ch := make(chan struct{}, 1)
	go func() {
		for {
			if ev, err := windows.WaitForSingleObject(h, windows.INFINITE); err != nil || ev != windows.WAIT_OBJECT_0 {
				return
			}
			select {
			case ch <- struct{}{}:
			default: // one already waits to be taken: the same ask
			}
		}
	}()
	return ch
}

// Wake: a second start asks the launcher that holds the single instance to bring the Studio up, first letting it come to the front (its
// question box, the Studio's window); false when none listens (a launcher from before HERESY 3302 holds it).
func Wake(name string) bool {
	n, err := windows.UTF16PtrFromString(`Local\` + name + "-wake")
	if err != nil {
		return false
	}
	h, err := windows.OpenEvent(windows.EVENT_MODIFY_STATE, false, n)
	if err != nil || h == 0 {
		return false
	}
	defer windows.CloseHandle(h)
	procAllowSetForegroundWindow.Call(uintptr(asfwAny))
	return windows.SetEvent(h) == nil
}

func messageBox(title, text string, flags uintptr) int {
	t, _ := windows.UTF16PtrFromString(title)
	m, _ := windows.UTF16PtrFromString(text)
	r, _, _ := procMessageBox.Call(0, uintptr(unsafe.Pointer(m)), uintptr(unsafe.Pointer(t)), flags|mbSetForeground)
	return int(r)
}

// BoxUI: questions and notices in message boxes; the status line goes to a callback (the tray's tooltip).
type BoxUI struct{ OnStatus func(string) }

func (u BoxUI) Status(m string) {
	if u.OnStatus != nil {
		u.OnStatus(m)
	}
}
func (BoxUI) Info(t, m string)  { messageBox(t, m, mbOK|mbIconInfo) }
func (BoxUI) Error(t, m string) { messageBox(t, m, mbOK|mbIconError) }
func (BoxUI) Ask(t, m string) bool {
	return messageBox(t, m, mbYesNo|mbIconQuestion) == idYes
}

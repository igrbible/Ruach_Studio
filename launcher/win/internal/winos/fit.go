package winos

// fit.go: the size of the Studio's window, kept apart from Windows' calls so the tests reach it on any system.
//
// HERESY 3208 (the 2.1.0 Windows soak, round 7: Edge opened the Studio's app window about 930 px wide, where the page's bar breaks, and the tray's
// Open made a second window beside the first): the Studio's window is Edge's app window titled as the page; one open is brought forward, and a
// window narrower than the page's comfortable width is grown to 88 % of its screen's work area, centred. A width the user gave it at or above
// that, Edge keeps as the app window's own placement and this leaves it; a maximized window is the user's too.

const (
	StudioTitle   = "Ruach Studio" // the page's <title>, which an Edge app window takes as its own
	comfortWidth  = 1280           // CSS pixels (96 dpi): below it the page's bar crowds
	comfortHeight = 720
	sharePct      = 88 // of the screen's work area, for a window that opened too narrow
)

type box struct{ L, T, R, B int }

// fitBox: where a window at cur goes on a screen whose work area is work, at dpi (96 is 100 %); false when it stays as it is: as wide as
// the comfortable width already (or as the work area, on a smaller screen).
func fitBox(cur, work box, dpi int) (box, bool) {
	if dpi <= 0 {
		dpi = 96
	}
	ww, wh := work.R-work.L, work.B-work.T
	if ww <= 0 || wh <= 0 {
		return cur, false
	}
	minW := min(comfortWidth*dpi/96, ww)
	if cur.R-cur.L >= minW {
		return cur, false
	}
	w := max(ww*sharePct/100, minW)
	h := max(wh*sharePct/100, min(comfortHeight*dpi/96, wh))
	x, y := work.L+(ww-w)/2, work.T+(wh-h)/2
	return box{x, y, x + w, y + h}, true
}

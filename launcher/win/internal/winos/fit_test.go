package winos

import "testing"

// HERESY 3208: the Studio's window grown when it opens too narrow, left as it is otherwise.
func TestFitBox(t *testing.T) {
	work := box{0, 0, 1920, 1040} // a 1920 × 1080 screen less its taskbar
	cases := []struct {
		name string
		cur  box
		dpi  int
		want box
		move bool
	}{
		{"the soak's window, 930 px wide: 88 % of the work area, centred", box{100, 100, 1030, 900}, 96, box{115, 62, 1804, 977}, true},
		{"a width the user gave it, 1400: left as it is", box{10, 10, 1410, 800}, 96, box{10, 10, 1410, 800}, false},
		{"at 150 % a 1500-px window is under 1280 CSS px: grown, never below 1920", box{0, 0, 1500, 900}, 144, box{0, 0, 1920, 1040}, true},
		{"a small screen, 1366 × 728: never below 1280 × 720, centred", box{0, 0, 1000, 600}, 96, box{43, 4, 1323, 724}, true},
		{"a smaller one, 1024 × 700: its whole work area", box{0, 0, 800, 600}, 96, box{0, 0, 1024, 700}, true},
	}
	for _, c := range cases {
		w := work
		switch c.name[:9] {
		case "a small s":
			w = box{0, 0, 1366, 728}
		case "a smaller":
			w = box{0, 0, 1024, 700}
		}
		got, move := fitBox(c.cur, w, c.dpi)
		if move != c.move || got != c.want {
			t.Errorf("%s: got %v %v, want %v %v", c.name, got, move, c.want, c.move)
		}
	}
	if _, move := fitBox(box{0, 0, 900, 600}, box{0, 0, 0, 0}, 96); move {
		t.Errorf("no work area: nothing moved")
	}
}

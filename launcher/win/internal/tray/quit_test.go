package tray

import "testing"

func TestNoToQuitStays(t *testing.T) {
	c := make(chan struct{}, 3)
	c <- struct{}{}
	c <- struct{}{}
	c <- struct{}{}
	asked := 0
	untilQuit(c, func() bool { asked++; return asked == 2 })
	if asked != 2 || len(c) != 1 {
		t.Fatalf("asked %d time(s), %d click(s) left", asked, len(c))
	}
}

package tray

// untilQuit returns when a click on Quit was meant. HERESY 3554: a No to «The Radio is on the air. Quit all the same?» ended the launcher, the Studio and the air none the less.
func untilQuit(clicked <-chan struct{}, meant func() bool) {
	for range clicked {
		if meant() {
			return
		}
	}
}

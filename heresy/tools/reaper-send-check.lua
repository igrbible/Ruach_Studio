-- DAW Ф5 · 07: «Ruach - Send stem to the Studio» run without REAPER (any Lua 5.3 or 5.4 with curl: texlua, lua5.4): a stub of the REAPER calls it makes (a project the Studio exported: its notes, a
-- track playing audio/05-guitar.wav), its render answered by a file of the lane's length, its POST going to reaper_send_mock.py over curl as it would to the
-- Studio. Checked: the take and the lane read from the project, the token sent, the render's settings (bounds, rate, 32-bit float, the track soloed,
-- the master transparent) and every one of them put back, the answer in its words; the notes' «Ruach printed LANE: {…}» line of that lane (not
-- another's) sent as «printed» whole at the body's start (printed_bytes, never the address), and none sent when the notes have none; a refused lane said; a track that is the take's own mix not sent.
--     python3 heresy/tools/reaper_send_mock.py 18777 /tmp/mock-log.json TOKEN &
--     texlua heresy/tools/reaper-send-check.lua heresy/root/extras/reaper 18777 TOKEN STEM.wav     (a WAV of 3.5 s; the POSTs it made in the log)
local DIR, PORT, TOKEN, WAV = arg[1], arg[2], arg[3], arg[4]
local bad, n = 0, 0
local function check(what, ok, got) n = n + 1; print((ok and "  ok    " or "  FAIL  ") .. what .. (ok and "" or "  (" .. tostring(got) .. ")")); if not ok then bad = bad + 1 end end
local ext, info, sinfo, said, cmds = {}, {}, {}, {}, {}
local function track(name, file) return { name = name, file = file, v = { I_SOLO = 0, D_VOL = 1, D_PAN = 0, I_FXEN = 1, B_MUTE = 0, D_WIDTH = 1, I_PANMODE = 6, D_DUALPANL = -1, D_DUALPANR = 1 },
  envs = {} } end
local function env(name, act) return { name = name, chunk = "<VOLENV2\nEGUID {x}\nACT " .. act .. " -1\nVIS 1 1 1\nPT 0 1 0\n>" } end
local tracks, master, selected, notes
local function setup(file)
  tracks = { track("Mix", "/p/audio/00-mix.wav"), track("Guitar", file), track("Drums", "/p/audio/03-drums.wav") }
  tracks[3].v.I_SOLO = 2                                   -- the user's own solo, to be put back
  tracks[2].v.D_VOL = 0.79; tracks[2].v.D_DUALPANL = -0.3; tracks[2].v.D_DUALPANR = 1; tracks[2].v.B_MUTE = 1   -- the lane's fader, pan and mute out of the Studio
  tracks[2].envs = { env("Volume", 1), env("Pan (Left)", 1), env("Mute", 0) }
  master = track("MASTER", nil); master.v.D_VOL = 0.5; master.v.D_PAN = 0.3; master.v.I_FXEN = 1; master.v.B_MUTE = 0
  master.envs = { env("Volume", 1), env("Tempo map", 1) }
  info = { RENDER_SETTINGS = 1, RENDER_BOUNDSFLAG = 1, RENDER_STARTPOS = 0, RENDER_ENDPOS = 0, RENDER_SRATE = 44100, RENDER_CHANNELS = 2, RENDER_TAILFLAG = 2,
           RENDER_ADDTOPROJ = 1, RENDER_DITHER = 3, RENDER_NORMALIZE = 1 }
  sinfo = { RENDER_FILE = "/srv/renders", RENDER_PATTERN = "$project", RENDER_FORMAT = "Y2FsZg==" }
  selected = tracks[2]
end
local function copy(t) local o = {} for k, v in pairs(t) do o[k] = v end return o end
local res = os.tmpname(); os.remove(res); os.execute('mkdir -p "' .. res .. '"')
reaper = {
  get_action_context = function() return false, DIR .. "/Ruach - Send stem to the Studio.lua" end,
  GetExtState = function(s, k) return ext[s .. "/" .. k] or "" end,
  SetExtState = function(s, k, v) ext[s .. "/" .. k] = v end,
  time_precise = function() return os.clock() end,
  ShowMessageBox = function(t) said[#said + 1] = t end,
  GetResourcePath = function() return res end,
  RecursiveCreateDirectory = function(d) os.execute('mkdir -p "' .. d .. '"') end,
  GetSelectedTrack = function() return selected end,
  GetTrackName = function(t) return true, t.name end,
  GetSetProjectNotes = function() return notes end,
  CountTrackMediaItems = function(t) return t.file and 1 or 0 end,
  GetTrackMediaItem = function(t) return t end,
  GetActiveTake = function(it) return it end,
  TakeIsMIDI = function() return false end,
  GetMediaItemTake_Source = function(tk) return tk end,
  GetMediaSourceFileName = function(src) return src.file end,
  GetMasterTrack = function() return master end,
  CountTracks = function() return #tracks end,
  GetTrack = function(_, i) return tracks[i + 1] end,
  GetMediaTrackInfo_Value = function(t, k) return t.v[k] end,
  SetMediaTrackInfo_Value = function(t, k, v) t.v[k] = v end,
  GetSetProjectInfo = function(_, k, v, set) if set then info[k] = v end return info[k] end,
  GetSetProjectInfo_String = function(_, k, v, set) if set then sinfo[k] = v end return true, sinfo[k] end,
  PreventUIRefresh = function() end,
  CountTrackEnvelopes = function(t) return #t.envs end,
  GetTrackEnvelope = function(t, i) return t.envs[i + 1] end,
  GetEnvelopeName = function(e) return true, e.name end,
  GetEnvelopeStateChunk = function(e) return true, e.chunk end,
  SetEnvelopeStateChunk = function(e, c) e.chunk = c; return true end,
  Main_OnCommand = function(c)
    local acts = {}
    for _, t in ipairs({ tracks[2], master }) do for _, e in ipairs(t.envs) do acts[#acts + 1] = e.chunk:match("\nACT (%d)") end end
    cmds[#cmds + 1] = { c = c, info = copy(info), sinfo = copy(sinfo), solo = { tracks[1].v.I_SOLO, tracks[2].v.I_SOLO, tracks[3].v.I_SOLO },
                        master = copy(master.v), lane = copy(tracks[2].v), acts = table.concat(acts, "") }
    if c == 42230 then os.execute('cp "' .. WAV .. '" "' .. sinfo.RENDER_FILE .. "/" .. sinfo.RENDER_PATTERN .. '.wav"') end
  end,
}
ext["RuachStudio/url"] = "http://127.0.0.1:" .. PORT
ext["RuachStudio/token"] = TOKEN
ext["RuachStudio/test"] = "{}"
local function run() ext["RuachStudio/test_result"] = ""; cmds = {}; dofile(DIR .. "/Ruach - Send stem to the Studio.lua"); return ext["RuachStudio/test_result"] end
local T = "20261202-150000-01-song"

-- 1. a project the Studio exported: the take from its notes, the lane from the track's file
local PRINTED = '{"edits":[{"a":2.5,"b":3.0,"op":"move","to":0.2}],"invert":true,"muted":[[1.0,2.0]],"trim_db":-6.0,"width":0.5}'
notes = "Song\nMade in Ruach Studio, 2026-12-02 16:40: " .. T .. "\n\nStyle: rock\n\nWhat each lane's audio already carries…\r\nRuach printed drums: {\"trim_db\":1.5}\r\n" ..
        "Ruach printed guitar: " .. PRINTED .. "\r\nRuach printed guitar_2: {\"invert\":true}"
setup("/p/audio/05-guitar.wav")
local r = run()
check("sent from a project the Studio exported: the answer in its words", r:match("^ok «From REAPER · Guitar» is a version of the lane «guitar»"), r)
check("the notes' line of that lane went as «printed», whole, at the body's start (not Drums', not guitar_2's), and the Studio's words on it are said",
      r:find("It carries what the project printed into the lane (" .. PRINTED .. ")", 1, true) ~= nil, r)
local c = cmds[1] or { info = {}, sinfo = {}, solo = {}, master = {} }
check("rendered once by «Render project, the most recent settings, auto-close»", #cmds == 1 and c.c == 42230, #cmds)
check("the render: the master mix of the track alone, 0 to the lane's end (3.5 s) at its rate, two sides, WAV 32-bit float, no tail, dither, normalising or adding",
      c.info.RENDER_SETTINGS == 0 and c.info.RENDER_BOUNDSFLAG == 0 and c.info.RENDER_STARTPOS == 0 and c.info.RENDER_ENDPOS == 3.5 and c.info.RENDER_SRATE == 48000
      and c.info.RENDER_CHANNELS == 2 and c.info.RENDER_TAILFLAG == 0 and c.info.RENDER_ADDTOPROJ == 0 and c.info.RENDER_DITHER == 0 and c.info.RENDER_NORMALIZE == 0
      and c.sinfo.RENDER_FORMAT == "ZXZhdyAAAQ==", c.info.RENDER_ENDPOS)
check("while it renders: the track soloed alone (the user's solo lifted), the master at 0 dB, centred, its FX off, not muted",
      c.solo[1] == 0 and c.solo[2] == 2 and c.solo[3] == 0 and c.master.D_VOL == 1 and c.master.D_PAN == 0 and c.master.I_FXEN == 0 and c.master.B_MUTE == 0, table.concat(c.solo, ","))
check("every setting put back: the render's, the solos, the master's",
      info.RENDER_SETTINGS == 1 and info.RENDER_BOUNDSFLAG == 1 and info.RENDER_SRATE == 44100 and info.RENDER_TAILFLAG == 2 and info.RENDER_ADDTOPROJ == 1 and
      info.RENDER_DITHER == 3 and info.RENDER_NORMALIZE == 1 and sinfo.RENDER_FILE == "/srv/renders" and sinfo.RENDER_PATTERN == "$project" and
      sinfo.RENDER_FORMAT == "Y2FsZg==" and tracks[3].v.I_SOLO == 2 and tracks[2].v.I_SOLO == 0 and master.v.D_VOL == 0.5 and master.v.D_PAN == 0.3 and master.v.I_FXEN == 1)
local lst = io.open(res .. "/ruach_send", "r")
local left = io.popen('ls "' .. res .. '/ruach_send" | wc -l'):read("*a")
check("the rendered file removed once sent", tonumber(left) == 0, left)
check("before its fader: the lane's fader at 0 dB, its pan at the centre (dual: -1, 1), unmuted; its level, pan and mute envelopes and the master's off, the tempo map not",
      c.lane.D_VOL == 1 and c.lane.D_DUALPANL == -1 and c.lane.D_DUALPANR == 1 and c.lane.B_MUTE == 0 and c.acts == "00001", c.acts)
check("…and all of it back after", tracks[2].v.D_VOL == 0.79 and tracks[2].v.D_DUALPANL == -0.3 and tracks[2].v.B_MUTE == 1 and
      tracks[2].envs[1].chunk:match("\nACT 1") and tracks[2].envs[2].chunk:match("\nACT 1") and tracks[2].envs[3].chunk:match("\nACT 0") and master.envs[1].chunk:match("\nACT 1"))
-- 1b. a project whose notes name nothing printed: no «printed» goes
notes = "Song\nMade in Ruach Studio, 2026-12-02 16:40: " .. T .. "\n\nStyle: rock"
setup("/p/audio/05-guitar.wav")
r = run()
check("notes that name nothing printed: sent without «printed», nothing said of it", r:match("^ok ") and not r:find("carries", 1, true), r)
-- 2. a lane the Studio refuses (its length): said, not swallowed
setup("/p/audio/03-drums.wav")
r = run()
check("a stem the Studio refuses: its words said", r:match("^refused The Studio did not take it %(400%): the stem is 0:03.560 long"), r)
-- 3. the take's own mix and the Rest are no lane
setup("/p/audio/00-mix.wav")
r = run()
check("the take's own mix is not sent (no render, no POST)", #cmds == 0 and said[#said]:match("the take as it came"), said[#said])
-- 4. a project of one's own, not the Studio's: in the check the dialog is not opened, it says so
notes = "my own song"
setup("/p/Media/guitar take.wav")
r = run()
check("a project the Studio did not export asks the take and the lane (the check stops at the question)", r == "asked", r)
print(bad == 0 and ("all passed, " .. n) or (bad .. " FAILED of " .. n))
os.exit(bad == 0 and 0 or 1)

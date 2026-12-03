-- @description Ruach Studio: send a stem to the Studio
-- @about Renders the selected track from the song's start to its end at the lane's sample rate: its own sound, its items and its effects, before its
--   fader (its fader at 0 dB, its pan at the centre, their envelopes and the master's set aside while it renders: the Studio's DAW has a fader and a pan
--   of its own for the lane, so they are not counted twice), in 32-bit float (a hot track comes back unclipped), and sends it to Ruach Studio as a new
--   version of the lane it was made from, beside the versions the lane has: heard, compared and comped there as any other. The take and the lane come
--   from the project the Studio exported (its notes name the take, the track's file names the lane), else they are asked; the notes' «Ruach printed
--   LANE: {…}» line, what the Studio printed into the lane's audio (its trim, polarity, width, silences, moves), goes with it, so the Studio sets those
--   settings aside on the version and nothing is heard twice. The Studio takes a stem of the lane's length (within 0.05 s) at its sample rate, and
--   says why when it does not.
-- DAW Ф5 · 07 · the API: docs/API.md (POST /api/v1/takes/NAME/version) · the studio's address and token: "Ruach - Settings"
-- 2.2.0, experimental: the Studio answers it only with Engine → Defaults → «DAW: next features» on; otherwise it says so, and this action says its words
local R = dofile(({reaper.get_action_context()})[2]:match("^(.*[/\\])") .. "ruach_common.lua")

local test = R.setting("test", "")                -- the studio's own check runs it here without a dialog (never set by hand)
local T = test ~= "" and R.decode(test) or {}

-- the Studio's words on a refusal, or what came instead of them (a proxy's empty answer, a curl that reached nothing)
local function why(code, a)
  local w = tostring((type(a) == "table" and a.error) or a or ""):gsub("^%s+", ""):sub(1, 300)
  if w ~= "" then return w end
  return code == 0 and "the Studio did not answer (its address and token: Ruach - Settings)" or "HTTP " .. code .. ", with no words"
end

local track = reaper.GetSelectedTrack(0, 0)
if not track then return R.say("Select the track to send first: its sound goes to the Studio as a version of its lane.") end
local _, track_name = reaper.GetTrackName(track)

-- the take: the notes of a project the Studio exported say «Made in Ruach Studio, DATE TIME: NAME»
local function take_of_notes()
  local notes = reaper.GetSetProjectNotes(0, false, "")
  return notes:match("Made in Ruach Studio, %d+%-%d+%-%d+ %d+:%d+: ([^\r\n]+)")
end
-- the lane: the track's sound file in such a project is audio/NN-LANE.wav
local function lane_of_track()
  for k = 0, reaper.CountTrackMediaItems(track) - 1 do
    local tk = reaper.GetActiveTake(reaper.GetTrackMediaItem(track, k))
    if tk and not reaper.TakeIsMIDI(tk) then
      local file = reaper.GetMediaSourceFileName(reaper.GetMediaItemTake_Source(tk), "")
      local lane = (file:match("[^/\\]+$") or ""):match("^%d%d%-(.+)%.wav$")
      if lane then return lane end
    end
  end
end

local take = T.take or take_of_notes()
local lane = T.lane or lane_of_track()
if not take or not lane then
  if test ~= "" then reaper.SetExtState(R.EXT, "test_result", "asked", false); return end
  local ok, answer = reaper.GetUserInputs("Ruach Studio · send a stem", 2, "The take (its name in the Studio),The lane (its name or title),extrawidth=300,separator=\t",
                                         (take or R.setting("last_take", "")) .. "\t" .. (lane or track_name))
  if not ok then return end
  local f = {}
  for v in (answer .. "\t"):gmatch("([^\t]*)\t") do f[#f + 1] = v end
  take, lane = f[1], f[2]
  if take == "" or lane == "" then return R.say("A take and a lane are both needed.") end
end
if lane == "mix" or lane == "rest" then
  return R.say("This track is " .. (lane == "mix" and "the take as it came" or "the Rest") .. ": only a lane's stem goes back as its version.")
end
reaper.SetExtState(R.EXT, "last_take", take, true)

-- the lane's length and rate, from the newest set that has it (the Studio picks the same one)
local code, data = R.call("GET", "/takes/" .. R.escape(take) .. "/lanes")
if code ~= 200 or type(data) ~= "table" then
  return R.say("The Studio did not give the take's lanes (" .. code .. "): " .. why(code, data))
end
local want, set = lane:lower():gsub("_", " "), nil
for _, s in ipairs(data.sets or {}) do
  for _, l in ipairs(s.lanes or {}) do
    if l.name == lane or (l.title or ""):lower():gsub("_", " ") == want then set = s; lane = l.name; break end
  end
  if set then break end
end
if not set then
  local names = {}
  for _, s in ipairs(data.sets or {}) do for _, l in ipairs(s.lanes or {}) do names[#names + 1] = l.name end end
  return R.say("The take has no lane «" .. lane .. "»" .. (#names > 0 and " (its lanes: " .. table.concat(names, ", ") .. ")" or ": it has no set of stems yet") .. ".")
end

-- what the Studio printed into the lane's audio when it exported the project: its notes name it, lane by lane («Ruach printed LANE: {…}»)
local printed = T.printed
if printed == nil then
  for line in (reaper.GetSetProjectNotes(0, false, "") .. "\n"):gmatch("([^\r\n]*)\r?\n") do
    local k, v = line:match("^Ruach printed (.-): (%{.*%})%s*$")
    if k == lane then printed = v end
  end
end

-- render the track alone, before its fader: soloed, its fader at 0 dB and its pan at the centre (dual pan, each side where it is), its and the
-- master's level and pan envelopes bypassed, the master transparent, from 0 to the lane's end at its rate; every setting it touches put back after
local master = reaper.GetMasterTrack(0)
local LEVEL = { ["Volume"] = 1, ["Volume (Pre-FX)"] = 1, ["Pan"] = 1, ["Pan (Pre-FX)"] = 1, ["Pan (Left)"] = 1, ["Pan (Right)"] = 1, ["Pan (Right, Pre-FX)"] = 1,
                ["Width"] = 1, ["Width (Pre-FX)"] = 1, ["Mute"] = 1 }
local envs = {}
for _, t in ipairs({ track, master }) do
  for i = 0, reaper.CountTrackEnvelopes(t) - 1 do
    local env = reaper.GetTrackEnvelope(t, i)
    local _, name = reaper.GetEnvelopeName(env)
    local ok, chunk = reaper.GetEnvelopeStateChunk(env, "", false)
    if ok and LEVEL[name] and chunk:find("\nACT 1") then envs[#envs + 1] = { env, chunk } end
  end
end
local own = {}
for _, k in ipairs({ "D_VOL", "D_PAN", "D_WIDTH", "I_PANMODE", "D_DUALPANL", "D_DUALPANR", "B_MUTE" }) do own[k] = reaper.GetMediaTrackInfo_Value(track, k) end
local nums = { "RENDER_SETTINGS", "RENDER_BOUNDSFLAG", "RENDER_STARTPOS", "RENDER_ENDPOS", "RENDER_SRATE", "RENDER_CHANNELS", "RENDER_TAILFLAG",
               "RENDER_ADDTOPROJ", "RENDER_DITHER", "RENDER_NORMALIZE" }
local strs = { "RENDER_FILE", "RENDER_PATTERN", "RENDER_FORMAT" }
local kept = { num = {}, str = {}, solo = {}, master = { vol = reaper.GetMediaTrackInfo_Value(master, "D_VOL"), pan = reaper.GetMediaTrackInfo_Value(master, "D_PAN"),
               fx = reaper.GetMediaTrackInfo_Value(master, "I_FXEN"), mute = reaper.GetMediaTrackInfo_Value(master, "B_MUTE") } }
for _, k in ipairs(nums) do kept.num[k] = reaper.GetSetProjectInfo(0, k, 0, false) end
for _, k in ipairs(strs) do local _, v = reaper.GetSetProjectInfo_String(0, k, "", false); kept.str[k] = v end
for i = 0, reaper.CountTracks(0) - 1 do local t = reaper.GetTrack(0, i); kept.solo[t] = reaper.GetMediaTrackInfo_Value(t, "I_SOLO") end
local dir = reaper.GetResourcePath() .. "/ruach_send"
reaper.RecursiveCreateDirectory(dir, 0)
local stem = "stem_" .. tostring(math.random(1, 1e9))
local file = dir .. "/" .. stem .. ".wav"
reaper.PreventUIRefresh(1)
for _, e in ipairs(envs) do reaper.SetEnvelopeStateChunk(e[1], (e[2]:gsub("\nACT 1", "\nACT 0", 1)), false) end
for k, v in pairs({ D_VOL = 1, I_PANMODE = 6, D_DUALPANL = -1, D_DUALPANR = 1, B_MUTE = 0 }) do reaper.SetMediaTrackInfo_Value(track, k, v) end
for t in pairs(kept.solo) do reaper.SetMediaTrackInfo_Value(t, "I_SOLO", t == track and 2 or 0) end
reaper.SetMediaTrackInfo_Value(master, "D_VOL", 1); reaper.SetMediaTrackInfo_Value(master, "D_PAN", 0)
reaper.SetMediaTrackInfo_Value(master, "I_FXEN", 0); reaper.SetMediaTrackInfo_Value(master, "B_MUTE", 0)
for k, v in pairs({ RENDER_SETTINGS = 0, RENDER_BOUNDSFLAG = 0, RENDER_STARTPOS = 0, RENDER_ENDPOS = set.seconds, RENDER_SRATE = set.rate, RENDER_CHANNELS = 2,
                    RENDER_TAILFLAG = 0, RENDER_ADDTOPROJ = 0, RENDER_DITHER = 0, RENDER_NORMALIZE = 0 }) do reaper.GetSetProjectInfo(0, k, v, true) end
reaper.GetSetProjectInfo_String(0, "RENDER_FILE", dir, true)
reaper.GetSetProjectInfo_String(0, "RENDER_PATTERN", stem, true)
reaper.GetSetProjectInfo_String(0, "RENDER_FORMAT", "ZXZhdyAAAQ==", true)   -- WAV, 32-bit float: a track over full scale comes back as it is
reaper.Main_OnCommand(42230, 0)                  -- File: Render project, using the most recent render settings, auto-close render dialog
for t, v in pairs(kept.solo) do reaper.SetMediaTrackInfo_Value(t, "I_SOLO", v) end
for _, k in ipairs({ "I_PANMODE", "D_VOL", "D_PAN", "D_WIDTH", "D_DUALPANL", "D_DUALPANR", "B_MUTE" }) do reaper.SetMediaTrackInfo_Value(track, k, own[k]) end
for _, e in ipairs(envs) do reaper.SetEnvelopeStateChunk(e[1], e[2], false) end
reaper.SetMediaTrackInfo_Value(master, "D_VOL", kept.master.vol); reaper.SetMediaTrackInfo_Value(master, "D_PAN", kept.master.pan)
reaper.SetMediaTrackInfo_Value(master, "I_FXEN", kept.master.fx); reaper.SetMediaTrackInfo_Value(master, "B_MUTE", kept.master.mute)
for k, v in pairs(kept.num) do reaper.GetSetProjectInfo(0, k, v, true) end
for k, v in pairs(kept.str) do reaper.GetSetProjectInfo_String(0, k, v, true) end
reaper.PreventUIRefresh(-1)
local f = io.open(file, "rb")
if not f then return R.say("REAPER rendered nothing to " .. file) end
f:close()

-- the lane's line rides at the body's start (printed_bytes=N, the stem after it), never in the address: the Studio's server takes an address of 8 KB
-- at most and a lane with many silences prints more (the skeptic, 03.12.2026)
local body, extra = file, ""
if printed and printed ~= "" then
  body = file .. ".ruach"
  local src, dst = io.open(file, "rb"), io.open(body, "wb")
  if not (src and dst) then
    if src then src:close() end
    if dst then dst:close() end
    os.remove(file)
    return R.say("The stem and its line could not be put together beside " .. file)
  end
  dst:write(printed)
  while true do
    local chunk = src:read(1048576)
    if not chunk then break end
    dst:write(chunk)
  end
  src:close(); dst:close()
  extra = "&printed_bytes=" .. #printed
end
local code2, answer = R.upload("/takes/" .. R.escape(take) .. "/version?set=" .. R.escape(set.set) .. "&lane=" .. R.escape(lane) .. "&file=" ..
                               R.escape((track_name ~= "" and track_name or lane) .. ".wav") .. "&from=reaper" .. extra, body, "audio/wav")
os.remove(file)
if body ~= file then os.remove(body) end
os.remove(file .. ".RPP")                          -- the project's copy REAPER writes beside a render when its preferences ask it
local said
if code2 == 200 and type(answer) == "table" then
  said = "«" .. (answer.label or lane) .. "» is a version of the lane «" .. lane .. "» of the take in the Studio now: open the take's DAW to hear it."
  for _, w in ipairs(type(answer.said) == "table" and answer.said or {}) do said = said .. " " .. w:sub(1, 1):upper() .. w:sub(2) .. "." end
else
  said = "The Studio did not take it (" .. code2 .. "): " .. why(code2, answer)
end
if test ~= "" then reaper.SetExtState(R.EXT, "test_result", (code2 == 200 and "ok " or "refused ") .. said, false) else R.say(said) end

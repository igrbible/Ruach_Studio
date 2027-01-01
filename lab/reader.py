"""HERESY 2241 (Viktor 07.11.2026: «До ума доводи нашу TTS комнату. Дизайн в соответствие с идеологией всей Студии»): the Reader, the room of the
spoken word. A long text read in one voice (narration: cut by sentence or by verse, the voice held steady by the first piece's own sound as the
reference of every piece after it), or a dialog written «Name: line», a voice for each speaker; inline tags read by default in a dialog and taken
out of a narration (his word on the ten-voice probe: plain is a clean book reading, tags make a dialog live). The take lands in the Library with its
text and settings in its note, marked never for training (no_train.py): its meta, its request and its WAV's own comment tag.

Engines come from a registry, each a folder with an engine.json and a module (reader_worker.py says what the module gives):
    lab/reader_engines/ID/        the Studio's own (none yet: an open engine plugs in here)
    user/reader/engines/ID/       one's own, linked there; a private engine lives outside every release and is linked in on its machine
Each reads in its own Python (the manifest names one a device: cuda, xpu, cpu), kept alive between runs on a CUDA card, let go at once on an Intel
Arc (the Studio's engine needs it back) or the processor. The card: Auto (the cards Engine → GPUs gives the lab's jobs, the guard's choice), one of
them, an Intel Arc, or the processor. Voices: made-up ones (an engine's own take with no reference, never a person) and one's own, uploaded on the
user's word that its owner consented; gender and pitch by pYIN (never a bare autocorrelation: it heard a 202 Hz voice at 101 Hz); where made-up
voices are here, the page groups them by timbre, each group read by its centre voice, not persons (none come with the Studio: a fresh install
reads in the engine's own voice or one's own). Public with the room since 2.0.7 (HERESY 2374): make-release carries lab/reader*.py.

    GET  /reader/engines · /reader/voices · /reader/cards · /reader/runs · /reader/file?id=RUN&f=FILE · /reader/voice-file?id=VOICE
    POST /reader/say {mode, text, engine, voice, voices, tags, temperature, top_k, seed, card, split, gap, turn_gap, title, workspace}
    POST /reader/stop {id} · /reader/voice {name, lang, text, consent, audio_b64, ext} · /reader/voice-remove {id}
    POST /reader/voice-edit {id, name?, lang?, text?, consent?, audio_b64?, ext?}   HERESY 2885: one's own voice renamed, its words, its clip
    POST /reader/voice-mood {id, mood, text, consent, audio_b64, ext, clean?} | {id, mood, remove: true}   HERESY 3253: a mood's sample of a voice
    GET  /reader/voice-file?id=VOICE&mood=moved|firm   HERESY 3253: that sample's clip

HERESY 2255–2257 (Viktor 08.11.2026: «гони Драму в комнату»; «правка ударения прямо из дубля, чтобы не регенерить снова полный»): the open engine in
lab/reader_engines/drama3; the stresses put in before an engine reads (reader_stress.py: his own marks first, then the user's dictionary, then
the language's big dictionary: Ukrainian's comes with the Studio, Zaliznyak's StarDict or an index of one's own where the user puts it); an engine's style (what it has: a free-form bracket, its own tags; neither engine has a system prompt) before each piece;
a finished take fixed piece by piece: a piece read again with its words or stresses corrected, its versions kept, the take joined anew from the
versions chosen (each piece's edges faded 12 ms into its silence, the take's own gain kept, the new version brought to the old one's level), undo
by the history, the Library's take rewritten in place.

    GET  /reader/run?id= · /reader/dict?lang=
    POST /reader/stress {text, lang, engine} · /reader/dict {lang, word, form} · /reader/fix {id, piece, text, seed} · /reader/fix-pick {id, piece, v}
         · /reader/fix-undo {id}

HERESY 2263 (Viktor 09.11.2026: «переводи Драму Чтеца на audio.cpp»): an engine's manifest may give tiers, each a quant and where it reads
(Drama 3 through audio.cpp: Q4_K or Q6_K on a card with 22 GB free, Q8_0 with its 40 expert banks in RAM on a card with 7 GB free and 40 GB of
the machine's memory, else the processor in the largest quant its memory holds). Auto picks by the room free now (speed first or quality
first, the room's choice); a named tier waits for its card. The worker gets its tier in READER_TIER and is kept per tier; the take and its
card say which tier read it and how fast.

    GET  /reader/tier?engine=&ask=&card=&chars=   the tier a run would take now, its expected speed and time
    POST /reader/place {key, way: cpu|arc}        HERESY 3073: a run waiting for a card moved where the busy dialog offered it

HERESY 2287 (Viktor 09.11.2026: «Среднюю ступень с Q4/Q6 замеришь, конечно, и выставишь как положено по просчётам»): the manifest's "auto"
gives the order Auto tries the card tiers in, speed first and quality first (Drama 3: Q4_K or Q6_K with all 40 expert banks in RAM and
cuda_perf on a card with 8 GB free, between the 22 GB tiers and Q8_0); a tier's "opts" go to its engine as session options; a tier with
"named": false is Auto's only, left out of the room's select.

HERESY 2266 (Viktor 08.11.2026, the room's vision: «Whisper сверяет прочитанное с текстом и перечитывает кусок при высоком CER: повторы,
пропуски, каша»; «громкость для начитки −16 LUFS, как в подкастах»): each piece heard by Whisper on the processor (reader_hear.py, kept for the
run) while the engine reads the next one; a piece whose letters came out 12 % or more off what it was asked to read (four edits at least) is
read once more with another seed and the closer of the two kept; the take joined to −16 LUFS (ffmpeg's EBU R128 measure, one gain, a soft knee
above −3 dBFS so no peak passes −1 dBFS). An ear that failed is said in the run and the take's note, never taken for a clean reading.

HERESY 2295 (Viktor 09.11.2026, the blind test of Drama 3's quants: the three takes he marked down for a word that is not in the text, «прОбыв»,
«пувО», «пашидИм» after «глубоко» at 0:11, were heard by Whisper at 1.5–2.6 % of letters off and let through by the 12 % line): the ear aligns
Whisper's words, each with its time, to the text's words (the score's own folding) and a piece with a word inserted, dropped or a content word
heard as another is read again too, up to three readings, the fewest word errors kept, then the fewest letters off; the run card and the take's
note say which pieces and why («inserted: “пуво” at 0:11.2», the time in the take).

HERESY 2269 (Viktor 09.11.2026: «гони сегодня Чтеца с Видеографом по максимуму»; the room's vision of 08.11: «Писатель: сценарии с репликами и
тегами эмоций»): a recording into a script. A lecture or a stream uploaded as it is (any audio, a video's sound), read to 16 kHz by ffmpeg, heard
by Whisper large-v3 in the lab's own Whisper turn (a card when one has room, else the processor), its words kept with their times and a text
in paragraphs at its pauses; the page cleans it up with the Writer's model (the hosts of Engine → Writer, 2097) into lines the Reader reads,
its speakers and its tags, and keeps that script beside the transcript.

    POST /reader/transcribe?file=NAME&lang=LANG   the recording as the body · GET /reader/transcripts · /reader/transcript?id=
    POST /reader/transcript-script {id, script} · /reader/transcript-remove {id}

HERESY 2270: the glyph map (reader_glyphs.py): LCV's own letters and marks read by Viktor's table (lcvr2tts.map.tsv, read only) or the user's
copy the room keeps in user/reader/glyphs.map.tsv, applied before the stresses when the run asks it; the take's note says which table and how
many changes.

    GET  /reader/glyphs · POST /reader/glyphs {text} (the user's copy) · /reader/glyphs-reset"""
import base64
import collections
import functools
import json
import os
import queue
import random
import re
import shutil
import subprocess
import threading

import failwords
import jobtable                                     # HERESY 3573: a Stop reaches the work done in a thread of the lab's own
import name_rule                                    # HERESY 2462: one rule for every name
import upload_guard                                 # HERESY 2659: the gate every sound brought in passes
import time
from pathlib import Path
NT = os.name == "nt"                                 # HERESY 2992: an engine's words for Windows (say_nt, command_nt) there

import sys

import no_train
import winx                        # HERESY 2934: the workers' groups, their Python, on Windows too
import paths                       # HERESY 2330: where the weights live
import reader_glyphs as rg
import reader_stress as rs
import reader_design as rdz       # HERESY 2455: the voice builder
import reader_seam as seam        # HERESY 2420: the codec's end-of-sound knock, found and mended
import reader_numbers as rn       # HERESY 2397: numbers said in words, in their case
import note_words as NW           # HERESY 2860: the take's note in the page's language

H = {}
HERE = Path(__file__).resolve().parent
ARC_BASE = 100                      # gpu_roles.ARC_BASE: an Intel card's index
IDLE_S = 150                        # a worker kept on a CUDA card this long after its last piece
LOAD_S = 900                        # an engine's load, at most
PIECE_S = 600                       # one piece, at most
WAIT_S = 3 * 3600                   # a card waited for, at most (as the Artist)
TEXT_MAX = 100_000
PIECES_MAX = 2000
SPEAKERS_MAX = 16
ANCHOR_MIN_S = 2.5                  # the first piece that long holds the voice for the rest
RETRIES = 2                         # a piece whose voice drifted across the line of gender is read again, with another seed, this many times
TARGET = 240                        # a narration's piece gathers sentences up to this many characters
STOPPED = "the lab restarted while it was reading"
# HERESY 2446 (12.11.2026, the narrator lane's Arc session: a reading done at 14:19:28, its take in the Library, reported «failed: the lab restarted
# while it was reading» at 14:19:31 and written so into its run.json): the room's list (polled every 3 s by an open page) read run.json as
# «running», found the job just gone from the lab's table, and wrote STOPPED over the run before its own end wrote «done». Only a run made before
# this lab started can have been stopped by a restart; a run of this lab ends in its own words.
LAB_START = time.time()
ACT_SAY = {"reader": "the Narrator"}
RUN_RE = re.compile(r"^\d{8}-\d{6}-[0-9a-f]{4}$")
VOICE_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,31}$")
MODES = ("narration", "dialog")
STRESS_HOW = ("acute", "plus", "none", "caps", "caps+acute")   # HERESY 2398: the stressed vowel a capital, with or without the acute
STYLE_KINDS = ("bracket", "tags")
FADE_S = 0.012                      # a piece's edges faded this long into its silence, so a piece read again joins without a click
SEAM_FADE_S = 0.03                  # HERESY 2420: since 2420 this long: 12 ms cut a cycle of 40 to 60 Hz in half (Viktor 11.11: «тук»)
ENGINE_TRIES = 3                    # HERESY 2422: a piece the engine failed on, asked this many times in all, each with another seed
SPLITS = ("sentence", "verse")
PAR_VOICE = re.compile(r"(\*|[gv]:[A-Za-z0-9._:-]{1,120})?")   # HERESY 2947: a paragraph's voice: «» as above, «*» the run's own, a group or a voice
# HERESY 3253 (the PLAN's Narrator item «Живость: 2–3 образца разного настроения на голос», the mockup of 18.11.2026 Viktor approved on 20.11: «строим как
# нарисовано»): a voice's moods. Calm is its own clip; moved and firm are a sample each beside it (<voice>.mood-moved.wav, its words in the
# voice's JSON under "moods"). A paragraph's tag [mood:moved] picks that sample as the reference of its pieces and of the paragraphs after it,
# until another mood tag; [mood:calm] goes back to the voice's own clip. The tag is the Studio's direction, never the engine's words: taken out
# of the text always, heeded unless the run says moods: false. A voice with no sample of the mood asked reads in its own clip, and the run says so
MOODS = ("calm", "moved", "firm")
MOOD_SAMPLES = ("moved", "firm")
MOOD_TAG = re.compile(r"\[\s*mood\s*:\s*([^\[\]\n]{0,160}?)\s*\]", re.I)   # 3253b: any length an engine's tag may be, so none reaches the engine
TIER_AUTO = ("auto-speed", "auto-quality")      # HERESY 2263: an engine with tiers picks by the room free now, speed or quality first
GRADES = ("green", "yellow", "red")          # HERESY 2300: a tier's grade from the raw test of its quant (no re-read): stable, medium, undesirable
TIER_DEV = ("cuda", "xpu", "cpu")              # HERESY 2426: xpu, an Intel card's tier (Drama 3 through Vulkan on the Arc)
QUANT_RANK = {"Q4_K": 4, "Q6_K": 6, "Q8_0": 8, "F16": 16}   # HERESY 2426: quality first on the Intel card takes the larger quant
SPEECH_CPS = 14.0                   # characters of plain text a second of speech (Drama 3's Russian piece: 397 characters, 26.8 s)
HEAR_THREADS = 8                    # HERESY 2266: Whisper's threads on the processor, beside an engine's own
HEAR_BEAM = 5                       # HERESY 2375: the ear's beam (it was greedy, 1): more exact, slower on the processor only
HEAR_S = 900                        # the ear's load or one piece, at most
CER_REREAD = 0.12                   # a piece heard this far off its words is read once more with another seed...
CER_EDITS = 4                       # ...when that many letters at least are off (a short piece's one slip is no reason)
CER_MIN_CHARS = 8                   # fewer letters than this: not scored
READS_MAX = 3                       # HERESY 2295: a piece with a word inserted, dropped or swapped is read up to this many times, the best kept
SWAP_FAR = 0.5                      # a word heard as another one: this share of its letters off at least (a slip of a letter is the CER's)
SWAP_MIN = 4                        # ...and a content word: this many letters at least (a short word misheard is no reason)
LUFS = -16.0                        # the joined reading's loudness, as podcasts
LIM_KNEE, LIM_CEIL = 10 ** (-3 / 20), 10 ** (-1 / 20)    # the soft knee above -3 dBFS, never a peak past -1 dBFS
HEAR_MAP = str.maketrans({"ё": "е", "э": "е", "ы": "и", "ʼ": "", "'": "", "’": "", "·": "", "ς": "σ"})
# a Latin word inside a Cyrillic text (audio.cpp, a name) heard back in Cyrillic: both sides in one script, so no false alarm (09.11: «аудио ТПП»)
LAT2CYR = str.maketrans({"a": "а", "b": "б", "c": "ц", "d": "д", "e": "е", "f": "ф", "g": "г", "h": "х", "i": "и", "j": "й", "k": "к", "l": "л",
                         "m": "м", "n": "н", "o": "о", "p": "п", "q": "к", "r": "р", "s": "с", "t": "т", "u": "у", "v": "в", "w": "в", "x": "кс",
                         "y": "и", "z": "з",
                         # HERESY 2270: the letters the glyph map puts into a Russian word (Авраהа́ма, θама́ры), folded as the probes' scorer does
                         "ה": "х", "ת": "т", "ו": "в", "ג": "г", "ש": "ш", "θ": "т", "ι": "и", "ο": "о", "α": "а", "ε": "е"})


# HERESY 2311: Greek letters by their sound, for the ear's score only (digraphs first, in _el_sound)
EL2LAT = str.maketrans({"α": "a", "β": "v", "γ": "g", "δ": "d", "ε": "e", "ζ": "z", "η": "i", "θ": "th", "ι": "i", "κ": "k", "λ": "l", "μ": "m",
                        "ν": "n", "ξ": "ks", "ο": "o", "π": "p", "ρ": "r", "σ": "s", "ς": "s", "τ": "t", "υ": "i", "φ": "f", "χ": "h", "ψ": "ps",
                        "ω": "o"})
LAT2HEB = str.maketrans({"a": "", "e": "", "i": "י", "y": "י", "o": "ו", "u": "ו", "b": "ב", "c": "ק", "d": "ד", "f": "פ", "g": "ג", "h": "ה",
                         "j": "ג", "k": "ק", "l": "ל", "m": "מ", "n": "נ", "p": "פ", "q": "ק", "r": "ר", "s": "ס", "t": "ט", "v": "ו", "w": "ו",
                         "x": "קס", "z": "ז"})
HE_FOLD = str.maketrans({"ך": "כ", "ם": "מ", "ן": "נ", "ף": "פ", "ץ": "צ", "ט": "ת", "כ": "ק"})


HOME_WORD = {"ru": "слово", "uk": "слово", "be": "слова", "el": "λόγος", "he": "מילה"}     # HERESY 2311: a word in the language's own letters
# HERESY 2311: what Whisper writes on a piece's trailing quiet from its subtitle years (10.11: «Продолжение следует» after «а не брать в аренду»,
# the piece read twice more for it); only a run of words put in after the piece's last word and only these, so a text that says them is read
SIGN_OFF = ("Продолжение следует", "Спасибо за просмотр", "Спасибо за внимание", "Субтитры сделал DimaTorzok", "Субтитры создавал DimaTorzok", "Дякую за перегляд", "Дякую за увагу",
            "Продовження буде", "Далі буде", "Дзякуй за прагляд", "Дзякуй за ўвагу", "Працяг будзе", "Thanks for watching", "Thank you for watching", "Thank you", "Thank you very much",
            "Please subscribe", "To be continued", "Ευχαριστώ για την παρακολούθηση", "Ευχαριστώ που παρακολουθήσατε", "Συνεχίζεται", "תודה שצפיתם", "תודה על הצפייה", "תודה רבה", "המשך יבוא",
            "Vielen Dank fürs Zuschauen", "Vielen Dank für die Aufmerksamkeit", "Fortsetzung folgt", "Gracias por ver el video", "Suscríbete al canal", "Continuará", "Merci d'avoir regardé cette vidéo",
            "Merci d'avoir regardé", "Abonnez-vous", "À suivre", "Grazie per la visione", "Grazie a tutti", "Continua", "Obrigado por assistir", "Obrigada por assistir", "Inscreva-se no canal",
            "ご視聴ありがとうございました", "ご視聴ありがとうございます", "ありがとうございました", "チャンネル登録お願いします", "つづく", "谢谢观看", "謝謝觀看", "谢谢大家", "感谢观看", "未完待续")
# ...and its subtitle credits, whoever they name (10.11, the Greek card: «Υπότιτλοι AUTHORWAVE» after «Μας φτάνει»; 28.12, the radio's host: «Субтитры создавал …»)
SIGN_CREDIT = ("Субтитры", "Субтитров", "Редактор субтитров", "Титры", "Субтитри", "Субтитрувальни", "Редактор субтитрів", "Субцітры", "Субтытры", "Υπότιτλοι", "Απόδοση διαλόγων", "Subtitles", "Subtitled by",
               "Captions by", "Captioning by", "Transcribed by", "Transcription by", "Translated by", "Untertitel", "Copyright", "Sous-titr", "Subtítulos", "Subtitulado", "Sottotitoli", "Legenda", "כתוביות",
               "תורגם", "字幕", "请不吝点赞", "請不吝點贊", "中文字幕", "Amara.org")
OWN_LETTERS = 80                    # HERESY 3575: longer than this it is no credit of Whisper's
OWN_VOICE_S = 0.6                   # ...and a voice that goes on this long after the text's last word (and half as long as those words take) read them itself
SKEL = {"б": "b", "в": "v", "г": "g", "ґ": "g", "д": "d", "ж": "z", "з": "z", "к": "k", "л": "l", "м": "m", "н": "n", "п": "p", "р": "r", "с": "s",
        "т": "t", "ф": "f", "х": "h", "ц": "c", "ч": "c", "ш": "s", "щ": "s", "β": "v", "γ": "g", "δ": "d", "ζ": "z", "θ": "t", "κ": "k", "λ": "l",
        "μ": "m", "ν": "n", "ξ": "x", "π": "p", "ρ": "r", "σ": "s", "ς": "s", "τ": "t", "φ": "f", "χ": "h", "ψ": "ps", "ב": "v", "ג": "g", "ד": "d",
        "ז": "z", "ח": "h", "ט": "t", "כ": "k", "ך": "k", "ל": "l", "מ": "m", "ם": "m", "נ": "n", "ן": "n", "ס": "s", "פ": "f", "ף": "f", "צ": "c",
        "ץ": "c", "ק": "k", "ר": "r", "ש": "s", "ת": "t", "w": "v", "q": "k", "j": "", "x": "x"}


def setup(**parts):
    """kit, jobs, lock, wait_card, turn, free_gpu, say, outputs, config_dir, collection, slug, gpus_state, studio_now, engine_url, cancelled;
    HERESY 3073 (the review): arc_lock (the Arc's one door), yield_writer (the Studio's writer off the Intel card), arc_resetting (the watchdog)"""
    H.update(parts)
    for d in (runs_home(), voices_home()):
        d.mkdir(parents=True, exist_ok=True)
    threading.Thread(target=_reaper, daemon=True, name="reader-reaper").start()
    threading.Thread(target=_measure_all, daemon=True, name="reader-pyin").start()
    threading.Thread(target=air_sweep, daemon=True, name="reader-air").start()
    rs.setup(kit())


def _go(job, fn, args, name):
    """HERESY 3573 (its reader's review: a recording stopped was heard to its end and its transcript kept): the job's thread, known to the lab as every other
    job's (lab._spawn), so what it starts ends with its Stop. A Narrator with no lab around it (its tests): a thread of its own."""
    if H.get("spawn"):
        H["spawn"](lambda: fn(*args), job)
    else:
        threading.Thread(target=fn, args=args, daemon=True, name=name).start()


def _off_table(key, job, failed=False):
    """The job over: out of the lab's table, which remembers how. HERESY 3573: a stopped one left it as «running», and the activity said «done»."""
    with H["lock"]:
        if H["jobs"].get(key) is job:
            if jobtable.gone(job):
                job.update(status="failed", error=job.get("error") or jobtable.STOPPED)
            elif failed:
                job["status"] = "failed"
            H["jobs"].pop(key, None)


def _gone():
    return any(jobtable.gone(j) for j in getattr(jobtable.MINE, "jobs", ()))


def kit():
    return Path(H["kit"])


def runs_home():
    return kit() / "reader" / "runs"


def voices_home():
    return kit() / "reader" / "voices"


# HERESY 2403 (Viktor 11.11.2026, A11: «Да, собирай стоковый набор»): the Studio's stock voices, made by Drama 3 itself with no voice given (one for
# each of the Narrator's twelve languages, six men and six women over the six timbre groups), shipped as clips with their words in
# lab/reader_voices (voices.json, NOTICE: Fish Audio Community License, «Built with Fish Audio», never for training). Each is put among the user's
# voices once, as a WAV the engines read as any voice's, kind «stock»; one put aside (voice-remove) stays aside. HERESY 3600: thirteen men more, chosen
# by ear for their pronunciation (five Ukrainian, three Belarusian, one each Spanish, German, French, Italian, Portuguese); «solo»: chosen by name, in no timbre group.
STOCK = HERE / "reader_voices"


def _stock_sync():
    try:
        man = json.loads((STOCK / "voices.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return 0
    home, gone, n = voices_home(), voices_home().parent / "voices-removed", 0
    home.mkdir(parents=True, exist_ok=True)
    for v in man.get("voices") or []:
        vid = str(v.get("id") or "")
        src = STOCK / str(v.get("file") or "")
        if not VOICE_RE.match(vid) or not vid.startswith("stock-") or not src.is_file():
            continue
        if (home / (vid + ".json")).is_file() or (gone / (vid + ".json")).is_file():
            continue
        import soundfile as sf
        y, sr = sf.read(str(src), dtype="int16")
        sf.write(str(home / (vid + ".wav")), y, sr, subtype="PCM_16")
        _write(home / (vid + ".json"), {k: v.get(k) for k in ("name", "lang", "text", "gender", "f0", "bright", "seconds", "register")} | ({"solo": True} if v.get("solo") else {}) |
               {"kind": "stock", "made_by": "drama3", "f0_by": "pyin", "stock": man.get("version"), "no_train": True,
                "credit": "Built with Fish Audio"})
        n += 1
    if n:
        _say(f"{n} stock voices of the Studio put among the voices (lab/reader_voices)")
    return n


def _say(text):
    H["say"]("the Narrator · " + text)   # what a person reads in the strip above the player (the logs' own lines keep «the Reader»)


def _nw_say(text):
    try:
        _say(text)
    except (KeyError, TypeError):
        print("the Narrator · " + text, flush=True)


NW.say = _nw_say


def _json(p, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _write(p, obj, indent=1):
    part = Path(str(p) + f".{os.getpid()}-{threading.get_ident()}.part")   # HERESY 3456: a writer's own, fsynced, winx.replace (Windows)
    with open(part, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=indent)
        f.flush()
        os.fsync(f.fileno())
    winx.replace(part, p)


# ---------------------------------------------------------------- engines
def _python(spec, device):
    rel = spec.get(device) if isinstance(spec, dict) else spec
    if not rel:
        return None
    p = winx.native(Path(str(rel)))                  # HERESY 2934: .venv/bin/python of the manifests is .venv\Scripts\python.exe on Windows
    return p if p.is_absolute() else kit() / p


def _window_of(w):
    """HERESY 2698: an engine's window mode from its manifest ({context, frames, history_rows, piece_chars}, kept in bounds), or None."""
    if not isinstance(w, dict):
        return None
    try:
        return {"context": max(4096, min(int(w["context"]), 262144)), "frames": max(256, min(int(w["frames"]), 8192)),
                "history_rows": max(512, min(int(w["history_rows"]), 131072)), "piece_chars": max(80, min(int(w.get("piece_chars") or 1200), 2000))}
    except (KeyError, TypeError, ValueError):
        return None


# HERESY 3267 (the PLAN's Narrator item «CUDA: потоковая сессия, Q6_K и Q8_0 в окне, окно 32 768 для целых глав… ждёт окна на картах»): an engine's
# window on a whole CUDA card (its manifest's "window_cuda": the window's keys, «stream», the expert banks in RAM by quant, the card's room).
# A window run placed on a 3090 in a tier that takes the whole card reads in it: a whole chapter's history in its rows, the codec streamed,
# more of the experts in the machine's memory for the larger context (measured 03-04.12 on Luke 15, the kitchen day-2026-12-03/g6-narrator);
# a shared card's tier, the Intel card and the processor keep the window of 2698 as it was
WINDOW_CARD_MB = 20000


def _window_cuda_of(w):
    base = _window_of(w)
    if base is None:
        return None
    cel = w.get("cel") if isinstance(w.get("cel"), dict) else {}
    return dict(base, stream=w.get("stream") is not False, cel={str(k): max(0, min(int(v), 40)) for k, v in cel.items() if isinstance(v, int)},
                card_mb=max(8000, int(w.get("card_mb") or WINDOW_CARD_MB)))


def window_tier(eng, tier, dev):
    """HERESY 2698: a window run's tier, a worker of its own («+window»), and the window its history is counted by. HERESY 3267: on a CUDA card in a
    tier that takes the whole card (its need at least window_cuda's card_mb), the card's own window: its context and stream asked of the engine,
    at least the banks in RAM measured for its quant, the larger history rows; elsewhere (a shared card's tier, the Intel card, the processor,
    an engine without one) the manifest's window as before."""
    win, wc = eng.get("window"), eng.get("window_cuda")
    if not tier:
        return tier, win
    if not wc or dev != "cuda" or tier.get("device") != "cuda" or int(tier.get("need_mb") or 0) < wc["card_mb"]:
        return dict(tier, id=tier["id"] + "+window", window=True), win
    cel = max(int(tier.get("cel") or 0), int(wc["cel"].get(str(tier.get("quant")), 0)))
    t = dict(tier, id=f"{tier['id']}+window{wc['context']}", window=True, window_ctx=wc["context"], stream=wc["stream"], cel=cel)
    return t, {k: wc[k] for k in ("context", "frames", "history_rows", "piece_chars", "stream")}


def scenes_of(ps, most, chars, style=""):
    """HERESY 2699: a dialog's turns gathered into scenes, each read in one pass, as Drama 3 is built to read (Fish itself cuts a scene at
    three speakers): consecutive turns while the scene holds at most `most` voices and `chars` characters (a turn is never cut); a turn with
    a pause after it ends its scene (the pause follows the scene). Each turn's words follow its speaker's tag <|speaker:N|>, N the voice's
    place in the scene, the style once in front. A scene keeps its turns' speakers in order (speakers) and their indices (turns)."""
    out, cur, pre = [], None, (style + " ") if style else ""
    for p in ps:
        spk = p["speaker"]
        if cur is not None and (len(set(cur["speakers"]) | {spk}) > most or len(cur["plain"]) + len(p["plain"]) + 1 > chars):
            out.append(cur)
            cur = None
        if cur is None:
            cur = {"i": len(out), "speaker": spk, "speakers": [], "turns": [], "text": "", "said": "", "plain": "", "gap": p["gap"]}
        if spk not in cur["speakers"]:
            cur["speakers"].append(spk)
        tag = f"<|speaker:{cur['speakers'].index(spk)}|> "
        s = p.get("said") or p["text"]
        s = s[len(pre):] if pre and s.startswith(pre) else s
        cur["turns"].append(p["i"])
        cur["text"] = (cur["text"] + " " if cur["text"] else "") + tag + p["text"]
        cur["said"] = (cur["said"] + " " if cur["said"] else pre) + tag + s
        cur["plain"] = (cur["plain"] + " " if cur["plain"] else "") + p["plain"]
        cur["gap"] = p["gap"]
        if p.get("pause") is not None:
            cur["pause"] = p["pause"]
            out.append(cur)
            cur = None
    if cur is not None:
        out.append(cur)
    return out


def window_history(items, win, ref_rows, cur_chars):
    """HERESY 2698: the pieces before that go into the engine's window with the next one: the reading's first piece pinned, then as many of
    the latest as the prompt's budget holds (win["history_rows"] for the voice's sample, the history and the new piece's words; a piece
    costs its codec frames and its words, about two characters a row), in their order. items: [(index, words, codes file, frames)]."""
    budget = int(win["history_rows"]) - int(ref_rows) - (int(cur_chars) + 1) // 2
    cost = lambda it: int(it[3]) + (len(it[1]) + 1) // 2  # noqa: E731
    if not items or budget <= 0:
        return []
    out, tail = [], []
    if cost(items[0]) <= budget:
        out.append(items[0])
        budget -= cost(items[0])
    for it in reversed(items[1:]):
        if cost(it) > budget:
            break
        tail.append(it)
        budget -= cost(it)
    return out + tail[::-1]


def _engine_of(d, own):
    m = _json(d / "engine.json")
    if not isinstance(m, dict) or not ID_RE.match(str(m.get("id") or "")):
        raise ValueError("an engine.json with an id of a–z, 0–9 and -")
    base = d.resolve()
    mod = (base / str(m.get("module") or "engine.py")).resolve()
    if base not in mod.parents or not mod.is_file():
        raise ValueError("its module is not in its own folder")
    devs = [x for x in ("cuda", "xpu", "cpu") if _python(m.get("python"), x)]
    tags = m.get("tags") if isinstance(m.get("tags"), dict) else {}
    try:
        tag_re = re.compile(str(m.get("tag_re") or r"(?!x)x"))
    except re.error:
        tag_re = re.compile(r"(?!x)x")
    sty = m.get("style") if isinstance(m.get("style"), dict) and m["style"].get("kind") in STYLE_KINDS else None
    lic = m.get("license") if isinstance(m.get("license"), dict) else None
    tiers = _tiers_of(m.get("tiers"))
    return {"id": m["id"], "label": str(m.get("label") or m["id"])[:60], "own": own,
            "stress": m.get("stress") if m.get("stress") in STRESS_HOW else "acute", "seed": m.get("seed") is not False,
            "stress_lang": {k: v for k, v in (m.get("stress_lang") or {}).items() if v in STRESS_HOW} if isinstance(m.get("stress_lang"), dict) else {},
            "top_k": m.get("top_k") is not False,       # HERESY 2263: Drama 3 through audio.cpp keeps every candidate (a cap stalls it)
            "top_p": m.get("top_p") is True,            # HERESY 2912: an engine that takes a nucleus (Drama 3: audio.cpp's top_p, 0.9 its own)
            "voice_set": m.get("voice_set") if m.get("voice_set") in VOICE_SETS else "",   # HERESY 2456
            "style": {"kind": sty["kind"], "max": max(10, min(int(sty.get("max") or 160), 400)), "ph": str(sty.get("ph") or "")[:160]} if sty else None,
            "license": {k: str(lic.get(k) or "")[:300] for k in ("name", "url", "terms", "credit")} if lic else None,
            "first_run": str(m.get("first_run") or "")[:400], "dir": str(base), "module": str(mod),
            "python": {x: str(_python(m.get("python"), x)) for x in devs}, "devices": devs,
            "ready": {x: _dev_ready(m, x, tiers) for x in devs},
            "need_mb": int(m.get("need_mb") or 12000), "sample_rate": int(m.get("sample_rate") or 24000),
            "max_chars": max(80, min(int(m.get("max_chars") or 400), 2000)), "langs": [str(x) for x in m.get("langs") or []][:120],
            "tags": tags, "tag_re": tag_re, "note": str(m.get("note") or "")[:400], "tiers": tiers, "tier_auto": _auto_of(m.get("auto"), tiers),
            "missing": _missing(m.get("needs"), tiers), "setup": _setup_of(m.get("setup")),
            "bridge": "narration" if m.get("bridge") == "narration" else "",   # HERESY 2695/2698: the manifest's own, which never reached here
            "window": _window_of(m.get("window")),
            "window_cuda": _window_cuda_of(m.get("window_cuda")),   # HERESY 3267
            "scene": {"voices": max(2, min(int((m.get("scene") or {}).get("voices") or 3), 16))} if isinstance(m.get("scene"), dict) else None}   # HERESY 2699


def _dev_ready(m, x, tiers):
    """HERESY 2426: an engine reads on device x here: its Python for x is on this machine, a needs entry for that device alone ("device": x, as
    Drama 3's Vulkan server for the Intel card) is met, and an engine with tiers has a ready tier for an Intel card (none: the processor would
    read in the card's name)."""
    if not _python(m.get("python"), x).is_file():
        return False
    for n in m.get("needs") if isinstance(m.get("needs"), list) else []:
        if isinstance(n, dict) and n.get("device") == x:
            anyof, allof = [str(p) for p in n.get("any") or []][:8], [str(p) for p in n.get("all") or []][:8]
            if not ((not anyof or any((kit() / p).is_file() for p in anyof)) and all((kit() / p).is_file() for p in allof)):
                return False
    return x != "xpu" or not tiers or any(t["ready"] and t["device"] == "xpu" for t in tiers)


def _missing(needs, tiers):
    """HERESY 2374: what an engine still lacks on this machine, said in words (a model of no tier here, a part its manifest names: a built server,
    the licence files): [] when it is ready. A Studio fresh from a release shows the Narrator's setup instead of failing at the first reading.
    A need for one device alone (HERESY 2426) is that device's readiness, not the engine's."""
    out = []
    if tiers and not any(t["ready"] for t in tiers):
        out.append({"id": "model", "say": "no model of it is here"})
    for n in needs if isinstance(needs, list) else []:
        if not isinstance(n, dict) or not ID_RE.match(str(n.get("id") or "")) or n.get("device"):
            continue
        anyof, allof = [str(x) for x in n.get("any") or []][:8], [str(x) for x in n.get("all") or []][:8]
        # HERESY 3007: a manifest's ENV/bin/python is ENV\\Scripts\\python.exe on Windows (winx.native, 2934): an engine's own venv was «not set up» there
        ok = (not anyof or any((kit() / winx.native(x)).is_file() for x in anyof)) and all((kit() / winx.native(x)).is_file() for x in allof)
        if not ok:
            out.append({"id": n["id"], "say": str((NT and n.get("say_nt")) or n.get("say") or n["id"])[:160]})   # HERESY 2992
    return out


def _setup_of(raw):
    """HERESY 2374: how an engine is set up here: the Engine's tier that fetches its model (and builds what it needs), a command, its size."""
    if not isinstance(raw, dict):
        return None
    return {k: str((NT and raw.get(k + "_nt")) or raw.get(k) or "")[:120] for k in ("tier", "command", "size")}   # HERESY 2992


def _tiers_of(raw):
    """HERESY 2263: an engine's tiers (a quant and where it reads), each ready when its model file is on this machine."""
    out = []
    for t in raw if isinstance(raw, list) else []:
        if not isinstance(t, dict) or not ID_RE.match(str(t.get("id") or "")) or t.get("device") not in TIER_DEV:
            continue
        rel = str(t.get("model") or "")
        try:
            out.append({"id": t["id"], "quant": str(t.get("quant") or t["id"])[:16], "model": rel, "device": t["device"],
                        "need_mb": int(t.get("need_mb") or 0), "ram_gb": float(t.get("ram_gb") or 0), "cel": int(t.get("cel") or 0),
                        "threads": int(t.get("threads") or 0), "rtf": float(t.get("rtf") or 1.0), "load_s": float(t.get("load_s") or 60),
                        "opts": _tier_opts(t.get("opts")), "named": t.get("named") is not False,
                        "fallback": [str(i) for i in t.get("fallback") or [] if ID_RE.match(str(i))][:4],
                        "grade": t.get("grade") if t.get("grade") in GRADES else None,   # HERESY 2300
                        "ready": bool(rel) and paths.narrator_file(rel, kit()).is_file()})
        except (TypeError, ValueError):
            continue
    return out


def _tier_opts(raw):
    """HERESY 2287: a tier's own session options for its engine (cuda_perf, disk experts): short keys, plain values, eight at most."""
    o = raw if isinstance(raw, dict) else {}
    return {str(k)[:64]: v for k, v in list(o.items())[:8] if isinstance(v, (bool, int, float)) or isinstance(v, str) and len(v) <= 64}


def _auto_of(raw, tiers):
    """HERESY 2287: the order Auto tries an engine's card tiers in, speed first and quality first, from its manifest (the tier table); the tiers
    it names that are not CUDA ones are left out. None for an engine without that order (the order of HERESY 2263 then)."""
    cuda = {t["id"] for t in tiers if t["device"] == "cuda"}
    out = {}
    for ask in TIER_AUTO:
        ids = (raw or {}).get(ask) if isinstance(raw, dict) else None
        if isinstance(ids, list):
            out[ask] = [str(i) for i in ids if str(i) in cuda]
    return out or None


def engines():
    out, seen = [], set()
    for base, own in ((HERE / "reader_engines", False), (kit() / "user" / "reader" / "engines", True)):
        if not base.is_dir():
            continue
        for d in sorted(base.iterdir()):
            if not (d / "engine.json").is_file():
                continue
            try:
                e = _engine_of(d, own)
            except (OSError, ValueError, TypeError) as x:
                _say(f"the engine in {d.name} is left out: {x}")
                continue
            if e["id"] not in seen:
                seen.add(e["id"])
                out.append(e)
    return out


def engines_public():
    return {"engines": [dict({k: e[k] for k in ("id", "label", "own", "devices", "ready", "need_mb", "langs", "tags", "note", "max_chars", "stress", "seed",
                                                "top_k", "top_p", "style", "license", "first_run", "missing", "setup", "voice_set", "window", "scene")},   # HERESY 2374: missing, setup; 2456
                             ready={x: ok and not e["missing"] for x, ok in e["ready"].items()},   # HERESY 2986: «ready» said only when nothing is missing
                             tiers=[{k: t[k] for k in ("id", "quant", "device", "need_mb", "ram_gb", "rtf", "load_s", "ready", "grade")} for t in e["tiers"]
                                    if t["named"]])
                        for e in engines()]}


# HERESY 3094 (Viktor 28.11.2026: «Higgs снимай из Студии полностью, и с дисков на Големе. Украинский и русский отстойные там, и это многократно
# было услышано»): an engine the Studio took out, named by a form kept in a browser, a run read again, a script or a chain, is read by Drama 3 and
# said so in plain words, never refused, never a quiet change; its own tags (<|emotion:…|>, <|pause|>) are taken out of the text and the style first
RETIRED = {"higgs": "Higgs TTS 3"}
RETIRED_TO = "drama3"
RETIRED_TAG = re.compile(r"<\|[a-z_]+(?::[a-z_]+)?\|>")


def retired_say(eid):
    return f"{RETIRED.get(eid, eid)} was taken out of the Studio on 28.11.2026: Drama 3 reads it instead"


def _engine(eid):
    es = engines()
    if not es:
        raise ValueError("no engine for the Narrator on this machine: an engine's folder goes into lab/reader_engines/ or user/reader/engines/")
    for e in es:
        if e["id"] == eid:
            return e
    if eid in RETIRED:                                   # HERESY 3094: read by Drama 3, said
        for e in es:
            if e["id"] == RETIRED_TO:
                return e
    if eid:
        raise ValueError(f"no engine {eid} here")
    return es[0]


# ---------------------------------------------------------------- voices
# HERESY 2891 (Viktor 15.11.2026: a high man's voice was taken for a woman's; «граница по высоте; дать ручной выбор профиля для своих голосов»): one's
# own voice may have its profile set by hand (gender_set: male or female), over the one its pitch gave (under 160 Hz a man's); its row says both,
# and the TTS Voice Upscaler's Auto takes it for a reading in it (builtin_steps/ruach/tts_upscale.py)
SEXES = ("male", "female")


def _sex(body):
    g = str(body.get("gender") or "auto")
    if g not in SEXES + ("auto",):
        raise ValueError("the voice's profile: auto, male or female")
    return g


# HERESY 2894 (Viktor 15.11.2026, the donors' probe: «Шумодав и апскейлер для донорских семплов в блоке своих голосов (опция)»): one's own voice's
# clip may be cleaned before it is kept, by the TTS Voice Upscaler step (2312) as the Refiner runs it (.venv-read's python, the card when one is free
# enough, else the processor): «clean» takes the noise and the music under the voice out (its denoiser alone, no generation, the timbre as it is),
# «restore» also polishes the voice (the enhancer with the denoiser in, for a noisy recording), by the voice's profile (2891) or by its pitch. The
# clip stays at 24 kHz as every voice's does (a top drawn above 12 kHz would not survive it, so no «upscale» here); the clip as recorded is put aside
# (reader/voices-removed/<id>.as-recorded.<time>.wav, never deleted), and the voice says how its clip was cleaned (clip_cleaned). On an edit with no
# new clip, the clip it has is cleaned (one's own voice: no new word of consent)
CLEANS = ("clean", "restore")
CLEAN_PY = None                                          # the checks' stand-in for .venv-read's python


def _clean_mode(body):
    m = str(body.get("clean") or "off")
    if m not in CLEANS + ("off",):
        raise ValueError("the clip's cleaning: off, clean or restore")
    return m


def _clean_clip(src, mode, profile, out24):
    """src (any sound ffmpeg reads) → 44.1 kHz mono → the step (mode, the voice's profile or auto) → out24, 24 kHz mono 16-bit; the step's summary"""
    import tempfile
    step = Path(__file__).resolve().parent / "builtin_steps" / "ruach" / "tts_upscale.py"
    py = Path(CLEAN_PY) if CLEAN_PY else winx.venv_python(kit(), ".venv-read")   # HERESY 2934
    if not py.is_file():
        raise ValueError("cleaning a clip needs the Narrator's own environment (.venv-read): install the Narrator's engines first")
    tmp = Path(tempfile.mkdtemp(prefix=".clean-", dir=str(voices_home())))
    try:
        wav, outd, pf = tmp / "in.wav", tmp / "out", tmp / "p.json"
        p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-t", "30", "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", str(wav)],
                           capture_output=True, text=True, timeout=300, encoding="utf-8", errors="replace")
        if p.returncode != 0 or not wav.is_file():
            raise ValueError("ffmpeg could not read it: " + failwords.cause(p.stderr, "?", code=p.returncode))
        outd.mkdir()
        pf.write_text(json.dumps({"mode": mode, "voice": profile if profile in SEXES else "auto"}), encoding="utf-8")
        p = subprocess.run([str(py), str(step), str(wav), str(outd), str(pf)], capture_output=True, text=True, timeout=1800, cwd=str(step.parent), encoding="utf-8", errors="replace")
        res = outd / "tts-upscaled.flac"
        if p.returncode != 0 or not res.is_file():
            raise ValueError("the clip could not be cleaned: " + failwords.cause(p.stderr or p.stdout, "no word from the step", code=p.returncode))
        try:
            said = json.loads((p.stdout.strip().splitlines() or ["{}"])[-1]).get("summary") or ""
        except ValueError:
            said = ""
        p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(res), "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", str(out24)],
                           capture_output=True, text=True, timeout=300, encoding="utf-8", errors="replace")
        if p.returncode != 0 or not Path(out24).is_file():
            raise ValueError("ffmpeg could not write the cleaned clip: " + failwords.cause(p.stderr, "?", code=p.returncode))
        return str(said)[:300]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _clean_into(vid, v, mode, src):
    """the voice's clip cleaned from src; the clip it had put aside as recorded; v says it"""
    wav = voices_home() / (vid + ".wav")
    tmp = voices_home() / (vid + ".clean.wav")
    try:
        said = _clean_clip(src, mode, v.get("gender_set") or "auto", tmp)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise
    gone = voices_home().parent / "voices-removed"
    gone.mkdir(exist_ok=True)
    shutil.copy2(str(wav), str(_aside(gone, vid + ".as-recorded")))   # HERESY 2925: never over another of the same second
    os.replace(str(tmp), str(wav))
    v["clip_cleaned"] = {"mode": mode, "profile": v.get("gender_set") or "auto", "at": time.strftime("%Y-%m-%d %H:%M"), "said": said}
    for k in ("f0", "gender", "bright", "f0_by", "seconds"):
        v.pop(k, None)


def _voice_rows():
    rows = []
    for j in sorted(voices_home().glob("*.json")):
        v = _json(j, {})
        if not isinstance(v, dict) or not VOICE_RE.match(j.stem) or not j.with_suffix(".wav").is_file():
            continue
        rows.append({"id": j.stem, "name": str(v.get("name") or j.stem)[:60], "lang": str(v.get("lang") or "")[:8],
                     "kind": v.get("kind") if v.get("kind") in ("own", "stock") else "made", "made_by": str(v.get("made_by") or ""),   # HERESY 2403
                     "gender": v.get("gender_set") if v.get("gender_set") in SEXES else v.get("gender") if v.get("f0_by") == "pyin" else "",   # HERESY 2891
                     "gender_set": v.get("gender_set") if v.get("gender_set") in SEXES else "", "gender_heard": v.get("gender") if v.get("f0_by") == "pyin" else "",
                     "f0": v.get("f0") if v.get("f0_by") == "pyin" else None,
                     "cleaned": (v.get("clip_cleaned") or {}).get("mode") or "",   # HERESY 2894
                     "moods": _moods_of(j.stem, v),   # HERESY 3253
                     "solo": v.get("solo") is True,   # HERESY 3600
                     "bright": v.get("bright"), "text": str(v.get("text") or "")[:300], "seconds": v.get("seconds")})
    return rows


def _moods_of(vid, v):
    """HERESY 3253: a voice's mood samples there are: {mood: {text, seconds}} for moved and firm, each whose clip is beside the voice."""
    ms = v.get("moods") if isinstance(v.get("moods"), dict) else {}
    return {m: {"text": str((ms.get(m) or {}).get("text") or "")[:300], "seconds": (ms.get(m) or {}).get("seconds")}
            for m in MOOD_SAMPLES if isinstance(ms.get(m), dict) and _mood_path(vid, m).is_file()}


def _mood_path(vid, mood):
    return voices_home() / f"{vid}.mood-{mood}.wav"


REG = {"male": ((0, 105, "low"), (105, 135, "middle"), (135, 1e9, "high")), "female": ((0, 185, "low"), (185, 225, "middle"), (225, 1e9, "high"))}


# HERESY 2456 (Viktor 12.11.2026 on «🧪 Чтец · стоковые голоса · Drama 3»: «Их можно в дефолтный комплект голосов Драмы»): an engine's own set
# of voices (its manifest's "voice_set"): the Studio's twelve stock voices, made by Drama 3 itself, form Drama 3's timbre groups wherever they are,
# a kit's own made-up voices beside them; an engine without a set keeps the rule of 2403
VOICE_SETS = ("stock",)


def _groups(rows, kind=None):
    """The timbre groups: by gender and register, each read by its centre voice (the one nearest the group's mean pitch and brightness)."""
    import math
    by = collections.defaultdict(list)
    # HERESY 2403: the made-up voices form the groups where there are any (the room reads at home as it did); a fresh install has only the
    # Studio's stock voices, and they form them there
    kind = kind or ("made" if any(v["kind"] == "made" for v in rows) else "stock")
    for v in rows:
        if v["kind"] != kind or v["gender"] not in REG or not v["f0"] or v.get("solo"):
            continue
        reg = next(name for lo, hi, name in REG[v["gender"]] if lo <= v["f0"] < hi)
        by[v["gender"] + "-" + reg].append(v)
    out = []
    for key in ("male-low", "male-middle", "male-high", "female-low", "female-middle", "female-high"):
        vs = by.get(key)
        if not vs:
            continue
        pt = lambda v: (12 * math.log2(v["f0"]), (v.get("bright") or 0) / 250.0)   # semitones, and the brightness a quarter-tone a 60 Hz
        mean = [sum(pt(v)[i] for v in vs) / len(vs) for i in (0, 1)]
        centre = min(vs, key=lambda v: sum((a - b) ** 2 for a, b in zip(pt(v), mean)))
        out.append({"id": key, "gender": key.split("-")[0], "register": key.split("-")[1], "voices": [v["id"] for v in vs],
                    "centre": centre["id"], "langs": sorted({v["lang"] for v in vs if v["lang"]})})
    return out


def voices():
    _stock_sync()                                        # HERESY 2403
    rows = _voice_rows()
    order = {"stock": 0, "made": 1, "own": 2}            # HERESY 2456: the Studio's own set offered first, then the kit's made-up ones, then one's own
    rows.sort(key=lambda v: order.get(v["kind"], 1))
    sets = {k: _groups(rows, k) for k in VOICE_SETS if any(v["kind"] == k for v in rows)}
    return {"voices": rows, "groups": _groups(rows), "sets": sets}


def measure(wav):
    """Pitch by pYIN (librosa) over the voiced frames, and the brightness (the spectral centroid's median), from a voice's clip. HERESY 3090:
    a pitch above the line checked an octave down (octave_below); when it was pYIN's octave, the low pitch is the voice's and the high one
    is kept beside it (f0_octave)."""
    import librosa
    import numpy as np
    y, sr = librosa.load(str(wav), sr=16000, mono=True)
    f0, voiced, _p = librosa.pyin(y, fmin=60.0, fmax=420.0, sr=sr, frame_length=1024)
    f = f0[voiced & ~np.isnan(f0)] if f0 is not None else np.array([])
    if len(f) < 10:
        return None
    med = float(np.median(f))
    bright = float(np.median(librosa.feature.spectral_centroid(y=y, sr=sr)[0]))
    out = {"f0": round(med, 1), "gender": "male" if med < 160.0 else "female", "bright": round(bright), "f0_by": "pyin", "seconds": round(len(y) / sr, 2)}
    low = octave_below(y, sr, voiced, med) if med >= 160.0 else None
    if low:
        out.update(f0=round(low, 1), gender="male" if low < 160.0 else "female", f0_octave=round(med, 1))
    return out


def octave_below(y, sr, voiced, med):
    """HERESY 3090 (the donors' probe of 28.11.2026, day-2026-11-28/drama-clone): a donor's clip, a lecture recorded with its low end thin and
    a room's noise over it, gave pYIN 14 % of its frames voiced and those at 227.8 Hz; the harmonic product spectrum over the same frames
    (five harmonics, which hears a fundamental the recording lost) said 78 Hz, pYIN held under 180 Hz said 75 Hz, and every take Drama 3
    read in his voice sat at 77-82 Hz by all three. The Narrator called him a woman, and the drift guard read each of his true pieces again
    twice. The low pitch, when both the spectrum and pYIN under 180 Hz agree on it (within 15 %) and it lies 1.7 times or more below pYIN's
    median; else None. Checked on the Studio's 51 voices and every reader of datasets/raw (pitch-check.json): no woman moved."""
    import librosa
    import numpy as np
    S = np.abs(librosa.stft(y, n_fft=4096, hop_length=256, win_length=1024))
    freqs = np.fft.rfftfreq(4096, 1.0 / sr)
    lo, hi, top = int(np.searchsorted(freqs, 60.0)), int(np.searchsorted(freqs, 420.0)), S.shape[0] // 5
    v = np.asarray(voiced[:S.shape[1]], dtype=bool)
    if v.sum() < 10:
        return None
    L = np.log(S[:, :len(v)][:, v] + 1e-9)
    h = L[:top].copy()
    for k in range(2, 6):
        h += L[::k][:top]
    hps = float(np.median(freqs[lo + np.argmax(h[lo:hi], axis=0)]))
    if hps * 1.7 > med:
        return None
    f0, vl, _p = librosa.pyin(y, fmin=60.0, fmax=180.0, sr=sr, frame_length=1024)
    fl = f0[vl & ~np.isnan(f0)] if f0 is not None else np.array([])
    if len(fl) < 10:
        return None
    low = float(np.median(fl))
    return low if abs(low - hps) <= 0.15 * hps else None


MEASURE_LOCK = threading.Lock()


def _measure_one(j):
    v = _json(j, {})
    if not isinstance(v, dict) or v.get("f0_by") == "pyin":
        return v
    try:
        m = measure(j.with_suffix(".wav"))
    except Exception as e:                               # noqa: BLE001  said, the voice listed without its gender
        _say(f"the voice {j.stem} could not be measured: {e!r}"[:300])
        return v
    if m:
        v.update(m)
        _write(j, v)
    return v


def _measure_all():
    with MEASURE_LOCK:
        for j in sorted(voices_home().glob("*.json")):
            _measure_one(j)


def voice_file(vid, mood=""):
    if not VOICE_RE.match(str(vid or "")):
        raise ValueError("bad voice id")
    if mood:                                             # HERESY 3253: a mood's sample
        if mood not in MOOD_SAMPLES:
            raise ValueError("a mood's sample: moved or firm")
        p = _mood_path(vid, mood)
        if not p.is_file():
            raise FileNotFoundError(f"no {mood} sample of {vid}")
        return p
    p = voices_home() / (vid + ".wav")
    if not p.is_file():
        raise FileNotFoundError(f"no voice {vid}")
    return p


def voice_add(body):
    """One's own reference: refused without the user's word that the voice's owner consented (the page shows why, in red)."""
    if body.get("consent") is not True:
        raise ValueError("a voice of one's own is kept only on your word that its owner consented: cloning a voice without consent is a crime "
                         "in many countries, and the responsibility is yours")
    name = " ".join(str(body.get("name") or "").split())
    if not name:
        raise ValueError("give the voice a name")
    name_rule.check(name, 60)                            # HERESY 2462: a voice's name keeps the names' rule
    text = " ".join(str(body.get("text") or "").split())[:600]
    try:
        raw = base64.b64decode(str(body.get("audio_b64") or ""), validate=True)
    except (ValueError, TypeError):
        raise ValueError("the clip did not come whole")
    if not 2000 < len(raw) <= 40 * 2 ** 20:
        raise ValueError("a clip of a few seconds, up to 40 MB")
    head = upload_guard.inspect(raw, 40)                # HERESY 2659: WAV, FLAC, OGG, MP3 or a phone's M4A, AAC, 3GP, AMR by its bytes, not by the extension the page names
    vid = "own-" + time.strftime("%Y%m%d-%H%M%S-") + os.urandom(2).hex()
    src, _ = upload_guard.keep(raw, voices_home(), vid + ".source", head)
    out = voices_home() / (vid + ".wav")
    p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-t", "30", "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", str(out)],
                       capture_output=True, text=True, timeout=300, encoding="utf-8", errors="replace")
    src.unlink(missing_ok=True)
    if p.returncode != 0 or not out.is_file():
        raise ValueError("ffmpeg could not read it: " + failwords.cause(p.stderr, "?", code=p.returncode))
    v = {"name": name, "lang": str(body.get("lang") or "")[:8], "text": text, "kind": "own", "made_by": "",
         "consent": {"given": True, "at": time.strftime("%Y-%m-%d %H:%M"), "how": "the user's own word in the Reader, under the warning"}}
    if _sex(body) in SEXES:                              # HERESY 2891: its profile set by hand
        v["gender_set"] = _sex(body)
    clean = _clean_mode(body)                            # HERESY 2894: cleaned before it is kept
    if clean != "off":
        try:
            _clean_into(vid, v, clean, out)
        except Exception:
            for x in (out, voices_home() / (vid + ".json")):
                x.unlink(missing_ok=True)
            raise
    _write(voices_home() / (vid + ".json"), v)
    with MEASURE_LOCK:
        _measure_one(voices_home() / (vid + ".json"))
    _say(f"a voice of one's own kept: {name} ({vid}), on the user's word of consent")
    return next((r for r in _voice_rows() if r["id"] == vid), {"id": vid})


def _aside(gone, stem):
    """HERESY 2925: a clip put aside under its time (reader/voices-removed/<stem>.<time>.wav), never over one put aside in the same second."""
    t = time.strftime("%Y%m%d-%H%M%S")
    p, n = gone / f"{stem}.{t}.wav", 2
    while p.exists():
        p, n = gone / f"{stem}.{t}-{n}.wav", n + 1
    return p


def voice_remove(body):
    vid = str(body.get("id") or "")
    wav = voice_file(vid)
    gone = voices_home().parent / "voices-removed"
    gone.mkdir(exist_ok=True)
    for f in [wav, wav.with_suffix(".json")] + [_mood_path(vid, m) for m in MOOD_SAMPLES]:   # HERESY 3253: its mood samples with it
        if f.exists():
            shutil.move(str(f), str(gone / f.name))
    _say(f"the voice {vid} put aside (reader/voices-removed/)")
    return {"ok": True, "id": vid}


def voice_edit(body):
    """HERESY 2885 (Viktor 15.11.2026: «Свои голоса: правка… переименовать, перезаписать отрезок и слова»): one's own voice renamed, its words
    written anew, its language changed, its clip replaced by a new piece. Only a voice of one's own; a new clip asks the word of consent again,
    as the first did (it may be another person's voice), and the clip before it goes aside into reader/voices-removed/ under its time, never
    deleted. The fields not sent stay as they were; nothing changed, nothing written."""
    vid = str(body.get("id") or "")
    wav = voice_file(vid)
    j = wav.with_suffix(".json")
    v = _json(j, {})
    if not vid.startswith("own-") or not isinstance(v, dict) or v.get("kind") != "own":
        raise ValueError("only a voice of one's own is edited here")
    changed = []
    if "name" in body:
        name = " ".join(str(body.get("name") or "").split())
        if not name:
            raise ValueError("give the voice a name")
        name_rule.check(name, 60)                        # HERESY 2462
        if name != v.get("name"):
            v["name"] = name
            changed.append("name")
    if "text" in body:
        text = " ".join(str(body.get("text") or "").split())[:600]
        if not text:
            raise ValueError("the voice's words: what is said in its clip")
        if text != v.get("text"):
            v["text"] = text
            changed.append("words")
    if "lang" in body:
        lang = str(body.get("lang") or "")[:8]
        if lang != (v.get("lang") or ""):
            v["lang"] = lang
            changed.append("language")
    if "gender" in body:                                 # HERESY 2891: its profile set by hand, or back to its pitch («auto»)
        g = _sex(body)
        if g in SEXES and v.get("gender_set") != g:
            v["gender_set"] = g
            changed.append("profile")
        elif g == "auto" and "gender_set" in v:
            v.pop("gender_set")
            changed.append("profile")
    new = None
    clean = _clean_mode(body)                            # HERESY 2894
    if body.get("audio_b64"):
        if body.get("consent") is not True:
            raise ValueError("a new clip is kept only on your word that its voice's owner consented: cloning a voice without consent is a crime "
                             "in many countries, and the responsibility is yours")
        try:
            raw = base64.b64decode(str(body.get("audio_b64") or ""), validate=True)
        except (ValueError, TypeError):
            raise ValueError("the clip did not come whole")
        if not 2000 < len(raw) <= 40 * 2 ** 20:
            raise ValueError("a clip of a few seconds, up to 40 MB")
        head = upload_guard.inspect(raw, 40)            # HERESY 2659
        src, _ = upload_guard.keep(raw, voices_home(), vid + ".source", head)
        new = voices_home() / (vid + ".new.wav")
        pr = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-t", "30", "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", str(new)],
                            capture_output=True, text=True, timeout=300, encoding="utf-8", errors="replace")
        src.unlink(missing_ok=True)
        if pr.returncode != 0 or not new.is_file():
            new.unlink(missing_ok=True)
            raise ValueError("ffmpeg could not read it: " + failwords.cause(pr.stderr, "?", code=pr.returncode))
        changed.append("clip")
    if clean != "off" and new is None:                  # HERESY 2894: the clip it has, cleaned
        changed.append("cleaned")
    if not changed:
        return dict(next((r for r in _voice_rows() if r["id"] == vid), {"id": vid}), changed=[])
    if new is not None and clean != "off":               # a new clip cleaned before it takes the place of the old one
        cl = voices_home() / (vid + ".new.clean.wav")
        try:
            v["clip_cleaned"] = {"mode": clean, "profile": v.get("gender_set") or "auto", "at": time.strftime("%Y-%m-%d %H:%M"),
                                 "said": _clean_clip(new, clean, v.get("gender_set") or "auto", cl)}
        except Exception:
            cl.unlink(missing_ok=True)
            new.unlink(missing_ok=True)
            raise
        gone = voices_home().parent / "voices-removed"
        gone.mkdir(exist_ok=True)
        os.replace(str(new), str(_aside(gone, vid + ".as-recorded")))
        os.replace(str(cl), str(new))
        changed.append("cleaned")
    elif new is not None:
        v.pop("clip_cleaned", None)
    if new is None and clean != "off":
        _clean_into(vid, v, clean, voices_home() / (vid + ".wav"))
    if new is not None:
        gone = voices_home().parent / "voices-removed"
        gone.mkdir(exist_ok=True)
        shutil.move(str(wav), str(_aside(gone, vid)))
        os.replace(str(new), str(wav))
        v["consent"] = {"given": True, "at": time.strftime("%Y-%m-%d %H:%M"), "how": "the user's own word in the Reader, under the warning, for a new clip"}
        for k in ("f0", "gender", "bright", "f0_by", "seconds"):
            v.pop(k, None)
    _write(j, v)
    if new is not None or clean != "off":               # 2894: a cleaned clip measured again too
        with MEASURE_LOCK:
            _measure_one(j)
    _say(f"a voice of one's own edited: {v.get('name')} ({vid}): {', '.join(changed)}")
    return dict(next((r for r in _voice_rows() if r["id"] == vid), {"id": vid}), changed=changed)


def _voice_ref(vid, vs):
    """A voice as a piece's reference. HERESY 2885: its key carries the clip's time and its words, so a worker that keeps references read
    before never reads a voice edited since in its old clip or words."""
    w = voices_home() / (vid + ".wav")
    try:
        at = w.stat().st_mtime_ns
    except OSError:
        at = 0
    text = vs[vid]["text"]
    import zlib
    return {"key": f"voice:{vid}@{at}:{zlib.crc32(text.encode('utf-8')):08x}", "wav": str(w), "text": text}


def _mood_ref(vid, vs, mood):
    """HERESY 3253: the mood's sample of a voice as a piece's reference, or None (calm, no mood, or a voice with no sample of it: its own clip).
    Its key carries the sample's time and words, as a voice's does (2885)."""
    if mood not in MOOD_SAMPLES or not vid or mood not in ((vs.get(vid) or {}).get("moods") or {}):
        return None
    w = _mood_path(vid, mood)
    try:
        at = w.stat().st_mtime_ns
    except OSError:
        return None
    text = vs[vid]["moods"][mood].get("text") or ""
    import zlib
    return {"key": f"voice:{vid}#{mood}@{at}:{zlib.crc32(text.encode('utf-8')):08x}", "wav": str(w), "text": text}


def voice_mood(body):
    """HERESY 3253: a mood's sample of a voice kept ({id, mood, text, consent, audio_b64, ext, clean?}) or put aside ({id, mood, remove: true}).
    A voice of one's own or a made one (never a stock voice: the Studio's set stays as it ships); moved or firm (calm is the voice's own
    clip, edited as the voice). A clip is kept only on the word that its voice's owner consented, as any clip (it may be another person's);
    a sample replaced or removed goes aside into reader/voices-removed/ under its time, never deleted."""
    vid, mood = str(body.get("id") or ""), str(body.get("mood") or "")
    wav = voice_file(vid)
    j = wav.with_suffix(".json")
    v = _json(j, {})
    if not isinstance(v, dict) or vid.startswith("stock-") or v.get("kind") == "stock":
        raise ValueError("a mood's sample is kept for a voice of one's own or a made one, never the Studio's stock voices")
    if mood not in MOOD_SAMPLES:
        raise ValueError("a mood's sample: moved or firm (calm is the voice's own clip)")
    ms = v.get("moods") if isinstance(v.get("moods"), dict) else {}
    dst, gone = _mood_path(vid, mood), voices_home().parent / "voices-removed"
    if body.get("remove") is True:
        if dst.is_file():
            gone.mkdir(exist_ok=True)
            shutil.move(str(dst), str(_aside(gone, f"{vid}.mood-{mood}")))
        ms.pop(mood, None)
        v["moods"] = ms
        _write(j, v)
        _say(f"the {mood} sample of {v.get('name') or vid} put aside (reader/voices-removed/)")
        return dict(next((r for r in _voice_rows() if r["id"] == vid), {"id": vid}), changed=["removed"])
    if body.get("consent") is not True:
        raise ValueError("a mood's sample is kept only on your word that its voice's owner consented: cloning a voice without consent is a crime "
                         "in many countries, and the responsibility is yours")
    text = " ".join(str(body.get("text") or "").split())[:600]
    if not text:
        raise ValueError("the sample's words: what is said in its clip")
    try:
        raw = base64.b64decode(str(body.get("audio_b64") or ""), validate=True)
    except (ValueError, TypeError):
        raise ValueError("the clip did not come whole")
    if not 2000 < len(raw) <= 40 * 2 ** 20:
        raise ValueError("a clip of a few seconds, up to 40 MB")
    head = upload_guard.inspect(raw, 40)                # HERESY 2659
    src, _ = upload_guard.keep(raw, voices_home(), f"{vid}.mood-{mood}.source", head)
    new = voices_home() / f"{vid}.mood-{mood}.new.wav"
    pr = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-t", "30", "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", str(new)],
                        capture_output=True, text=True, timeout=300, encoding="utf-8", errors="replace")
    src.unlink(missing_ok=True)
    if pr.returncode != 0 or not new.is_file():
        new.unlink(missing_ok=True)
        raise ValueError("ffmpeg could not read it: " + failwords.cause(pr.stderr, "?", code=pr.returncode))
    rec = {"text": text, "at": time.strftime("%Y-%m-%d %H:%M"),
           "consent": {"given": True, "at": time.strftime("%Y-%m-%d %H:%M"), "how": "the user's own word in the Narrator, under the warning, for a mood's sample"}}
    clean = _clean_mode(body)                            # HERESY 2894: cleaned as a voice's clip is
    if clean != "off":
        cl = voices_home() / f"{vid}.mood-{mood}.clean.wav"
        try:
            rec["clip_cleaned"] = {"mode": clean, "profile": v.get("gender_set") or "auto", "at": rec["at"],
                                   "said": _clean_clip(new, clean, v.get("gender_set") or "auto", cl)}
        except Exception:
            cl.unlink(missing_ok=True)
            new.unlink(missing_ok=True)
            raise
        os.replace(str(cl), str(new))
    try:
        import soundfile as sf
        rec["seconds"] = round(float(sf.info(str(new)).duration), 2)
    except Exception:                                    # noqa: BLE001  its length unread: the window counts 15 s for it
        pass
    if dst.is_file():
        gone.mkdir(exist_ok=True)
        shutil.move(str(dst), str(_aside(gone, f"{vid}.mood-{mood}")))
    os.replace(str(new), str(dst))
    ms[mood] = rec
    v["moods"] = ms
    _write(j, v)
    _say(f"the {mood} sample of {v.get('name') or vid} kept, on the user's word of consent")
    return dict(next((r for r in _voice_rows() if r["id"] == vid), {"id": vid}), changed=[mood])


# ---------------------------------------------------------------- cards
def cards():
    try:
        s = H["gpus_state"]()
    except Exception:                                    # noqa: BLE001  the cards unread: Auto and the processor still offered
        s = {}
    cs = s.get("cards")                                  # HERESY 2930: {"error"} with no NVIDIA card (the Windows soak: a 500)
    names = {c.get("index"): c.get("name") for c in cs} if isinstance(cs, list) else {}
    jobs = [i for i in (s.get("roles") or {}).get("jobs") or [] if i in names]
    return {"cuda": [{"index": i, "name": names[i]} for i in jobs],
            "arc": [{"index": a.get("index"), "name": a.get("name"), "studio": s.get("studio_now") == a.get("index")} for a in s.get("arc") or []],
            "studio": s.get("studio_now")}


# ---------------------------------------------------------------- text into pieces
END = re.compile(r"[.!?…]+[\"»”’)\]]*(?=\s)")
# HERESY 2398 (Viktor 11.11.2026: «Греческие ; (вопрос) и · (точка с запятой) могут ломать токенизацию»): the Greek question mark (U+037E, or
# the ASCII ; it is canonically, after Greek letters) ends a sentence as ? does; the ano teleia (· U+0387 or U+00B7) is a place to cut a long one.
EL_END = re.compile(r"(?<=[\u0370-\u03ff\u1f00-\u1fff])[;\u037e][\"»”’)\]]*(?=\s)")
# HERESY 2427 (the testimony lane's finding, 11.11.2026: «「。！？」 фразу не режут»): Japanese and Chinese end a sentence with the ideographic
# full stop and the full-width ! and ?, and write no space after them, so END (which wants one) never saw a sentence there: a Japanese text
# went to the engine in pieces of the cap, cut wherever the cap fell. These end a sentence where they stand, their closing quotes with them;
# the sentences join back without a space (CJK_TAIL), and an over-long one is cut at 、，；： before a bare cut.
CJK_END = re.compile(r"[。！？｡][。！？｡!?.…]*[」』）〕】〉》\"»”’)\]]*")
CJK_TAIL = re.compile(r"[。！？｡、，；：][」』）〕】〉》\"»”’)\]]*$")
SPEAKER = re.compile(r"^\s*([^\s:<>|\d\[][^:<>|\n]{0,39}?)\s*[:：]\s*(.*)$")
VERSE_HEAD = re.compile(r"^\s*(?:[1-4]?[A-Za-zА-Яа-яЁёІіЇїЄєҐґЎў]{1,6}\.?\s+\d{1,3}:\d{1,3}|\d{1,3})[\s.:)]\s*")
STRONG = re.compile(r"\s*\[\d{1,5}\]")
# HERESY 2334 (Viktor 08.11.2026: «теги пауз [pause:600ms] и [pause:6s]… потом сторож и полуручная доводка: режем копию и удлиняем паузы до
# сотой секунды»): a pause written in the text ends its piece there and stands after it to the hundredth of a second, as heard (the quiet the
# trim leaves at the pieces' edges counted in): «[pause:600ms]», «[pause:6s]», «[pause:1.25s]», a bare number in seconds. The Studio's own tag,
# never an engine's (an engine's [pause] or [long pause] stays its own): the engine reads up to it as a phrase of its own, the silence is ours.
PAUSE_RE = re.compile(r"\[\s*pause\s*:\s*(\d{1,5}(?:[.,]\d{1,3})?)\s*(ms|s)?\s*\]", re.I)
PAUSE_MIN, PAUSE_MAX = 0.05, 60.0
MARK = re.compile(r"\x00(\d+(?:\.\d+)?)\x00")
MARK_SPLIT = re.compile(r"(\x00\d+(?:\.\d+)?\x00)")


def pause_s(m):
    """A pause tag's length in seconds, to the hundredth, within PAUSE_MIN..PAUSE_MAX."""
    v = float(m.group(1).replace(",", "."))
    v = v / 1000.0 if (m.group(2) or "s").lower() == "ms" else v
    return round(min(PAUSE_MAX, max(PAUSE_MIN, v)), 2)


def _marked(text):
    """The text with each pause tag as a mark the cutting keeps whole (a NUL, its seconds, a NUL)."""
    return PAUSE_RE.sub(lambda m: f" \x00{pause_s(m)}\x00 ", text)


# HERESY 2344 (the unified plan of 08.11.2026, the Reader's long form: «главы как дубли одной книги, один голос через всю книгу»; Viktor 08.11.2026:
# «тег [split] для очень длинных текстов: сегменты генерируются отдельными батчами под ОДНОЙ карточкой Библиотеки, с древом отец/сын по ним»):
# a text with [split] in it is a book. One run reads every part in turn, so one voice holds through the book (the anchor of its first long piece);
# each part then lands as a run and a take of its own (fixed piece by piece as any), the book's one gain on every part (one level through it),
# each part the child of the part before it in the family tree, filed in a section of the workspace named after the book.
SPLIT_RE = re.compile(r"\[\s*split\s*\]", re.I)
PARTS_MAX = 200


def _part_title(text, k):
    """A part's name: its first line when that is a heading (80 characters at most, no sentence's end, no speaker, a blank line after it or
    nothing), its bracketed tags left out; else «part K»."""
    lines = [x.strip() for x in str(text or "").strip().splitlines()]
    first = lines[0] if lines else ""
    if first and len(first) <= 80 and not re.search(r"[.!?…:;,]$", first) and not SPEAKER.match(first) and (len(lines) == 1 or lines[1] == ""):
        return " ".join(re.sub(r"\[[^\[\]\n]{0,80}\]", " ", first).split())[:80] or f"part {k}"
    return f"part {k}"


def sentences(par):
    out = []
    for chunk in MARK_SPLIT.split(par):                  # HERESY 2334: a pause's mark stands as a sentence of its own
        if MARK.fullmatch(chunk):
            out.append(chunk)
            continue
        at = 0
        ends = sorted(list(END.finditer(chunk)) + list(EL_END.finditer(chunk)) + list(CJK_END.finditer(chunk)), key=lambda m: m.start())
        for m in ends:
            if m.start() < at:                           # HERESY 2427: a stop inside the one before it (。! or ?」)
                continue
            s = chunk[at:m.end()].strip()
            if s:
                out.append(s)
            at = m.end()
        if chunk[at:].strip():
            out.append(chunk[at:].strip())
    return out


def _cap(s, cap):
    """A sentence longer than the engine takes, cut where a comma, a semicolon, a colon or a dash lets it, else at a space."""
    out = []
    while len(s) > cap:
        cut = max(s.rfind(x, 0, cap) for x in (", ", "; ", ": ", " — ", " – ", "· ", "\u0387 ", "、", "，", "；", "："))   # HERESY 2427: the CJK clause stops
        if cut < cap // 3:
            cut = s.rfind(" ", 0, cap)
        if cut <= 0:
            cut = cap
        out.append(s[:cut + 1].strip())
        s = s[cut + 1:].strip()
    if s:
        out.append(s)
    return out


def _gather(sents, target, cap):
    out, cur = [], ""
    for s in sents:
        if MARK.fullmatch(s):                            # HERESY 2334: a pause ends the piece, its mark riding on it
            if cur:
                out.append(cur + " " + s)
                cur = ""
            else:
                out.append(s)                            # no words before it here: pieces() gives it to the piece before
            continue
        for part in _cap(s, cap):
            if cur and len(cur) + 1 + len(part) > target:
                out.append(cur)
                cur = part
            else:
                cur = (cur + ("" if CJK_TAIL.search(cur) else " ") + part).strip()   # HERESY 2427: no space after 。！？
    if cur:
        out.append(cur)
    return out


def speakers(text):
    """A dialog's speakers in the order they first speak: lines «Name: words» (a name of up to four words, never starting in lower case, so a
    sentence with a colon in it is not one); a line without a name goes on the turn before it."""
    seen = []
    for line in str(text or "").splitlines():
        m = SPEAKER.match(line)
        if m and len(m.group(1).split()) <= 4 and not m.group(1)[0].islower() and m.group(1).strip() not in seen:   # a name: no lower-case start
            seen.append(m.group(1).strip())
    return seen[:SPEAKERS_MAX]


# HERESY 2439 (Viktor 12.11.2026: «Drama 3 takes are clean but monotone, no emotion from the tags»): each piece is its own generation, with no
# turn before it (upstream Drama 3 feeds its first and latest chunk back as context; the Narrator sends a piece alone), so a tag written at a
# paragraph's head, [calm, warm] or [determined], reached its first sentence only and the rest of the paragraph read plain. A piece that does not
# open with a mood of its own now reads in the mood said last before it in its paragraph (a dialog's turn): the bracket repeated at its head. A
# mood is a bracket of words that say how a sentence goes (an emotion, a pace, a voice, free words too); a sound in its place ([sighs], [laughs]) or
# a pause is not carried. Only for an engine whose tags are free-form brackets (Drama 3); the words the ear hears are the same.
BRACKET = re.compile(r"\[([^\[\]\n]{1,160})\]")
LEAD_BRACKET = re.compile(r"\s*\[([^\[\]\n]{1,160})\]")


def mood_inline(eng):
    """The engine's tags placed where they stand (sounds, pauses), lower case, when its tags are free-form brackets; else None (nothing carried)."""
    tg = eng.get("tags") or {}
    if tg.get("open") != "[" or tg.get("close") != "]":
        return None
    return {str(i).strip().lower() for g in tg.get("groups") or [] if isinstance(g, dict) and g.get("place") == "inline"
            for i in g.get("items") or []}


def is_mood(inner, inline):
    words = [w.strip().lower() for w in str(inner).split(",") if w.strip()]
    return bool(words) and any(w not in inline and not w.startswith("pause") for w in words)


def carry_moods(parts, inline):
    """The pieces of one paragraph (one turn), each that does not open with a mood of its own led by the mood said last before it."""
    mood, out = "", []
    for s in parts:
        lead = LEAD_BRACKET.match(s)
        if mood and not (lead and is_mood(lead.group(1), inline)) and not MARK.fullmatch(s.strip()):
            s = mood + " " + s
        for m in BRACKET.finditer(s):
            if is_mood(m.group(1), inline):
                mood = m.group(0)
        out.append(s)
    return out


def pieces(text, mode, split, eng, tags_on, gap, turn_gap, para_gap, carry=True, target=None, par_voices=None, moods=True, mood_state=None):
    """[{i, speaker, text, plain, gap}]: what each call reads, the words without tags (a reference's own words), the silence after it.
    carry (HERESY 2439): a paragraph's mood carried to its pieces that say none. target (HERESY 2474): a narration's pieces gathered up to
    this many characters instead of TARGET (the run's piece_chars, its cap given in eng). par_voices (HERESY 2947): a narration's voice for
    each paragraph, «» as the one above, «*» the run's own voice again, else a voice («g:…», «v:…»): its pieces' speaker «¶REF».
    moods (HERESY 3253): a paragraph's (a turn's, a verse's) [mood:…] picks its mood, held by the ones after it (a dialog's by each speaker), each
    piece's «mood»; the tags taken out of the words always, heeded only when moods is true. 3253b (the G6 verifier, 04.12.2026): a tag inside
    a unit reads from its place on (the words before it in the mood held, a piece ends at it), every tag counts; a narration's mood is held by
    the paragraph's voice (2947), so a paragraph cast to another voice does not take the narrator's; mood_state, the moods held, given by a
    book's caller to carry them across its parts."""
    strip = lambda s: " ".join(eng["tag_re"].sub(" ", s).split())
    cap, out = eng["max_chars"], []
    inline = mood_inline(eng) if tags_on and carry else None
    keep = (lambda parts: carry_moods(parts, inline)) if inline is not None else (lambda parts: parts)

    def add(spk, s, after):
        marks = [float(x) for x in MARK.findall(s)]      # HERESY 2334: a pause written after these words
        s = MARK.sub(" ", s)
        plain = strip(s)
        if not plain:
            if marks and out:                            # a pause with no words of its own: the piece before waits that long (pauses add up)
                out[-1]["pause"] = round(min(PAUSE_MAX, float(out[-1].get("pause") or 0) + sum(marks)), 2)
                out[-1]["gap"] = out[-1]["pause"]
            elif marks:
                lead.append(sum(marks))
            return
        out.append({"i": len(out), "speaker": spk, "text": " ".join(s.split()) if tags_on else plain, "plain": plain, "gap": after})
        if marks:
            out[-1]["pause"] = out[-1]["gap"] = round(min(PAUSE_MAX, sum(marks)), 2)

    mood_at = {} if mood_state is None else mood_state  # HERESY 3253: the mood said last, by speaker (a narration's by its paragraph's voice, 3253b)
    words_in = lambda t: bool(strip(MARK.sub(" ", t)))   # noqa: E731  3253b: words to read, not only an engine's tag or a pause

    def mood_runs(s, who=""):
        """HERESY 3253b: a unit's words cut at its mood tags, [(mood, words)]: the words before its first tag in the mood held for who, each
        tag's in its mood from its place on, the last held after it; a mood the Studio does not know changes nothing. A stretch with no words
        (an engine's tag, a pause) goes with the words after it, as one piece read them before; two stretches of one mood stay one. Off: the
        tags taken out, the unit whole and no mood."""
        if not moods:
            return [(None, MOOD_TAG.sub(" ", s))]
        runs, at, cur = [], 0, mood_at.get(who)
        for m in MOOD_TAG.finditer(s):
            runs.append([cur, s[at:m.start()]])
            w = m.group(1).strip().lower()
            if w in MOODS:
                cur = mood_at[who] = w
            at = m.end()
        runs.append([cur, s[at:]])
        out_, lead_ = [], ""
        for m, t in runs:
            t = lead_ + " " + t if lead_ else t
            if not words_in(t):
                lead_ = t if t.strip() else lead_
                continue
            lead_ = ""
            if out_ and out_[-1][0] == m:
                out_[-1][1] += " " + t
            else:
                out_.append([m, t])
        if lead_:
            if out_:
                out_[-1][1] += " " + lead_
            else:
                out_.append([cur, lead_])
        return [tuple(x) for x in out_]

    def with_mood(n0, m):
        if m:
            for q in out[n0:]:
                q["mood"] = m

    lead = []                                            # HERESY 2334: a pause before the first words
    text = _marked(str(text or "").replace("\r\n", "\n").replace("\r", "\n"))
    if mode == "dialog":
        turns, names = [], speakers(text)
        for line in text.split("\n"):
            m = SPEAKER.match(line)
            if m and m.group(1).strip() in names:
                turns.append([m.group(1).strip(), m.group(2)])
            elif line.strip():
                if turns:
                    turns[-1][1] += " " + line.strip()
                else:
                    turns.append(["", line.strip()])
        for spk, words in turns:
            flat = [(m, s) for m, w in mood_runs(words, spk) for s in _gather(sentences(w), cap, cap)]   # 3253b: a piece ends at a mood tag
            parts = keep([s for _, s in flat])
            for k, s in enumerate(parts):
                n0 = len(out)
                add(spk, s, gap if k < len(parts) - 1 else turn_gap)
                with_mood(n0, flat[k][0])
    elif split == "verse":
        for line in text.split("\n"):
            # a verse number, then an address; 3253b: found with the mood tags blanked, a tag before or between them leads the verse's words
            blank, cut = MOOD_TAG.sub(lambda t: " " * len(t.group(0)), line), 0
            for _ in range(2):
                h = VERSE_HEAD.match(blank[cut:])
                cut += h.end() if h else 0
            line = " ".join(t.group(0) for t in MOOD_TAG.finditer(line[:cut])) + " " + line[cut:]
            for m, words in mood_runs(STRONG.sub("", line), ""):
                s = words.strip()
                n0 = len(out)
                for seg in MARK_SPLIT.split(s):          # HERESY 2334: a pause inside a verse ends a piece there
                    if MARK.fullmatch(seg):
                        add("", seg, gap)
                    elif seg.strip():
                        for part in _cap(seg.strip(), cap):
                            add("", part, gap)
                with_mood(n0, m)
    else:
        cur = ""
        for j, par in enumerate(re.split(r"\n\s*\n", text)):
            ref = par_voices[j] if par_voices is not None and j < len(par_voices) else ""
            if ref:                                      # HERESY 2947: a voice of its own from here on, «*» the run's own again
                cur = "" if ref == "*" else ref
            flat = [(m, s) for m, w in mood_runs(par, cur) for s in _gather(sentences(" ".join(w.split())), target or min(TARGET, cap), cap)]   # 3253b
            parts = keep([s for _, s in flat])
            for k, s in enumerate(parts):
                n0 = len(out)
                add(("\u00b6" + cur) if cur else "", s, gap if k < len(parts) - 1 else para_gap)
                with_mood(n0, flat[k][0])
    if out and out[-1].get("pause") is None:            # HERESY 2334: a pause written at the very end stays (room for music after it)
        out[-1]["gap"] = 0.0
    if out and lead:                                     # a pause before the first words: silence before the take's first piece
        out[0]["lead_pause"] = round(min(PAUSE_MAX, sum(lead)), 2)
    return out


def piece_ref(run, p, spk, vid, vs, anchors, akey, voice_ref=None):
    """HERESY 3089 (Viktor 28.11.2026: «В Drama 3 мы так и не решили проёбы с клонированием голоса. Займись этим дотошно»): the reference a piece
    is read in, as (hold, ref, keep). A voice cast with a clip (one's own, a made or a stock voice) reads EVERY piece from its own clip and
    words. Before, a narration held its voice by its first piece of 2.5 s or more: the clip was heard by that piece alone, and every piece
    after it was read from that piece's sound, a clone of the clone (measured 28.11 on the processor, day-2026-11-28/drama-clone). The anchor
    stays where there is no clip to go back to: a narration with no voice cast, and a dialog's speaker with none (the engine's own voice, held
    by its first long piece). A scene's piece (HERESY 2699) holds nothing and carries its voices in its options. keep: the piece read becomes
    the anchor akey."""
    cast = bool(vid) and vid in vs
    hold = not cast and not p.get("speakers") and (run.get("mode") == "narration" or not vid)
    if hold and anchors.get(spk):
        return hold, {"key": akey}, False
    if cast and p.get("mood"):                           # HERESY 3253: the paragraph's mood picks the voice's sample of it, if it has one
        mr = _mood_ref(vid, vs, p["mood"])
        if mr:
            return hold, mr, hold
    return hold, ((voice_ref or _voice_ref)(vid, vs) if cast else None), hold


def drifted(target, f0):
    """A piece read in another gender than its voice (pYIN's medians): a man's voice (under 160 Hz) read above 190 Hz and above 1.7 times itself,
    or a woman's read under 140 Hz and under itself / 1.6. The ten-voice probe of 07.11 read its second man (97 Hz by pYIN) at 246 Hz in two turns
    of three (his ear: «второй голос оказался женщиной»); a shout or a whisper stays inside these bounds."""
    if not target or not f0:
        return False
    return f0 > max(190.0, target * 1.7) if target < 160 else f0 < min(140.0, target / 1.6)


# ---------------------------------------------------------------- the worker
class Worker:
    def __init__(self, eng, device, card, tier=None):
        env = dict(os.environ, HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1", PYTHONUNBUFFERED="1",
                   HF_HOME=str(kit() / "hf_cache"))
        env.pop("ONEAPI_DEVICE_SELECTOR", None)
        if device == "cuda":
            env.update(CUDA_VISIBLE_DEVICES=str(card), CUDA_DEVICE_ORDER="PCI_BUS_ID")
        elif device == "xpu":                            # the N-th Intel card; its kernel cache never kept (arc-b50: a stale one hangs it)
            env.update(CUDA_VISIBLE_DEVICES="", ONEAPI_DEVICE_SELECTOR=f"level_zero:{card - ARC_BASE}", SYCL_CACHE_PERSISTENT="0")
        else:
            env.update(CUDA_VISIBLE_DEVICES="")
        if tier:                                         # HERESY 2263: the quant and its split, for the engine's load
            env["READER_TIER"] = json.dumps(tier)
        self.key, self.device, self.card, self.label = (eng["id"], device, card, (tier or {}).get("id", "")), device, card, eng["label"]
        self.p = subprocess.Popen([eng["python"][device], str(HERE / "reader_worker.py"), "--module", eng["module"], "--device", device,
                                   "--kit", str(kit())], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                  encoding="utf-8", bufsize=1, env=env, cwd=str(kit()), **winx.group_kwargs())   # HERESY 2934
        self.q, self.err, self.n, self.busy, self.used = queue.Queue(), collections.deque(maxlen=400), 0, True, time.time()
        self.load_s = 0.0                                # HERESY 3073 (the review): its load as the engine said it, set when it is ready
        threading.Thread(target=self._out, daemon=True).start()
        threading.Thread(target=self._errs, daemon=True).start()

    def _out(self):
        for line in self.p.stdout:
            try:
                self.q.put(json.loads(line))
            except ValueError:
                self.err.append(line.rstrip()[:400])
        self.p.stdout.close()                            # HERESY 3469: its reader closes the pipe at its end, so a worker let go leaves none open
        self.q.put(None)

    def _errs(self):
        for line in self.p.stderr:
            self.err.append(line.rstrip()[:400])
        self.p.stderr.close()                            # HERESY 3469

    def tail(self, n=6):
        return stderr_why(list(self.err), n)             # HERESY 2375: the cause first, then the last lines (four lines lost a Traceback's cause)

    def _get(self, timeout):
        t0 = time.monotonic()
        while True:                                      # HERESY 3573: a Stop is heard while a piece is read, not after it
            if _gone():
                raise H["cancelled"]("stopped")
            left = timeout - (time.monotonic() - t0)
            try:
                m = self.q.get(timeout=max(0.0, min(0.5, left)))
                break
            except queue.Empty:
                if left <= 0:
                    raise RuntimeError(f"its worker said nothing for {timeout} s")
        if m is None:
            raise RuntimeError("its worker ended: " + (self.tail() or "no word"))
        return m

    def ready(self):
        m = self._get(LOAD_S)
        if m.get("event") != "ready":
            raise RuntimeError(m.get("error") or "the engine did not load")
        return m

    def ask(self, req, timeout=PIECE_S):
        self.n += 1
        req["id"] = self.n
        self.p.stdin.write(json.dumps(req, ensure_ascii=False) + "\n")
        self.p.stdin.flush()
        while True:
            m = self._get(timeout)
            if m.get("id") == self.n:
                return m

    def alive(self):
        return self.p.poll() is None

    def close(self):
        try:
            self.p.stdin.write('{"op": "quit"}\n')
            self.p.stdin.flush()
            self.p.wait(timeout=20)
        except (OSError, ValueError, subprocess.TimeoutExpired):
            try:
                winx.kill_group(self.p.pid, 9)           # its own session: the worker and what it started, nothing else (2934: the tree on Windows)
            except OSError:
                pass
        _let_go(self.p)                                  # HERESY 3469


W = {"w": None}
W_LOCK = threading.Lock()


def _worker(eng, device, card, tier=None, gate=None):
    """The worker for this engine on this device (and tier), the kept one when it matches, else a new one (the old let go first). HERESY 3073 (the
    review): gate(), asked under W_LOCK before a worker starts, why it may not start now (the Intel card given away meanwhile: ArcGave), else None;
    yield_arc() looks for the worker under the same lock, so a worker either is there to be ended or never starts."""
    with W_LOCK:
        why = gate() if gate else None
        if why:
            raise ArcGave(why)
        w = W["w"]
        if w and w.alive() and w.key == (eng["id"], device, card, (tier or {}).get("id", "")):
            w.busy = True
            return w, False
        if w:
            W["w"] = None
            w.close()
        w = Worker(eng, device, card, tier)
        W["w"] = w
    try:
        m = w.ready()
    except Exception:
        with W_LOCK:
            if W["w"] is w:
                W["w"] = None
        w.close()
        raise
    try:                                                 # HERESY 3073 (the review): its load as measured, for the busy dialog's estimate
        w.load_s = float(m.get("load_s") or 0)
    except (TypeError, ValueError):
        w.load_s = 0.0
    _say(f"{eng['label']} loaded on " + ("GPU " + str(card) if device == "cuda" else "the Intel card" if device == "xpu" else "the processor") +
         (f" ({tier['quant']})" if tier else "") + f" in {m.get('load_s')} s")
    return w, True


def _release(w, keep):
    if _gone() and w is W["w"]:                          # HERESY 3573: its reading was stopped: it ends in the middle of the piece, not after it
        keep = False
        try:
            winx.kill_group(w.p.pid, 9)
        except (OSError, AttributeError):                # gone by now, or a stand-in of a test
            pass
    with W_LOCK:
        w.busy, w.used = False, time.time()
        if not keep and W["w"] is w:
            W["w"] = None
            w.close()


def _reaper():
    while True:
        time.sleep(15)
        with W_LOCK:
            w = W["w"]
            if w and not w.busy and (not w.alive() or time.time() - w.used > IDLE_S):
                W["w"] = None
                w.close()
                _say(f"{w.label} let its card go (idle {IDLE_S} s)")


def unload():
    """The kept worker let go now (a card wanted for something else)."""
    with W_LOCK:
        w = W["w"]
        if w and not w.busy:
            W["w"] = None
            w.close()
            return {"ok": True, "freed": True}
    return {"ok": True, "freed": False}


def _held():
    """{card: MiB} the kept, idle worker holds: its own memory, counted free for a run of the same engine there (as the Artist's kept painters)."""
    w = W["w"]
    if not w or w.busy or not w.alive() or w.device != "cuda":
        return {}
    try:
        a = subprocess.run(["nvidia-smi", "--query-compute-apps=pid,used_memory", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=20, encoding="utf-8", errors="replace")
        mb = sum(int(r.split(",")[1]) for r in a.stdout.strip().splitlines() if _in_session(r.split(",")[0].strip(), w.p.pid))
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return {}
    return {w.card: mb} if mb else {}


def _in_session(pid, leader):
    """HERESY 2263: a process of the worker's own session (the worker, or the server an engine started under it)."""
    try:
        return winx.in_group(pid, leader)                # HERESY 2934: os.getpgid on Linux, the worker's tree on Windows
    except (OSError, ValueError):
        return False


# ---------------------------------------------------------------- HERESY 2266: the ear and its score
def _el_sound(s):
    """HERESY 2311: a Greek word as it sounds, in Latin letters (s already lowercase, its marks off). Whisper writes Greek by ear: η, υ, ει, οι for
    one [i], αι for [e], ω for [o] (46 words flagged in Claude's card read in Greek on 10.11, most of them «λέη» for «λέει», «είνε» for «είναι»).
    A Latin word inside the Greek text (Viktor, SUNO, Ruach, credits) is heard back in Greek letters («Βίκτορ», «Σούνο», «ρουάχ»), and Whisper
    sometimes writes a Greek word in Latin («λόgos»): both sides go to one key. A letter of a script no reading of ours has (Whisper's slips for γ:
    «πληκτρολοぎου», «έغραψε») drops out; Hebrew and Cyrillic stay, for word_diff to compare by their consonants (_skeleton)."""
    s = re.sub(r"[a-z]+", lambda m: _lat_sound(m.group(0)), s)
    for a, b in (("ου", "u"), ("αι", "e"), ("ει", "i"), ("οι", "i"), ("υι", "i"), ("αυ", "av"), ("ευ", "ev"), ("ηυ", "iv"), ("μπ", "b"),
                 ("ντ", "d"), ("γκ", "g"), ("γγ", "g"), ("τσ", "ts"), ("τζ", "dz")):
        s = s.replace(a, b)
    s = s.translate(EL2LAT)
    s = "".join(c for c in s if "a" <= c <= "z" or not c.isalpha() or 0x0400 <= ord(c) <= 0x04FF or 0x0590 <= ord(c) <= 0x05FF)
    return re.sub(r"(.)\1+", r"\1", s)


def _lat_sound(w):
    """A Latin word as a Greek reader says it, in the same key as _el_sound: ch [x], th, ph [f], c/q [k], w [v], y [i], a silent final e."""
    for a, b in (("ch", "h"), ("ph", "f"), ("ck", "k"), ("au", "o"), ("ou", "u"), ("ee", "i"), ("oo", "u"), ("c", "k"), ("q", "k"), ("w", "v"),
                 ("x", "ks"), ("y", "i"), ("j", "i")):
        w = w.replace(a, b)
    return w[:-1] if len(w) > 3 and w.endswith("e") and w[-2] not in "aeiou" else w


def _he_latin(w):
    """HERESY 2311: a Latin word inside a Hebrew text (SUNO, Anthropic) as Whisper writes it back in Hebrew letters: its consonants, a vowel at its
    start as א, i/y as י, o/u as ו, a and e left out («ל-SUNO» heard «לסונו», «Anthropic» heard «אנתרופיק»)."""
    for a, b in (("sh", "ש"), ("ch", "ח"), ("th", "ת"), ("ph", "פ"), ("ck", "ק"), ("ts", "צ")):
        w = w.replace(a, b)
    w = re.sub(r"^[aeiou]", "א", w)
    return w.translate(LAT2HEB)


def _script(k):
    """HERESY 2311: the scripts a word's key is written in (cyr, el, he, lat; a key of digits has none), so a word of a third script is told
    even where the text's own fold put a few of its letters into the text's script (ι, ο, α, ε and ה, ו into Cyrillic)."""
    out = set()
    for c in k:
        o = ord(c)
        if 0x0400 <= o <= 0x04FF:
            out.add("cyr")
        elif 0x0370 <= o <= 0x03FF or 0x1F00 <= o <= 0x1FFF:
            out.add("el")
        elif 0x0590 <= o <= 0x05FF:
            out.add("he")
        elif c.isalpha():
            out.add("lat")
    return frozenset(out)


def _skeleton(k):
    """HERESY 2311 (Viktor 10.11.2026: «Не транслитерируй ничего для Чтеца. Пусть всё идёт на своих глифах»): a word of a third script in the text
    (Αἵρεσις in a Russian reading, וְרוּחַ in a Greek one) is heard back in the text's own letters; the two are compared by their consonants in
    Latin, the vowels and the letters that are vowels in Hebrew (א ה ו י ע inside a word) left out, so a name read right is no swap and a
    word dropped or put in still counts."""
    out = []
    for i, c in enumerate(k):
        if c in "וי" and i == 0:
            out.append("v" if c == "ו" else "")
            continue
        out.append(SKEL.get(c, "" if c in "aeiouyаеиоуыэюяєіїёйαεηιουωאהוייע" else c if "a" <= c <= "z" else ""))
    s = "".join(out).replace("ch", "h").replace("kh", "h").replace("ph", "f").replace("th", "t").replace("ks", "x").replace("ts", "c")
    return re.sub(r"(.)\1+", r"\1", s)


def _letters(s, lang):
    """The letters of a text for the score: lowercase, the marks off (the acute too: a key compared, never a text read or kept), the punctuation
    and the spaces off; ё/э/ы folded in Russian and Ukrainian as the probes' scorer does; Greek by its sound (_el_sound); in Hebrew a Latin word
    in Hebrew letters and the final forms folded (HERESY 2311)."""
    import unicodedata
    s = unicodedata.normalize("NFD", str(s or "").lower())
    s = unicodedata.normalize("NFC", "".join(c for c in s if unicodedata.category(c) != "Mn"))
    if lang in ("ru", "uk", "be", "el"):
        s = s.translate(HEAR_MAP)
    if lang in ("ru", "uk", "be"):
        s = s.translate(LAT2CYR).translate(HEAR_MAP)
    s = re.sub(r"[\W_]+", "", s)
    if lang == "el":
        s = _el_sound(s)
    elif lang == "he":
        s = re.sub(r"[a-z]+", lambda m: _he_latin(m.group(0)), s).translate(HE_FOLD)
    return s


def _ed(a, b):
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, d[0] = d[0], i
        for j, y in enumerate(b, 1):
            prev, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, prev + (x != y))
    return d[len(b)]


@functools.lru_cache(maxsize=32)
def _sign(lang):
    """Whisper's sign-offs and credits as the score sees them, in every language for every one: a Russian credit comes after a Belarusian reading too."""
    return frozenset(x for x in (_letters(x, lang) for x in SIGN_OFF) if len(x) > 2), tuple(x for x in (_letters(x, lang) for x in SIGN_CREDIT) if len(x) > 1)


def own_tail(ref, heard, lang):
    """HERESY 3575 (28.12.2026: «Субтитры создавал …» after a perfect short sentence of the radio's host, and by the letters' score the reading was thrown away):
    what Whisper put after the text's end by itself. (the heard without it, its words or ""). `heard`: words with their times, or a text. A tail is
    Whisper's own only when it is one of its sign-offs or begins as its credits do, and the text is nearer to what was heard without it: a text that says such
    words itself is judged by them. A last word misheard, dropped or put in before them stays, and is counted."""
    listed = isinstance(heard, list)
    toks = [str(w[2]) for w in heard] if listed else list(str(heard or "")) if lang in ("ja", "zh") else str(heard or "").split()
    glue = "" if lang in ("ja", "zh") else " "
    off, credit = _sign(lang)
    for j in range(max(0, len(toks) - OWN_LETTERS), len(toks)):
        t = _letters(glue.join(toks[j:]), lang) if _letters(toks[j], lang) else ""      # a full stop by itself belongs to what stands before it
        if t in off or (len(t) <= OWN_LETTERS and t.startswith(credit)):
            r, head, whole = _letters(ref, lang), *(_letters(rn.expand(glue.join(x), lang)[0], lang) for x in (toks[:j], toks))
            if _ed(r, head) < _ed(r, whole):
                return (heard[:j] if listed else glue.join(toks[:j]).strip()), glue.join(toks[j:]).strip()
            break
    return heard, ""


def voice_after(path, words, own):
    """HERESY 3575: whether somebody really speaks after the text's last word, where Whisper heard `own`: then they are the engine's words and not Whisper's.
    Whisper writes its own on silence; a voice that says so many letters sounds half their time at least."""
    import reader_tail as rt
    try:
        x, sr = rt._mono(path)
    except (OSError, RuntimeError, ValueError):
        return False
    db, _hop = rt.frames_db(x, sr)
    on = db[int(((float(words[-1][1]) if words else 0.0) + rt.WORD_SLACK_S) / rt.HOP_S):] >= max(rt.speech_db(db) - 25.0, -60.0)
    return float(on.sum()) * rt.HOP_S >= max(OWN_VOICE_S, 0.5 * len(re.sub(r"[\W_]+", "", own)) / SPEECH_CPS)


def score(ref, heard, lang, own=False):
    """(CER, edits, letters) of what Whisper heard against what the engine was asked to read; (None, 0, n) for a piece too short to score. Whisper's own
    words after the end are no letters of the reading (HERESY 3575); own: they were really said, and count."""
    heard = heard if own else own_tail(ref, heard, lang)[0]
    r, h = _letters(ref, lang), _letters(rn.expand(str(heard or ""), lang)[0], lang)   # HERESY 2397: Whisper's figures in words as the text's
    if len(r) < CER_MIN_CHARS:
        return None, 0, len(r)
    e = _ed(r, h)
    return round(e / len(r), 4), e, len(r)


def _word_keys(text, lang):
    """HERESY 2295: the words of a text as the score sees them (the same _letters: the acute off, ё/э/ы and Latin folded, the glyph map's letters
    folded, the punctuation off), each with its own form for the report; a token left with no letters (a dash) is no word. A hyphen between
    letters parts the words on both sides (HERESY 2311: Whisper wrote «Γραμμή-Γραμμή» for «γραμμή γραμμή», «ל-SUNO» stays «ל» + «SUNO»)."""
    out = []
    for tok in re.sub(r"(?<=\w)[-‐‑](?=\w)", " ", str(text or "")).split():
        k = _letters(tok, lang)
        if k:
            out.append((k, tok.strip(".,;:!?…—–-«»\"“”„()[]")))
    return out


def word_diff(ref, heard, lang, own=False):
    """HERESY 2295 (Viktor 09.11.2026, the blind test of Drama 3's quants: three takes with a word that is not in the text, «прОбыв», «пувО»,
    «пашидИм» after «глубоко» at 0:11, heard by Whisper at 1.5–2.6 % of letters off, far under the 12 % line): Whisper's words aligned to the
    text's words. Each word INSERTED or DROPPED is an error, and a content word heard as another word (SWAP_MIN letters, SWAP_FAR of them off);
    a word Whisper split or joined («кто то» for «кто-то») is none, nor a slip of a letter, nor a number in figures on one side only (the
    letters' score keeps those). `heard` is Whisper's words with their times ([start, end, word]) or its text. {"errors": n, "why": [...]} with
    each why {"kind": inserted|dropped|swapped, "word": …, "as": …, "t": seconds in the piece or None}. Whisper's own sign-off or credit on the
    piece's trailing quiet is no word (HERESY 2311, 3575); own: it was really said, and counts."""
    heard = heard if own else own_tail(ref, heard, lang)[0]
    r = _word_keys(ref, lang)
    if isinstance(heard, list):
        h = []
        for w in heard:
            for k, tok in _word_keys(w[2], lang):
                h.append((k, tok, float(w[0])))
    else:
        h = [(k, tok, None) for k, tok in _word_keys(heard, lang)]
    n, m = len(r), len(h)

    def sub(a, b):
        if a == b:
            return 0.0
        if _script(a) != _script(b):                     # HERESY 2311: a word of another script heard in the text's own: their consonants
            a, b = _skeleton(a), _skeleton(b)
            if not a or not b:
                return 0.0 if a == b else 1.0
        return min(1.0, _ed(a, b) / max(len(a), len(b)))

    D = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        D[i][0] = float(i)
    for j in range(1, m + 1):
        D[0][j] = float(j)
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            D[i][j] = min(D[i - 1][j] + 1, D[i][j - 1] + 1, D[i - 1][j - 1] + sub(r[i - 1][0], h[j - 1][0]))
    ops, i, j = [], n, m                                 # back from the end: ("=", i, j) the same word, ("s", i, j), ("d", i, None), ("i", None, j)
    while i or j:
        if i and j and abs(D[i][j] - D[i - 1][j - 1] - sub(r[i - 1][0], h[j - 1][0])) < 1e-9:
            ops.append(("=" if r[i - 1][0] == h[j - 1][0] else "s", i - 1, j - 1))
            i, j = i - 1, j - 1
        elif i and abs(D[i][j] - D[i - 1][j] - 1) < 1e-9:
            ops.append(("d", i - 1, None))
            i -= 1
        else:
            ops.append(("i", None, j - 1))
            j -= 1
    ops.reverse()
    why, k = [], 0
    while k < len(ops):                                  # each run of differences between two words heard as written, judged as one
        if ops[k][0] == "=":
            k += 1
            continue
        e = k
        while e < len(ops) and ops[e][0] != "=":
            e += 1
        run, k = ops[k:e], e
        rs = "".join(r[x[1]][0] for x in run if x[1] is not None)
        hs = "".join(h[x[2]][0] for x in run if x[2] is not None)
        if rs == hs or (rs and hs and any(x[0] != "s" for x in run) and _ed(rs, hs) <= 1):
            continue                                     # split or joined, at most a letter off
        if re.search(r"\d", rs + hs):
            continue                                     # a number in figures: the letters' score has it
        prev_t = next((h[x[2]][2] for x in reversed(ops[:e - len(run)]) if x[2] is not None), None)
        next_t = next((h[x[2]][2] for x in ops[e:] if x[2] is not None), None)
        for op, a, b in run:
            if op == "i":
                why.append({"kind": "inserted", "word": h[b][1], "t": h[b][2]})
            elif op == "d":
                why.append({"kind": "dropped", "word": r[a][1], "t": next_t if next_t is not None else prev_t})
            elif len(r[a][0]) >= SWAP_MIN and sub(r[a][0], h[b][0]) >= SWAP_FAR:
                why.append({"kind": "swapped", "word": r[a][1], "as": h[b][1], "t": h[b][2]})
    home = _script(_letters(HOME_WORD.get(lang, "a"), lang))     # HERESY 2311: a word of a third script and what was heard for it, kept apart
    far = [x for x in ops if x[1] is not None and _script(r[x[1]][0]) != home]
    return {"errors": len(why), "why": why, "far_ref": [r[x[1]][1] for x in far],
            "far_heard": [h[x[2]][1] for x in far if x[2] is not None]}


def score_near(ref, heard, lang, wd, own=False):
    """HERESY 2311: the letters' score with the words of a third script left out on both sides (Αἵρεσις in a Russian reading and the «Хайресис»
    Whisper wrote for it): a word read right in other letters is no edit of the text's own, and word_diff judges it by its consonants."""
    if not wd.get("far_ref"):
        return score(ref, heard, lang, own)
    heard = heard if own else own_tail(ref, heard, lang)[0]              # before the words of a third script leave it: a credit's own name may be one

    def without(text, words):
        left = list(words)
        out = []
        for tok in re.sub(r"(?<=\w)[-‐‑](?=\w)", " ", str(text or "")).split():
            t = tok.strip(".,;:!?…—–-«»\"“”„()[]")
            if t in left:
                left.remove(t)
                continue
            out.append(tok)
        return " ".join(out)
    return score(without(ref, wd["far_ref"]), without(heard, wd["far_heard"]), lang, own)


WHY_RE = re.compile(r"Traceback|Error\b|error:|exception|what\(\)|terminate|abort|killed|out of memory|No such file|not found|cannot|failed", re.I)


def stderr_why(lines, keep=6):
    """HERESY 2375 (his question of 10.11, why the Narrator fell on English: three lines of stderr lost the cause): a helper's last words for an
    error, up to four distinct lines that say why (a Traceback, an …Error, an exception, out of memory…) first, then «…» and its last lines; a
    traceback's own frames («  File …», «    code») never stand for the cause."""
    lines = [x.rstrip() for x in lines if x and x.strip()]
    frame = re.compile(r"^\s+(File \"|\S)")
    tail = lines[-keep:]
    why = list(dict.fromkeys(x.strip() for x in lines[:-keep] if WHY_RE.search(x) and not frame.match(x)))[-4:]
    return " | ".join(why + (["…"] if why else []) + tail)[:1400]


class Hearer:
    """The run's ear: reader_hear.py in the lab's own Python, Whisper on the processor, pieces handed over as they are read and heard in their
    order while the engine reads the next ones. A failure is kept in .error and said; a piece it could not hear has no score, never a clean one."""

    def __init__(self, lang, tag_re, threads=HEAR_THREADS):
        self.lang, self.tag_re, self.res, self.error, self.q = lang, tag_re, {}, "", queue.Queue()
        self.err, self.pending, self.lock = collections.deque(maxlen=200), 0, threading.Lock()
        model = paths.at(paths.WHISPER, kit()) / "whisper-large-v3-ct2-float16"
        self.p = None
        if not model.is_dir():
            self.error = "Whisper large-v3 is not in this Studio yet: Engine → Models and LoRAs fetches it (3.1 GB)"   # HERESY 2955: plain words, where to get it
            return
        self.p = subprocess.Popen([sys.executable, str(HERE / "reader_hear.py"), "--model", str(model), "--threads", str(threads)],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", bufsize=1,
                                  env=dict(os.environ, CUDA_VISIBLE_DEVICES="", PYTHONUNBUFFERED="1"), cwd=str(kit()), **winx.group_kwargs())
        threading.Thread(target=self._errs, daemon=True).start()
        threading.Thread(target=self._run, daemon=True, name="reader-ear").start()

    def _errs(self):
        for line in self.p.stderr:
            self.err.append(line.rstrip()[:300])
        self.p.stderr.close()                            # HERESY 3469: its reader closes the pipe at its end

    def _line(self):
        line = self.p.stdout.readline()
        if not line:
            raise RuntimeError("the ear ended: " + stderr_why(list(self.err)))
        return json.loads(line)

    def _run(self):
        try:
            m = self._line()
            if m.get("event") != "ready":
                raise RuntimeError(m.get("error") or "Whisper did not load")
            while True:
                item = self.q.get()
                if item is None:
                    break
                i, wav, ref = item
                self.p.stdin.write(json.dumps({"id": i, "wav": wav, "lang": self.lang, "nodigits": not re.search(r"\d", ref), "beam": HEAR_BEAM},
                                              ensure_ascii=False) + "\n")
                self.p.stdin.flush()
                a = self._line()
                with self.lock:
                    if a.get("ok"):
                        words, own = own_tail(ref, a.get("words") or [], self.lang)
                        said = bool(own) and voice_after(wav, words, own)      # HERESY 3575: words Whisper adds to a silence are not the reading's; words that sound are
                        if said:
                            words, own = a["words"], ""
                        c, e, n = score(ref, a["text"], self.lang, said)
                        self.res[i] = {"heard": (a["text"] if said else own_tail(ref, a["text"], self.lang)[0])[:400], "cer": c, "edits": e, "letters": n, "s": a.get("s"),
                                       "words": words[-8:], **({"own": own[:100]} if own else {})}   # HERESY 2335: the last words' times, for the tail guard
                        if c is not None:                # HERESY 2295: the words too, where the piece is long enough to score
                            wd = word_diff(ref, words or a["text"], self.lang, said)
                            self.res[i].update(werr=wd["errors"], why=wd["why"][:8])
                            if wd["far_ref"]:            # HERESY 2311: the letters scored without the words of a third script
                                c2, e2, n2 = score_near(ref, a["text"], self.lang, wd, said)
                                if c2 is not None:
                                    self.res[i].update(cer=c2, edits=e2, letters=n2, far=wd["far_ref"][:6])
                    else:
                        self.res[i] = {"error": str(a.get("error"))[:200]}
                    self.pending -= 1
        except (OSError, ValueError, RuntimeError) as e:
            with self.lock:
                self.error = self.error or str(e)[:300]
                self.pending = 0
        finally:
            self.close()

    def ref(self, said):
        """What the engine was asked to read, its tags taken out: the words the ear compares (a furtive patach's alef taken out again, 2375)."""
        return " ".join(FURTIVE_BACK.sub("", self.tag_re.sub(" ", said or "")).split())

    def put(self, i, wav, said):
        if self.p is None or self.error:
            return
        with self.lock:
            self.pending += 1
            self.res.pop(i, None)
        self.q.put((i, str(wav), self.ref(said)))

    def wait(self, job, timeout=HEAR_S * 4):
        """Until every piece handed over is heard (or the ear failed, or the run was stopped); False when it ran out of time."""
        t0 = time.time()
        while True:
            with self.lock:
                if self.pending <= 0 or self.error:
                    return True
            if job.get("cancel"):
                raise H["cancelled"]("stopped")
            if time.time() - t0 > timeout:
                return False
            time.sleep(0.5)

    def close(self):
        if self.p is not None and self.p.poll() is None:
            try:
                self.q.put(None)
                self.p.stdin.write('{"op": "quit"}\n')
                self.p.stdin.flush()
                self.p.wait(timeout=20)
            except (OSError, ValueError, subprocess.TimeoutExpired):
                try:
                    winx.kill_group(self.p.pid, 9)
                except OSError:
                    pass
        if self.p is not None:
            _let_go(self.p, self.p.stdout)               # HERESY 3469: its stdout read by _run alone, which calls this at its end


def _let_go(p, *more):
    """HERESY 3469 (the audit of 17.12.2026): a worker let go: its stdin closed (its end of input), then waited for (killed when it still runs past
    a little while; no zombie), and the pipes in more closed (those its own threads do not close at their end). Every Narrator's worker left three
    pipes open before."""
    def shut(f):
        try:
            if f is not None and hasattr(f, "close"):
                f.close()
        except (OSError, ValueError):
            pass
    shut(getattr(p, "stdin", None))
    try:
        p.wait(timeout=10)
    except subprocess.TimeoutExpired:
        try:
            p.kill()
            p.wait(timeout=10)
        except (OSError, AttributeError, subprocess.TimeoutExpired):   # gone by now, or a stand-in of a test
            pass
    for f in more:
        shut(f)


def _take_t(p, t):
    """HERESY 2295: a time inside a piece's reading as a time in the take (its place in the take less the silence trimmed before it)."""
    if t is None or not isinstance(p.get("at"), list):
        return None
    return round(max(float(p["at"][0]), float(p["at"][0]) + float(t) - float(p.get("lead") or 0)), 2)


def _mmss(t):
    return f"{int(t // 60)}:{t % 60:04.1f}"


def _why_text(why, p=None, lang="en"):
    """The words a piece was read again for: «inserted: “пуво” at 0:11.2», in English for the log, in the page's language for the take's
    note (HERESY 2860)."""
    out = []
    for x in why:
        t = _take_t(p, x.get("t")) if p is not None else x.get("t")
        out.append(_flag_words(x["kind"], x["word"], x.get("as", ""), t, lang))
    return ", ".join(out)


def _flag_words(kind, word, heard, t, lang="en"):
    """HERESY 2860: one word flagged, as the note says it: swapped, inserted or dropped, at its time in the take."""
    at = " " + NW.w(lang, "at", _mmss(t)) if t is not None else ""
    if kind == "swapped":
        return NW.w(lang, "swapped", word, heard or "") + at
    if kind in ("inserted", "dropped"):
        return NW.w(lang, kind, word) + at
    return f"{kind}: “{word}”" + at


def reread_why(run):
    """HERESY 2295: for the run card, each piece read again: which, why (its words with their times in the take, or its letters), the reading
    kept of how many."""
    out = []
    for p in run.get("pieces") or []:
        rr = p.get("reread")
        if not isinstance(rr, dict):
            continue
        why = [dict(kind=x["kind"], word=x["word"], heard=x.get("as"), at=_take_t(p, x.get("t"))) for x in (rr.get("why") or [])[:4]]
        out.append({"piece": p["i"] + 1, "why": why, "cer": rr.get("cer_first"), "kept": rr.get("kept_read") or (2 if rr.get("kept") == "again" else 1),
                    "reads": rr.get("reads") or 2})
    return out[:12]


def _off(r):
    """HERESY 2295: why a heard piece is read again: its words (inserted, dropped, a content word swapped) or its letters (2266's line)."""
    if r.get("cer") is None:
        return False
    return bool(r.get("werr")) or (r["cer"] >= CER_REREAD and r["edits"] >= CER_EDITS)


def _rank(r):
    """The better of a piece's readings: fewer word errors, then fewer letters off."""
    return (r.get("werr") or 0, r["cer"] if r.get("cer") is not None else 9.0)


def _hear_pass(d, run, eng, w, hearer, reqs, job):
    """After the engine read every piece: wait for the ear, then each piece heard off its words (HERESY 2295: a word inserted, dropped or
    swapped, or 2266's letters) read again with another seed, up to READS_MAX readings in all, the best kept (fewest word errors, then the
    fewest letters off; its first reading kept beside as piece-NNN.first.wav when another wins). Each piece keeps its score and why it was read
    again (p["reread"]: the first reading's words, every reading's score, the one kept); the run its whole score and its re-reads."""
    job["label"] = f"{run['title'][:40]} · Whisper"
    if not hearer.wait(job):
        hearer.error = hearer.error or "Whisper did not finish hearing in time"
    bad = [i for i, r in sorted(hearer.res.items()) if _off(r)]
    rereads = 0
    for i in bad:
        p, first = run["pieces"][i], dict(hearer.res[i])
        target = p.get("f0") if isinstance(p.get("f0"), float) else None
        reads, best, best_k, best_m = [first], first, 0, None
        for k in range(1, READS_MAX):
            if job.get("cancel"):
                raise H["cancelled"]("stopped")
            req = dict(reqs[i], opts=dict(reqs[i]["opts"], seed=reqs[i]["opts"]["seed"] + 5000 * k))
            req.pop("keep", None)
            retry = d / f"piece-{i:03d}.retry{k}.wav"
            req["out"] = str(retry)
            what = (f"{first['werr']} word(s) off ({_why_text(first['why'][:2])})" if first.get("werr")
                    else f"{first['cer'] * 100:.0f} % of its letters off")
            _say(f"{run['id']} · piece {i + 1}: Whisper heard {what}, reading {k + 1} of {READS_MAX} with another seed")
            m = w.ask(req)
            if not m.get("ok"):
                break
            hearer.put(i, retry, p.get("said") or p["text"])
            hearer.wait(job)
            again = dict(hearer.res.get(i) or {})
            if again.get("cer") is None or drifted(target, m.get("f0")):
                reads.append(dict(again, drifted=True) if again.get("cer") is not None else again)
                retry.unlink(missing_ok=True)
                continue
            reads.append(again)
            if _rank(again) < _rank(best):
                if best_k:
                    (d / f"piece-{i:03d}.retry{best_k}.wav").unlink(missing_ok=True)
                best, best_k, best_m = again, k, (m, req["opts"]["seed"])
            else:
                retry.unlink(missing_ok=True)
            if not _off(best):
                break
        if best_k:
            os.replace(_piece_path(d, i), d / f"piece-{i:03d}.first.wav")
            os.replace(d / f"piece-{i:03d}.retry{best_k}.wav", _piece_path(d, i))
            m, seed = best_m
            p.update(seconds=m.get("seconds"), gen_s=round(float(p.get("gen_s") or 0) + float(m.get("gen_s") or 0), 2), seed_used=seed)
        hearer.res[i] = best
        p["reread"] = {"cer_first": first["cer"], "cer_again": reads[1].get("cer") if len(reads) > 1 else None,
                       "kept": "again" if best_k else "first", "kept_read": best_k + 1, "reads": len(reads),
                       "why": first.get("why") or [], "scores": [{"cer": x.get("cer"), "werr": x.get("werr")} for x in reads]}
        rereads += 1
    tot_e = tot_n = 0
    for i, r in hearer.res.items():
        p = run["pieces"][i]
        p["cer"], p["heard"] = r.get("cer"), r.get("heard")
        if r.get("werr") is not None:
            p["werr"], p["why"] = r["werr"], r.get("why") or []
        if r.get("error"):
            p["hear_error"] = r["error"]
        if r.get("cer") is not None:
            tot_e, tot_n = tot_e + r["edits"], tot_n + r["letters"]
    run["cer"] = round(tot_e / tot_n, 4) if tot_n else None
    run["heard"] = sum(1 for r in hearer.res.values() if r.get("cer") is not None)
    run["rereads"] = rereads
    if hearer.error:
        run["hear_error"] = hearer.error
        _say(f"{run['id']} · not heard by Whisper: {hearer.error}")


# ---------------------------------------------------------------- HERESY 2335: the guard of each piece's tail, tones and level
LEVEL_OFF = 6.0                     # a piece's speech this many dB off the run's median is said (a whisper or a shout the text did not ask)


def _tail_pass(d, run, hearer):
    """The plan's guards on every piece (08.11.2026: «высота тона; «ummm» и тоны на хвостах; громкость»), after the ear and its re-reads, on
    each piece as kept (reader_tail.py): a voice or a steady tone after its last word cut where the speech ended, the reading as read kept
    beside it (piece-NNN.tail.wav); a breath left; a steady tone under the words, a silence of a second and more inside, and a piece 6 dB
    off the run's level said, for the take's editor (read that piece again). A guard that could not look says so in the run, never a clean
    piece by silence."""
    try:
        import reader_tail as rt
        lang = run.get("lang") or "ru"
        ends_in_tag = re.compile(r"\[[^\[\]\n]{1,80}\]\W*$")
        cuts = tones = holes = 0
        for i, r in sorted(hearer.res.items()):
            p, path = run["pieces"][i], _piece_path(d, i)
            if r.get("words") is None or not path.is_file():
                continue
            res = rt.check(path, hearer.ref(p.get("said") or p["text"]), r["words"], lambda s: _letters(s, lang),
                           bool(run.get("tags")) and bool(ends_in_tag.search(p["text"])))
            p["db"] = res["db"]
            t = res.get("tail")
            if t:
                p["tail"] = t
                if t["kind"] in ("voiced", "tone") and not t.get("joined"):
                    p["seconds"] = rt.cut(path, t["cut"], d / f"piece-{i:03d}.tail.wav")
                    t["cut_done"] = True
                    cuts += 1
                    _say(f"{run['id']} · piece {i + 1}: " + (f"a tone of {t.get('hz', 0) / 1000:.1f} kHz" if t["kind"] == "tone" else "a voice")
                         + f" after its last word ({t['s']:.1f} s) cut")
            tone = res.get("tone")
            if tone and tone["from"] < (t["cut"] if t and t.get("cut_done") else 1e9) - 0.2:
                p["tone"] = tone
                tones += 1
                _say(f"{run['id']} · piece {i + 1}: a steady tone of {tone['hz'] / 1000:.1f} kHz under its words at {tone['from']:.1f} s: "
                     "read that piece again in the take's editor")
            if res.get("hole") and not re.search(r"\[[^\[\]\n]*pause[^\[\]\n]*\]", p["text"], re.I):   # an engine's own pause asked is no stall
                p["hole"] = res["hole"]
                holes += 1
        dbs = sorted(p["db"] for p in run["pieces"] if p.get("db") is not None)
        if len(dbs) >= 3:
            med = dbs[len(dbs) // 2]
            for p in run["pieces"]:
                if p.get("db") is not None and abs(p["db"] - med) >= LEVEL_OFF:
                    p["level_off"] = round(p["db"] - med, 1)
        run.update(tails=cuts, tones=tones, holes=holes, level_off=sum(1 for p in run["pieces"] if p.get("level_off") is not None))
    except Exception as e:                               # noqa: BLE001  the guard said as not done, the reading stands
        run["tail_error"] = repr(e)[:200]
        _say(f"{run['id']} · the tail guard could not look: {e!r}"[:300])


# ---------------------------------------------------------------- HERESY 2269: a recording into a script
TR_RE = re.compile(r"^tr-\d{8}-\d{6}-[0-9a-f]{4}$")
TR_PAUSE_S = 1.2                    # a pause this long between Whisper's segments starts a new paragraph
SCRIPT_MAX = 400_000
CLEAN_MODES = ("every", "proof")    # HERESY 2376: the Writer's cleanup, every word (texts, Scripture) or as in proofreading (streams)


def transcripts_home():
    return kit() / "reader" / "transcripts"


def transcribe(body, q):
    """The recording kept as it came and heard in its own thread; {id, status}."""
    name = Path(str(q.get("file") or "recording.wav")).name[:160]
    # HERESY 2659 (Viktor 17.11.2026: «Остальные форматы в бездну»): WAV, FLAC, OGG, MP3 or a phone's M4A, AAC, 3GP, AMR by its bytes, up to 200 MB (a video's sound saved as
    # one of them first); its body checked whole as it is kept
    head = upload_guard.inspect(body)
    lang = str(q.get("lang") or "auto").lower()
    lang = "" if lang == "auto" else lang if re.fullmatch(r"[a-z]{2,3}", lang) else ""
    with H["lock"]:
        if sum(1 for k in H["jobs"] if k.startswith("reader:tr-")) >= 3:
            raise ValueError("three recordings are being heard already: the next one when one of them is done")
    tid = "tr-" + time.strftime("%Y%m%d-%H%M%S-") + os.urandom(2).hex()
    d = transcripts_home() / tid
    d.mkdir(parents=True)
    try:
        upload_guard.keep(body, d, "source", head)
    except ValueError:
        shutil.rmtree(d, ignore_errors=True)
        raise
    meta = {"id": tid, "name": name, "lang": lang, "status": "queued", "created": time.time(), "bytes": len(body)}
    _write(d / "meta.json", meta)
    job = {"status": "queued", "started": time.time(), "label": "Transcribe · " + name[:48], "seconds": 0}
    with H["lock"]:
        H["jobs"]["reader:" + tid] = job
    _go(job, _tr_work, (d, meta, job), "reader-" + tid)
    _say(f"{tid} · {name}: queued for Whisper")
    return {"id": tid, "status": "queued"}


def _tr_text(segs):
    """Whisper's segments as paragraphs, a new one at each pause of TR_PAUSE_S or more."""
    paras, cur, end = [], [], None
    for g in segs:
        t = " ".join(str(g.get("text") or "").split())
        if not t:
            continue
        if cur and end is not None and float(g.get("start") or 0) - end >= TR_PAUSE_S:
            paras.append(" ".join(cur))
            cur = []
        cur.append(t)
        end = float(g.get("end") or 0)
    if cur:
        paras.append(" ".join(cur))
    return "\n\n".join(paras)


def _tr_work(d, meta, job):
    key = "reader:" + meta["id"]
    t0 = time.time()
    try:
        src = next(d.glob("source.*"))
        wav = d / "audio16k.wav"
        p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(wav)],
                           capture_output=True, text=True, timeout=7200, encoding="utf-8", errors="replace")
        if p.returncode != 0 or not wav.is_file():
            raise RuntimeError("ffmpeg could not read the recording: " + failwords.cause(p.stderr, "no sound in it", code=p.returncode))
        import soundfile as sf
        dur = float(sf.info(str(wav)).duration)
        if dur < 0.5:
            raise RuntimeError("the recording holds no sound to hear")
        meta["seconds"] = round(dur, 1)
        if not Path(str(H["whisper_dir"])).is_dir():    # HERESY 2955: said at once in plain words, not after a turn waited for nothing
            raise RuntimeError("Whisper large-v3 is not in this Studio yet: Engine → Models and LoRAs fetches it (3.1 GB)")
        with H["whisper_turn"](job) as wt:               # the lab's own Whisper turn: a card when one has room, else the processor
            env, gpu, why = H["whisper_env"](wt.gpu)
            job.update(status="running", since=time.time(), gpu=gpu, expect=round(20 + dur * (0.08 if gpu != "cpu" else 1.0)))
            meta.update(status="running", where="the processor" if gpu == "cpu" else f"GPU {gpu}", note=why)
            _write(d / "meta.json", meta)
            out = d / "whisper.json"
            p = subprocess.run([str(H["whisper_py"]), str(HERE / "whisper_job.py"), str(wav), str(out), meta["lang"], str(H["whisper_dir"])],
                               env=env, capture_output=True, text=True, timeout=max(3600, int(dur * 4)), cwd=str(kit()), encoding="utf-8", errors="replace")
            if p.returncode != 0 or not out.is_file():
                raise RuntimeError("Whisper failed: " + failwords.cause(p.stderr, "no output", code=p.returncode))
        w = _json(out, {})
        if gpu != "cpu" and w.get("device") == "cpu":     # HERESY 3532: the card given could not be used: where it was heard, and why
            meta.update(where="the processor", note="on the CPU: " + str(w.get("why") or "the card could not be used"))
        segs = w.get("segments") or []
        text = _tr_text(segs)
        if not text.strip():
            raise RuntimeError("Whisper heard no words in it")
        jobtable.lands()
        meta.update(status="done", lang=meta["lang"] or str(w.get("language") or ""), took=round(time.time() - t0, 1), segments=len(segs),
                    words=len(text.split()), ended=time.time())
        (d / "transcript.txt").write_text(text, encoding="utf-8")
        _say(f"{meta['id']} · {meta['name']}: heard, {meta['words']} words in {meta['took']:.0f} s on {meta.get('where', '')}")
    except Exception as e:                               # noqa: BLE001  said, the recording kept for another try
        stopped = isinstance(e, H["cancelled"]) or jobtable.gone(job)   # HERESY 3573: ffmpeg or Whisper ended under it is no failure of theirs
        if stopped:
            (d / "whisper.json").unlink(missing_ok=True)
        meta.update(status="stopped" if stopped else "failed", error="" if stopped else str(e)[:400], ended=time.time())
        _say(f"{meta['id']} · {meta['name']}: " + ("stopped" if stopped else f"not heard: {str(e)[:200]}"))
    finally:
        (d / "audio16k.wav").unlink(missing_ok=True)
        _write(d / "meta.json", meta)
        _off_table(key, job, meta.get("status") == "failed")


def _tr_dir(tid):
    if not TR_RE.match(str(tid or "")):
        raise ValueError("no such transcript")
    d = transcripts_home() / tid
    if not (d / "meta.json").is_file():
        raise FileNotFoundError("no such transcript")
    return d


def transcripts():
    out = []
    home = transcripts_home()
    with H["lock"]:
        live = {k[7:]: dict(v) for k, v in H["jobs"].items() if k.startswith("reader:tr-")}
    for d in sorted((x for x in home.iterdir() if x.is_dir() and TR_RE.match(x.name)), reverse=True)[:40] if home.is_dir() else []:
        m = _json(d / "meta.json")
        if not isinstance(m, dict):
            continue
        job = live.get(m.get("id"))
        if job:
            m.update(status=job.get("status"), expect=job.get("expect"), waiting=job.get("waiting"),
                     elapsed=round(time.time() - job["since"], 1) if job.get("since") else None)
        elif m.get("status") in ("queued", "running"):
            m.update(status="failed", error="the lab restarted while Whisper was hearing it")
            _write(d / "meta.json", m)
        m["script"] = (d / "script.txt").is_file()
        out.append({k: m.get(k) for k in ("id", "name", "lang", "status", "created", "seconds", "where", "error", "words", "took", "expect",
                                          "elapsed", "waiting", "script")})
    return {"transcripts": out}


def transcript(tid):
    d = _tr_dir(tid)
    m = _json(d / "meta.json", {})
    w = _json(d / "whisper.json", {}) or {}
    return dict(m, text=(d / "transcript.txt").read_text(encoding="utf-8") if (d / "transcript.txt").is_file() else "",
                script=(d / "script.txt").read_text(encoding="utf-8") if (d / "script.txt").is_file() else "",
                script_mode=(d / "script.mode").read_text(encoding="utf-8").strip() if (d / "script.mode").is_file() else "",
                segments=[{k: g.get(k) for k in ("start", "end", "text")} for g in (w.get("segments") or [])][:20000])


def transcript_script(body):
    """The script the page made from a transcript (the Writer's model cleaned it up), kept beside it; the acute and every letter as sent."""
    d = _tr_dir(body.get("id"))
    script = str(body.get("script") or "")
    if len(script) > SCRIPT_MAX:
        raise ValueError(f"the script: {SCRIPT_MAX} characters at most")
    if script.strip():
        (d / "script.txt").write_text(script, encoding="utf-8")
        mode = str(body.get("mode") or "")               # HERESY 2376: how it was cleaned, every word or as in proofreading, kept beside it
        if mode in CLEAN_MODES:
            (d / "script.mode").write_text(mode, encoding="utf-8")
    else:
        (d / "script.txt").unlink(missing_ok=True)
        (d / "script.mode").unlink(missing_ok=True)
    return {"ok": True}


def transcript_remove(body):
    d = _tr_dir(body.get("id"))
    with H["lock"]:
        if ("reader:" + d.name) in H["jobs"]:
            raise ValueError("Whisper is hearing it now: stop it in the queue first")
    shutil.rmtree(d)
    return {"ok": True}


def _glyphs(text):
    """HERESY 2270: (the text read by the glyph map, {source, rules, hits}); a table with a broken rule is refused, said by its lines."""
    _t, rules, errors, src, _p = rg.load(kit())
    if src == "none":
        raise ValueError("no glyph map on this machine: the room's editor keeps a copy in user/reader/glyphs.map.tsv")
    if errors:
        raise ValueError("the glyph map has broken rules: " + "; ".join(errors[:4]))
    out, hits = rg.apply(rules, text)
    return out, {"source": src, "rules": len(rules), "hits": sum(hits.values())}


def glyphs_get():
    text, rules, errors, src, p = rg.load(kit())
    rel = lambda x: str(x.relative_to(kit())) if x is not None else ""   # noqa: E731
    target = "his" if src == "his" else "user"           # HERESY 2376: a save writes the table it read (his where his is applied)
    return {"text": text, "source": src, "path": rel(p), "his": rel(rg.his_path(kit())), "user": rel(rg.user_path(kit())),
            "rules": len(rules), "errors": errors, "target": rel(rg._target(kit(), target)), "backups": rg.backups(kit(), target)[:20],
            "kept_in": rel(rg.backups_dir(kit()))}


def route_get(path, q):
    """The Reader's later reads (lab.py hands them here)."""
    if path == "/reader/glyphs":
        return glyphs_get()
    if path == "/reader/transcripts":
        return transcripts()
    if path == "/reader/transcript":
        return transcript(q.get("id", ""))
    if path == "/reader/check":                           # HERESY 2434: Whisper's check of a take, running or the last one
        return check_get(q)
    if path == "/reader/design":                          # HERESY 2455: the voice builder's run, its candidates measured
        return rdz.detail(q.get("id", ""))
    if path == "/reader/design-text":
        return {"lang": q.get("lang", ""), "text": rdz.sample_text(q.get("lang", ""))}
    return None


def route_post(path, data, q):
    """The Reader's later writes: (code, answer), or None for a path not its own."""
    if path == "/reader/transcript-script":
        return 200, transcript_script(data)
    if path == "/reader/transcript-remove":
        return 200, transcript_remove(data)
    if path == "/reader/glyphs":                          # HERESY 2270, 2376: the table it read written, the old one kept first
        src = "his" if glyphs_get()["source"] == "his" else "user"
        if q.get("scope"):                               # a test page: the table checked, nothing written (it would change every run here)
            _r, errors = rg.parse(data.get("text"))
            if errors:
                raise ValueError("; ".join(errors[:6]))
            return 200, dict(glyphs_get(), saved=str(rg._target(kit(), src).relative_to(kit())), test=True)
        p, kept = rg.save_to(kit(), data.get("text"), src)
        return 200, dict(glyphs_get(), saved=str(p.relative_to(kit())), kept=kept.name if kept else "")
    if path == "/reader/glyphs-undo":                     # HERESY 2376: the newest kept version back
        src = "his" if glyphs_get()["source"] == "his" else "user"
        if q.get("scope"):
            return 200, dict(glyphs_get(), test=True)
        _p, name = rg.undo(kit(), src)
        return 200, dict(glyphs_get(), restored=name)
    if path == "/reader/glyphs-try":                      # HERESY 2376: a line read by the map in the editor, saved or not
        return 200, rg.trial(data.get("map"), data.get("text"))
    if path == "/reader/glyphs-reset":
        if not q.get("scope"):
            rg.reset(kit())
        return 200, glyphs_get()
    if path == "/reader/fix-gaps":                        # HERESY 2334: the pauses shaped by hand, in place or in a copy
        return 200, fix_gaps(data)
    if path == "/reader/voice-mood":                      # HERESY 3253: a mood's sample of a voice kept or put aside
        return 200, voice_mood(data)
    if path == "/reader/place":                           # HERESY 3073: a run waiting for a card moved where the busy dialog offered
        return 200, place(data)
    if path == "/reader/check":                           # HERESY 2434: a take heard by Whisper afterwards, its audio untouched
        return 202, check(data)
    if path == "/reader/design":                          # HERESY 2455: a voice described in words, its candidates read
        return 202, rdz.start(data)
    if path == "/reader/design-keep":                     # HERESY 2455: one candidate kept as a voice, by name
        return 200, rdz.keep(data)
    return None


# ---------------------------------------------------------------- HERESY 2263: an engine's tiers
def _ram_gb():
    """The machine's memory free for a new reader (MemAvailable), GiB; None when it cannot be read (said so, never taken for none)."""
    import winx
    if not winx.PROC:                                    # HERESY 2930: Windows and macOS, through psutil
        try:
            used, total, _c, _su, _st = winx.meminfo_mb()
            return (total - used) / 1024
        except (ImportError, OSError, ValueError):
            return None
    try:
        with open("/proc/meminfo", encoding="utf-8") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) / 2 ** 20
    except (OSError, ValueError, IndexError):
        pass
    return None


def _fits(t, card):
    """The job card with room for this tier now (a look through the guard: nothing claimed, the Studio's models not asked to go), or None."""
    try:
        c, _free = H["free_gpu"](t["need_mb"], why=f"the Reader · {t['quant']}", only=None if card == "auto" else card, claim=False, unload=False,
                                 held=_held())
        return c
    except RuntimeError:
        return None


def tier_pick(eng, ask, card):
    """Where and in which quant an engine with tiers reads now: {tier, card, wait, reason}. Auto: the card tiers in the order the manifest's
    tier table gives for speed first or quality first (HERESY 2287; without one, the speed quant or the quality one, then Q8_0 with its experts in
    RAM), the first whose card room and memory are free, else the processor in the largest quant the memory holds. A named tier waits for its
    card. ValueError when nothing here can read it."""
    ts = {t["id"]: t for t in eng.get("tiers") or [] if t["ready"]}
    ram = _ram_gb()

    def ram_ok(t):
        return ram is None or ram >= t["ram_gb"]

    cpus = [t for t in ts.values() if t["device"] == "cpu" and ram_ok(t)]
    cpus.sort(key=lambda t: t.get("grade") == "red")    # HERESY 2300: an undesirable quant last, and never Auto's (below)
    mem = "the machine's memory could not be read" if ram is None else f"{ram:.0f} GB of the machine's memory are free"
    named = ts.get(ask) if ask not in TIER_AUTO else None
    if isinstance(card, int) and card >= ARC_BASE:      # HERESY 2426: an Intel card reads in its own tiers, never the processor behind its back
        xs = [t for t in ts.values() if t["device"] == "xpu" and t.get("grade") != "red"]
        if named:
            if named["device"] != "xpu":
                raise ValueError(f"{named['id']} is not a tier for the Intel card; Auto takes " + (", ".join(t["id"] for t in xs) or "none here"))
            xs = [named]
        if not xs:
            raise ValueError(f"{eng['label']} has no tier for the Intel card here: it does not read there, and never on the processor in its place")
        if ask == "auto-quality":
            xs.sort(key=lambda t: -QUANT_RANK.get(t["quant"], 0))
        fit = [t for t in xs if ram_ok(t)]
        if not fit:
            raise ValueError(f"{eng['label']} on the Intel card wants {min(t['ram_gb'] for t in xs):.0f} GB of the machine's memory free "
                             f"for its expert banks; {mem}")
        return {"tier": fit[0], "card": card, "wait": False, "reason": "fits", "ram_gb": ram}
    if card == "cpu" or (named and named["device"] == "cpu"):
        t = named if named and named["device"] == "cpu" and ram_ok(named) else cpus[0] if cpus else None
        if not t:
            least = min([x["ram_gb"] for x in ts.values() if x["device"] == "cpu"] or [0])
            raise ValueError(f"{eng['label']} on the processor wants {least:.0f} GB of the machine's memory free; {mem}")
        return {"tier": t, "card": "cpu", "wait": False, "reason": "cpu-asked", "ram_gb": ram}
    if ask not in TIER_AUTO:
        if not named:
            raise ValueError(f"no tier {ask} of {eng['label']} on this machine (its model file is not here)")
        if not ram_ok(named):
            raise ValueError(f"{named['quant']} wants {named['ram_gb']:.0f} GB of the machine's memory free; {mem}")
        c = _fits(named, card)
        if c is None and named.get("fallback"):        # HERESY 2290: Q8_0 by name, its experts in RAM when the card is shared, the processor last
            for i in named["fallback"]:
                t = ts.get(i)
                if not t or not ram_ok(t) or t.get("grade") == "red":   # HERESY 2300: a fallback is Auto's pick, never an undesirable quant
                    continue
                if t["device"] == "cpu" and card == "auto":
                    return {"tier": t, "card": "cpu", "wait": False, "reason": "no-card", "ram_gb": ram}
                if t["device"] == "cuda" and (c2 := _fits(t, card)) is not None:
                    return {"tier": t, "card": c2, "wait": False, "reason": "shared", "ram_gb": ram}
        return {"tier": named, "card": c, "wait": c is None, "reason": "asked" if c is not None else "wait", "ram_gb": ram}
    order = (eng.get("tier_auto") or {}).get(ask) or (("quality", "speed", "ram") if ask == "auto-quality" else ("speed", "quality", "ram"))
    tried = [ts[i] for i in order if i in ts and ts[i]["device"] == "cuda" and ts[i].get("grade") != "red"]   # HERESY 2300: never a red tier   # HERESY 2287: the manifest's tier table, in its order
    for t in tried:
        if ram_ok(t):
            c = _fits(t, card)
            if c is not None:
                return {"tier": t, "card": c, "wait": False, "reason": "fits", "ram_gb": ram}
    cpus = [t for t in cpus if t.get("grade") != "red"]   # HERESY 2300
    if cpus:                                             # why the processor: a card had room for a tier, the memory did not
        why = "no-ram" if any(not ram_ok(t) and _fits(t, card) is not None for t in tried) else "no-card"
        return {"tier": cpus[0], "card": "cpu", "wait": False, "reason": why, "ram_gb": ram}
    never = _never_card(tried, card)                     # HERESY 3073 (the review): what no wait here can bring, refused at once as before 3073
    if never:
        raise ValueError(f"{eng['label']}: {never}, and the processor wants more memory; {mem}")
    raise NoRoom(f"{eng['label']}: no job card has room for it now and the processor wants more memory; {mem}")


def _ram_total_gb():
    """The machine's memory in all, GiB; None when it cannot be read."""
    import winx
    if not winx.PROC:
        try:
            return winx.meminfo_mb()[1] / 1024
        except (ImportError, OSError, ValueError, IndexError):
            return None
    try:
        with open("/proc/meminfo", encoding="utf-8") as f:
            for line in f:
                if line.startswith("MemTotal:"):
                    return int(line.split()[1]) / 2 ** 20
    except (OSError, ValueError, IndexError):
        pass
    return None


def _never_card(tried, card):
    """HERESY 3073 (the review: Auto's refusal for lack of room waited three hours for what this machine can never give: no CUDA card at all, as on
    Windows or macOS without NVIDIA, or no card tier ready): why no card tier of this engine could ever read here, or None when one could once its
    card frees (a job card, or the card named, as large as the tier's need with the CUDA runtime's share, as wait_card's HERESY 1331 measures, and
    the machine's memory in all as large as its banks). Cards that cannot be read now are not taken for none: None, the run waits as 3073 made it."""
    if not tried:
        return "Auto has no tier of it to try on a card here"
    try:
        s = H["gpus_state"]()
    except Exception:                                    # noqa: BLE001  unread: unknown, never taken for none
        return None
    cs = s.get("cards") if isinstance(s, dict) else None
    if isinstance(cs, dict) and cs.get("error"):         # nvidia-smi said there is no NVIDIA card or driver here
        return "this machine has no NVIDIA card (" + str(cs["error"])[:120] + ")"
    if not isinstance(cs, list):
        return None
    jobs = (s.get("roles") or {}).get("jobs") or []
    lim = {g.get("index"): g.get("limit_mb") for g in s.get("guard") or [] if isinstance(g, dict)} if isinstance(s.get("guard"), list) else {}
    sizes = []
    for c in cs:
        if not isinstance(c, dict) or c.get("total_mb") is None:
            return None                                  # a card whose size is not known: never taken for too small
        if (card == "auto" and (not jobs or c.get("index") in jobs)) or c.get("index") == card:
            sizes.append(min(c["total_mb"], lim[c["index"]]) if lim.get(c.get("index")) else c["total_mb"])
    if not sizes:
        return "no card here is given to the lab's jobs" if card == "auto" else f"no GPU {card} here"
    try:
        import gpu_guard
        spare = gpu_guard.SPARE_MB
    except ImportError:
        spare = 512
    total = _ram_total_gb()
    if any(t["need_mb"] <= max(sizes) - spare and (total is None or t["ram_gb"] <= total) for t in tried):
        return None
    least = min(tried, key=lambda t: t["need_mb"])
    return (f"no card here can take it even when free (its least tier on a card, {least['quant']}, needs {least['need_mb']} MB; the largest card "
            f"holds {max(sizes)} MiB, {spare} of them the CUDA runtime's)" if least["need_mb"] > max(sizes) - spare else
            f"its card tiers want more of the machine's memory in all than it has ({min(t['ram_gb'] for t in tried):.0f} GB for their banks; "
            f"{total:.0f} GB in all)")


class NoRoom(ValueError):
    """HERESY 3073: Auto's refusal for lack of room now (no job card has it, the processor wants more memory than is free): a ValueError, as it was,
    so the preview and every caller still read it; a run waits on it with the busy dialog's offer instead of failing at once."""


def _picks(eng, ask):
    """HERESY 2290: a run whose tier is picked again at its turn: Auto, or a named tier with a fallback (Q8_0: its banks in RAM when the card is shared)."""
    if ask in TIER_AUTO:
        return True
    return any(t["id"] == ask and t.get("fallback") for t in eng.get("tiers") or [])


def _tier_public(t):
    return {k: t.get(k) for k in ("id", "quant", "device", "rtf", "need_mb", "ram_gb", "load_s", "grade")} if t else None


def tier_preview(q):
    """GET /reader/tier: the tier a run of `chars` characters would take now, where, and how long it would read (its load when not kept)."""
    try:
        eng = _engine(str(q.get("engine") or ""))
    except ValueError as e:
        return {"tiers": False, "error": str(e)}
    if not eng["tiers"]:
        return {"tiers": False}
    card = str(q.get("card") or "auto")
    if card not in ("auto", "cpu"):
        try:
            card = int(card)
        except ValueError:
            card = "auto"
    try:
        pick = tier_pick(eng, str(q.get("ask") or "auto-quality"), card)   # HERESY 2435: Q8_0 first
    except ValueError as e:
        return {"tiers": True, "error": str(e)}
    t = pick["tier"]
    try:
        chars = max(0, min(TEXT_MAX, int(q.get("chars") or 0)))
    except ValueError:
        chars = 0
    w = W["w"]
    dev = "cpu" if pick["card"] == "cpu" else "cuda"
    kept = bool(w and w.alive() and w.key[0] == eng["id"] and w.key[1] == dev and w.key[3] == t["id"] and (dev == "cpu" or w.card == pick["card"]))
    speech = chars / SPEECH_CPS
    load = 0.0 if kept else t["load_s"]
    return {"tiers": True, "tier": _tier_public(t), "card": pick["card"], "wait": pick["wait"], "reason": pick["reason"], "kept": kept,
            "ram_gb": round(pick["ram_gb"], 1) if pick["ram_gb"] is not None else None, "speech_s": round(speech, 1),
            "expect_s": round(load + speech * t["rtf"]), "load_s": load}


def _tier_for(run, eng, job=None):
    """The tier this run reads in now (None for an engine without tiers); asked again each time it waits, so a card that filled meanwhile
    gives the next tier down. HERESY 3073: where the busy dialog moved it (job["place"]) when it did."""
    if not eng.get("tiers"):
        return None
    card = _card(run, job)
    return tier_pick(eng, _ask_at(eng, run, card), card)["tier"]


def _card(run, job=None):
    """HERESY 3073: where this run reads: its form's card, or the processor or the Intel card the busy dialog moved it to (job["place"])."""
    return job["place"] if job is not None and job.get("place") is not None else run["card"]


def _ask_at(eng, run, card):
    """HERESY 3073: the tier asked, for the place it reads in: a tier named for another device (Q8_0 by name on a card, moved to the Intel card) gives
    way to quality first there, as the form's own select would (the processor takes its largest quant the memory holds, tier_pick's own rule)."""
    ask = run.get("tier_ask") or "auto-quality"
    named = next((t for t in eng.get("tiers") or [] if t["id"] == ask), None)
    dev = "xpu" if isinstance(card, int) and card >= ARC_BASE else "cpu" if card == "cpu" else "cuda"
    return "auto-quality" if named and dev == "xpu" and named["device"] != "xpu" else ask


# ---------------------------------------------------------------- a run
def _num(body, key, lo, hi, default, kind=float):
    v = body.get(key)
    if v is None or v == "":
        return default
    try:
        v = kind(v)
    except (TypeError, ValueError):
        raise ValueError(f"{key}: a number from {lo} to {hi}")
    if not lo <= v <= hi:
        raise ValueError(f"{key}: a number from {lo} to {hi}")
    return v


def _voice(ref, groups, rows):
    """'' (the engine's own, kept from the first piece), 'v:ID' (a voice), 'g:GROUP' (a group: its centre voice) -> (voice id or '', label)."""
    ref = str(ref or "")
    if not ref:
        return "", "the engine's own voice"
    if ref.startswith("g:"):
        g = next((x for x in groups if x["id"] == ref[2:]), None)
        if not g:
            raise ValueError(f"no timbre group {ref[2:]} here")
        return g["centre"], f"group {g['id']} ({g['centre']})"
    vid = ref[2:] if ref.startswith("v:") else ref
    if not any(r["id"] == vid for r in rows):
        raise ValueError(f"no voice {vid} here")
    return vid, next(r["name"] for r in rows if r["id"] == vid)


def _stalled(wav):
    """HERESY 2700: the seconds of silence inside a piece when more than 4 (reader_tail.stalled), else 0.0; a guard that cannot look never stops a reading."""
    try:
        import reader_tail as rt
        return rt.stalled(wav)
    except Exception:                                # noqa: BLE001
        return 0.0


def said_of(rid, run, p, codes, hist, words):
    """HERESY 2698: what a piece's codes say of it, aloud and on the piece: the engine's frame budget reached (its end may be cut), the prompt
    that left it less room than asked; and its frames, for the window's history. A piece without codes keeps out of the history."""
    try:
        import numpy as np
        with np.load(str(codes)) as z:
            c, meta = np.asarray(z["codes"]), json.loads(str(z["meta"])) if "meta" in z.files else {}
    except (OSError, ValueError, KeyError):
        return
    frames = int(c.shape[1] if c.ndim == 2 and c.shape[0] <= 16 else c.shape[0])
    hist.append((p["i"], words, codes, frames))
    if meta.get("reached_limit"):
        p["limit"] = int(meta.get("max_tokens") or 0)
        run["limits"] = run.get("limits", 0) + 1
        _say(f"{rid} · piece {p['i'] + 1} reached the engine's frame budget ({p['limit']}): its end may be cut; Fix reads it again")
    if meta.get("reduced"):
        p["reduced"] = meta["reduced"]
        _say(f"{rid} · piece {p['i'] + 1}: the window left it less room than asked ({meta['reduced']} frames)")


def bridge_default(body, eng, mode):
    """HERESY 2695: whether a run reads each piece with the one before it (2474). A run that says true or false has it so; else the engine's
    manifest decides ("bridge": "narration": an engine whose narration holds its voice only with the piece before; Higgs v3 had it, by Viktor's
    ear on the long-text blind set of 13.11.2026, until HERESY 3094 took Higgs out), off for every other engine and every dialog."""
    if isinstance(body.get("bridge"), bool):
        return body["bridge"]
    return eng.get("bridge") == "narration" and mode == "narration"


def say(body, design=None, air=False):
    """A run asked for and queued; its thread waits for a card, then its turn, and reads it piece by piece. design (HERESY 2455): the voice
    builder's run, its candidates the speakers, each its own seed, no take in the Library. air (HERESY 3566): the Radio's host speaks: no take, no card
    in the room; whoever asked takes the pieces and wipes the run (radio_dj.py)."""
    mode = body.get("mode") if body.get("mode") in MODES else "narration"
    text = str(body.get("text") or "").strip()
    if not text:
        raise ValueError("write the text to read first")
    if len(text) > TEXT_MAX:
        raise ValueError(f"the text is too long: {TEXT_MAX} characters at most")
    asked = str(body.get("engine") or "")
    eng = _engine(asked)
    retired = asked in RETIRED and eng["id"] != asked     # HERESY 3094: a run that names an engine taken out: Drama 3 reads it, its tags out
    if retired:
        text = re.sub(r"(?m)^[ \t]+|[ \t]+$", "", re.sub(r"[ \t]{2,}", " ", RETIRED_TAG.sub("", text))).strip()
        if not text:
            raise ValueError("write the text to read first")
        body = dict(body, style="" if RETIRED_TAG.search(str(body.get("style") or "")) else body.get("style"))
        _say(retired_say(asked))
    if body.get("greek") in ("polytonic", "monotonic", "h"):   # HERESY 2696: the Greek as written (the default) or monotonic; h a probe's
        eng = dict(eng, el_greek=body["greek"])
    read_text, glyphs = _glyphs(text) if body.get("glyphs") is True else (text, None)    # HERESY 2270: LCV's letters by the map
    split = body.get("split") if body.get("split") in SPLITS else "sentence"
    tags_on = bool(body["tags"]) if isinstance(body.get("tags"), bool) else mode == "dialog"
    carry = body.get("carry") is not False               # HERESY 2439: a paragraph's mood carried to its pieces (false: as before, for an A/B)
    moods = body.get("moods") is not False               # HERESY 3253: a paragraph's [mood:…] heeded (false: taken out, every piece in its voice's own clip)
    # HERESY 2474 (Viktor 12.11.2026: «есть эмоция, но без арки… Пробуй лечить эмоциональную арку… несколькими методами»): two trials, off
    # unless a run asks. bridge: each piece of a narration read with the piece before it as Drama 3's history (its words and its codec
    # codes, kept beside it since 2419), as upstream reads a long text; the first piece is the reference already (the anchor), so it is
    # never sent twice. piece_chars: a narration's pieces gathered up to this many characters (80–1200) instead of the engine's own,
    # where the length probes of 10–11.11 heard Drama 3 hold (1200 characters in one call, CER 4 %)
    bridge = bridge_default(body, eng, mode)            # HERESY 2695: an engine's narration with it when its manifest says so, unless the run says no
    pc = body.get("piece_chars")
    pc = max(80, min(int(pc), 1200)) if isinstance(pc, int) and not isinstance(pc, bool) else None
    scene = body.get("scene") is True and mode == "dialog"   # HERESY 2699: a dialog a scene a pass
    if scene and not eng.get("scene"):
        raise ValueError(f"{eng['label']} reads no scene: a voice a turn")
    win = eng.get("window") if body.get("window") is True or (scene and eng.get("window")) else None   # HERESY 2698: the window mode, asked, of an engine that has one
    if body.get("window") is True and not win:
        raise ValueError(f"{eng['label']} has no window mode")
    if win:
        bridge, pc = False, pc or win["piece_chars"]   # the pieces before are its window's; a narration in whole paragraphs
    peng = dict(eng, max_chars=pc) if pc else eng
    gap = _num(body, "gap", 0.05, 3.0, 0.35)
    turn_gap = _num(body, "turn_gap", 0.05, 3.0, 0.45)
    # HERESY 2947 (Viktor's «голос по абзацам прямо в редакторе», the mockup of 18.11 approved «обеими руками и ногами», its variant A: the text stays
    # clean, a voice chosen beside a paragraph): a narration's voice for each paragraph of the text as sent (stripped), «» as the one above
    par_voices = body.get("par_voices") if mode == "narration" and split != "verse" else None
    if par_voices is not None:
        if not isinstance(par_voices, list) or len(par_voices) > PIECES_MAX or not all(isinstance(x, str) and PAR_VOICE.fullmatch(x) for x in par_voices):
            raise ValueError("par_voices: a list of voices, one a paragraph («», «*», «g:…» or «v:…»)")
        if not any(par_voices):
            par_voices = None
    book, shown = None, SPLIT_RE.split(text)             # HERESY 2344: [split] makes a book, its parts read in one run and landed apart
    said_parts = SPLIT_RE.split(read_text)
    if len(said_parts) > 1:
        if len(said_parts) != len(shown):
            raise ValueError("the glyph map changed a [split]: take it out of the map's rules")
        if len(said_parts) > PARTS_MAX:
            raise ValueError(f"{len(said_parts)} parts: {PARTS_MAX} at most in one book")
        ps, parts, pv_at, pv_cur, held = [], [], 0, "", {}   # 3253b: held, the moods said, carried from part to part as 2947's voices are
        for k, (stext, rtext) in enumerate(zip(shown, said_parts)):
            pv = None
            if par_voices is not None:                   # HERESY 2947: a part's own paragraphs, the voice above it carried into its first
                n = len(re.split(r"\n\s*\n", rtext.strip())) if rtext.strip() else 0
                pv = list(par_voices[pv_at:pv_at + n])
                if pv and not pv[0] and pv_cur:
                    pv[0] = pv_cur
                for x in par_voices[pv_at:pv_at + n]:
                    if x:
                        pv_cur = "" if x == "*" else x
                pv_at += n
            sub = pieces(rtext.strip(), mode, split, peng, tags_on, gap, turn_gap, max(gap, 0.9), carry, pc, pv, moods, held) if rtext.strip() else []
            if not sub:
                continue
            first = len(ps)
            for p in sub:
                p["i"], p["part"] = len(ps), len(parts)
                ps.append(p)
            parts.append({"k": len(parts), "first": first, "last": len(ps) - 1, "title": _part_title(stext, len(parts) + 1), "text": stext.strip()})
        book = {"parts": parts} if len(parts) > 1 else None
        if book is None:
            for p in ps:
                p.pop("part", None)
    else:
        ps = pieces(read_text, mode, split, peng, tags_on, gap, turn_gap, max(gap, 0.9), carry, pc, par_voices, moods)
    if not ps:
        raise ValueError("nothing to read: the text holds only tags or blank lines")
    if len(ps) > PIECES_MAX:
        raise ValueError(f"{len(ps)} pieces: {PIECES_MAX} at most in one run")
    lang = str(body.get("lang") or "auto").lower()
    lang = rs.detect(text) if lang == "auto" else rs._lang(lang)
    style, stress_on = _style(eng, body.get("style")), body.get("stress") is not False
    srep = said_pieces(ps, eng, lang, style, stress_on)
    acutes_off = body.get("acutes_off") is True          # HERESY 2343: a test only: every acute out, the author's too, the engine's own stresses heard
    if acutes_off:
        for p in ps:
            p["said"] = rs.transport(p["said"], "none")
    vs = voices()
    gs = vs["sets"].get(eng.get("voice_set") or "") or vs["groups"]   # HERESY 2456: an engine's own set of voices forms its groups
    voice, label = _voice(body.get("voice"), gs, vs["voices"])
    cast, labels = {"": voice}, {"": label}
    for spk in sorted({p["speaker"] for p in ps if p["speaker"].startswith("\u00b6")}):   # HERESY 2947: a paragraph's own voice
        cast[spk], labels[spk] = _voice(spk[1:], gs, vs["voices"])
    if mode == "dialog":
        asked = body.get("voices") if isinstance(body.get("voices"), dict) else {}
        for spk in sorted({p["speaker"] for p in ps if p["speaker"]}):
            cast[spk], labels[spk] = _voice(asked.get(spk), gs, vs["voices"])
    if scene:                                            # HERESY 2699: after each turn's own words were made ready (stresses, numbers)
        if book:
            raise ValueError("the scene reads a dialog without [split]")
        ps = scenes_of(ps, eng["scene"]["voices"], (win or {}).get("piece_chars") or 1200, style)
    card = body.get("card", "auto")
    if card not in ("auto", "cpu"):
        try:
            card = int(card)
        except (TypeError, ValueError):
            raise ValueError("the card: auto, cpu, or a card's index")
        cs = cards()
        if card >= ARC_BASE:
            if "xpu" not in eng["devices"] or not any(a["index"] == card for a in cs["arc"]):
                raise ValueError(f"{eng['label']} cannot read on that Intel card here")
        elif not any(c["index"] == card for c in cs["cuda"]):
            raise ValueError(f"GPU {card} is not one of the lab's job cards (Engine → GPUs)")
    elif card == "cpu" and "cpu" not in eng["devices"]:
        raise ValueError(f"{eng['label']} does not read on the processor")
    dev = "xpu" if isinstance(card, int) and card >= ARC_BASE else "cpu" if card == "cpu" else "cuda"
    if not eng["ready"].get(dev):
        raise ValueError(f"{eng['label']}: its Python for {dev} is not on this machine")
    tier_ask = str(body.get("tier") or "auto-quality")   # HERESY 2435 (Viktor 12.11.2026: «Q8_0 — дефолт»)
    if eng["tiers"] and tier_ask not in TIER_AUTO and not any(t["id"] == tier_ask and t["ready"] for t in eng["tiers"]):
        raise ValueError(f"no tier {tier_ask} of {eng['label']} on this machine: " + ", ".join(list(TIER_AUTO) + [t["id"] for t in eng["tiers"] if t["ready"]]))
    if eng["tiers"] and dev == "xpu":
        tier_pick(eng, tier_ask, card)                   # HERESY 2426: an Intel card without a tier of its own said now, not at the run's turn
    seed = body.get("seed")
    seed = int(seed) if re.fullmatch(r"\d{1,10}", str(seed if seed is not None else "").strip()) else random.randint(1000, 999999999)
    seed = min(seed, 2 ** 31 - 1 - len(ps))
    # HERESY 2462: a title given is a take's name and keeps the names' rule, refused before the reading; untitled, the Studio names it from the text,
    # kept to the rule; the workspace it lands in is checked now, not after the reading (as api.py, 2284)
    given = " ".join(str(body.get("title") or "").split())
    title = name_rule.check(given, 120) if given else name_rule.cleaned(" ".join(re.sub(r"<\|[^|]*\|>", " ", text).split()[:8]), 80)
    if body.get("workspace"):
        C = H["collection"]
        C.fresh_parts(C.load(H["config_dir"]()), C.ws_name(str(body.get("workspace"))[:200]))
    with H["lock"]:
        going = [k for k in H["jobs"] if k.startswith("reader:")]
    if len(going) >= 4:
        raise ValueError("four runs wait already: the next one when one of them ends")
    rid = time.strftime("%Y%m%d-%H%M%S-") + os.urandom(2).hex()
    d = runs_home() / rid
    d.mkdir(parents=True)
    run = {"id": rid, "status": "queued", "created": time.time(), "title": title, "mode": mode, "split": split, "tags": tags_on,
           "carry": bool(tags_on and carry and mood_inline(eng) is not None),   # HERESY 2439
           "engine": eng["id"], "engine_label": eng["label"], "voices": cast, "voice_labels": labels, "card": card,
           "temperature": _num(body, "temperature", 0.1, 1.5, 0.8), "top_k": _num(body, "top_k", 1, 200, 50, int), "seed": seed,
           "top_p": _num(body, "top_p", 0.1, 1.0, 0.9) if eng.get("top_p") else None,   # HERESY 2912
           "gap": gap, "turn_gap": turn_gap, "text": text, "pieces": ps, "of": len(ps), "done": 0,
           "workspace": str(body.get("workspace") or "")[:200], "no_train": True, "lang": lang, "style": style, "stress": stress_on,
           "stress_report": srep, "tier_ask": tier_ask if eng["tiers"] else None, "acutes_off": acutes_off,
           "hear": body.get("hear") is not False, "lufs_target": LUFS, "glyphs": glyphs,
           "seam": 1,                                   # HERESY 2420: joined with the seam guard
           "ui": NW.lang_of(body.get("ui")),            # HERESY 2860: the page's language, the take's note written in it
           "pauses": sum(1 for p in ps if p.get("pause") is not None) + (1 if ps and ps[0].get("lead_pause") else 0)}   # HERESY 2334
    if bridge or pc:                                     # HERESY 2474: the trials asked, said in the run and its note
        run.update(bridge=bridge, piece_chars=pc)
    if par_voices is not None:                           # HERESY 2947: kept for Reuse, Retake and Regenerate
        run["par_voices"] = par_voices
    if MOOD_TAG.search(read_text):                       # HERESY 3253: the moods the text asked, and whether they were heeded
        run["moods"] = {"on": moods, "asked": dict(collections.Counter(p["mood"] for p in ps if p.get("mood"))), "used": {}, "missing": {}}
        unknown = collections.Counter(w for w in (t.group(1).strip().lower() for t in MOOD_TAG.finditer(read_text)) if w not in MOODS)
        if moods and unknown:                            # 3253b: a tag of a mood the Studio does not know, taken out and said, not read past in silence
            run["moods"]["unknown"] = dict(unknown)
    if win:                                              # HERESY 2698
        run["window"] = win
    if scene:                                            # HERESY 2699
        run["scene"] = eng["scene"]["voices"]
    if book:                                             # HERESY 2344: the book's name and its parts
        run["book"] = dict(book, title=title)
    par = " ".join(str(body.get("parent") or "").split())   # HERESY 2510: a take read again (or reread exactly), a child of its take in the family tree
    if par:
        run["parent_take"], run["parent_what"] = _reader_take(par)[0], " ".join(str(body.get("what") or "read again").split())[:80]
    if re.fullmatch(r"[0-9a-f]{12}", str(body.get("doc") or "")):   # HERESY 2487: the Writer's document it was read from, its takes linked there
        run["doc"], run["doc_scope"] = body["doc"], str(body.get("doc_scope") or "")[:20]
    if design:                                           # HERESY 2455
        run["design"] = design
        rdz.seeds_of(ps, design)
    if air:                                              # HERESY 3566
        run["air"] = True
    _write(d / "run.json", run)
    job = {"status": "queued", "started": time.time(), "label": title[:60], "seconds": 0}
    with H["lock"]:
        H["jobs"]["reader:" + rid] = job
    _go(job, _work, (d, run, job), "reader-" + rid)
    _say(f"{rid} · queued: {len(ps)} pieces, {mode}, {eng['label']}")
    out = {"id": rid, "of": len(ps), "status": "queued", "title": title}   # HERESY 2869: the title an untitled reading got, for its Writer document
    if retired:
        out["note"] = retired_say(asked)                 # HERESY 3094: said to the caller too
    return out


def _style(eng, s):
    """An engine's style before each piece, in its own form: a free-form bracket (Drama 3), or its own tags (an engine with sentence tags)."""
    s = " ".join(str(s or "").split())
    if not s:
        return ""
    st = eng.get("style")
    if not st:
        raise ValueError(f"{eng['label']} takes no style: it has neither a system prompt nor a free-form instruction")
    if len(s) > st["max"]:
        raise ValueError(f"the style: {st['max']} characters at most")
    if st["kind"] == "bracket":
        return "[" + s.strip("[] ").replace("[", "(").replace("]", ")") + "]"
    if eng["tag_re"].sub("", s).strip():
        raise ValueError(f"the style of {eng['label']}: only its own tags, as its palette gives them")
    return s


# HERESY 2375 (Claude's card read 10.11: רוּחַ in a Russian reading came out «руха», the whole line «веруха элохим мрахефет»; the advice «правило в
# самом Чтеце, без транслита» took on his word of 11.11): a furtive patach, the patach under a word's last ח, ע or הּ, is said BEFORE its letter
# (ru-ach, not ru-cha). The engine reads letters in order, so the Narrator writes that vowel where it is said: an alef with the patach before
# the letter, the letter left without it, every other mark kept. Hebrew stays Hebrew (his rule: no transliteration); a text without points
# has no patach to move. The ear compares the text as written (Hearer.ref takes the alef out again).
HE_WORD = re.compile(r"[\u05D0-\u05EA][\u0591-\u05C7\u05D0-\u05EA\u05F0-\u05F4]*")
HE_MARK = re.compile(r"[\u0591-\u05C7]")
PATACH, DAGESH, ALEF = "\u05B7", "\u05BC", "\u05D0"
FURTIVE_BACK = re.compile(ALEF + PATACH + r"(?=(?:[\u05D7\u05E2]|\u05D4)[\u0591-\u05C7]*(?![\u0590-\u05FF]))")


def furtive(text):
    """(the text with each furtive patach said before its letter, how many were moved)."""
    n = [0]

    def one(m):
        w = m.group(0)
        i = len(w)
        while i > 0 and HE_MARK.match(w[i - 1]):
            i -= 1
        if i == 0 or i == len(w):
            return w
        base, marks = w[i - 1], w[i:]
        if PATACH not in marks or not (base in "\u05D7\u05E2" or (base == "\u05D4" and DAGESH in marks)) or i < 2:
            return w
        if any(c in marks for c in "\u05B0\u05B1\u05B2\u05B3\u05B4\u05B5\u05B6\u05B8\u05B9\u05BA\u05BB\u05C7"):
            return w                                     # another vowel on the letter: no furtive patach
        n[0] += 1
        return w[:i - 1] + ALEF + PATACH + base + marks.replace(PATACH, "", 1)
    return HE_WORD.sub(one, text), n[0]


# HERESY 2422 (A14, Viktor 11.11.2026: «санитайзер для `!».`, не агрессивный»): a sentence ending in «!».» or «?».» leaves Drama 3 silent
# after it; the period after a closing quote that follows !, ? or … goes, and nothing else in the text is touched
SANE_END = re.compile(r"([!?…])([»”\"’)\]]+)\.(?=\s|$)")


def sane_ends(text):
    """The text with each «!».», «?».» and «…».» ending's last period taken out (HERESY 2422)."""
    return SANE_END.sub(r"\1\2", text)


def said(text, eng, lang, style, stress_on, user=None):
    """(what the engine reads: the stresses put in and given as it takes them, the style in front; the stress report or None)."""
    rep = None
    text, _moved = furtive(text)                         # HERESY 2375
    text = sane_ends(text)                               # HERESY 2422
    if lang == "el":                                     # HERESY 2696: as written, only the iota subscript out (Viktor's rule); 2460's
        how_el = eng.get("el_greek") or ("monotonic" if eng.get("el_monotonic") else "polytonic")   # monotonic when asked
        text, _poly = rs.el_monotonic(text) if how_el == "monotonic" else rs.el_polytonic(text, breath_h=how_el == "h")
    text, nrep = rn.expand(text, lang, eng["tag_re"], _known(lang))   # HERESY 2397: «на 6650 часах» in words, in its case
    how = (eng.get("stress_lang") or {}).get(lang) or eng["stress"]   # HERESY 2398: the mark as the engine heeds it in this language
    if stress_on:
        text, rep = rs.stress(text, lang, how, eng["tag_re"], user)
        rep["numbers"] = nrep["numbers"]
    else:
        text = rs.transport(text, how)
    return ((style + " ") if style else "") + text, rep


def _known(lang):
    """HERESY 2397: whether a word form is in the language's index (the gender of a Ukrainian plural after 2–4), or None without one."""
    if lang == "uk" and (rs.UK["con"] is not None or rs.uk_ready()):
        return lambda w: bool(rs.uk_forms(w))
    return None


def said_pieces(ps, eng, lang, style, stress_on):
    user, total = rs.user_dict(lang), None
    for p in ps:
        p["said"], rep = said(p["text"], eng, lang, style, stress_on, user)
        p["v"] = 0
        if rep:
            total = rs.merge(total, rep)
    return total


def stress_preview(body):
    """The text as the engine would read it, its marks shown as acutes, and what the pass found (his marks, the dictionary's, the homographs)."""
    text = str(body.get("text") or "")[:TEXT_MAX]
    lang = str(body.get("lang") or "auto").lower()
    lang = rs.detect(text) if lang == "auto" else rs._lang(lang)
    try:
        skip = _engine(str(body.get("engine") or ""))["tag_re"]
    except ValueError:
        skip = None
    glyphs = None
    if body.get("glyphs") is True:
        text, glyphs = _glyphs(text)
    text, moved = furtive(text)                          # HERESY 2375: Check shows the furtive patach where it is said
    text, nrep = rn.expand(text, lang, skip, _known(lang))   # HERESY 2397: Check shows the numbers as they will be said
    # HERESY 2637b: the Musician's lyrics ask "user": false: the base dictionaries alone, never the Narrator's own word list
    out, rep = rs.stress(text, lang, "acute", skip, user={} if body.get("user") is False else None)
    return dict(rep, text=out, glyphs=glyphs, furtive=moved, numbers=nrep["numbers"], numbers_said=nrep["said"])


def _place(run, job, eng, tier=None, chars=0):
    """Waits for where it reads: (device, card). Auto and a named CUDA card through the guard; an Intel card and the processor at once. A tier
    picked by the room free now (HERESY 2263) does not wait: it fitted a moment ago, and the turn asks the guard again. HERESY 3073: a run moved
    by the busy dialog while it waited returns None (the caller picks its tier again, for the new place)."""
    card, need, what = _card(run, job), (tier or {}).get("need_mb") or eng["need_mb"], f"the Reader · {run['id']}"
    if card == "cpu" or (tier and tier["device"] == "cpu"):
        return "cpu", None
    if isinstance(card, int) and card >= ARC_BASE:
        return "xpu", card
    if card == "auto":
        if not (tier and _picks(eng, run.get("tier_ask"))):
            H["wait_card"](job, need, what, held=_held, offer=lambda e: busy_offer(run, job, eng, need, e.holders, chars),
                           until=lambda: job.get("place") is not None)
            if job.get("place") is not None:
                return None
        return "cuda", None
    t0, said = time.time(), False
    while True:
        if job.get("cancel"):
            raise H["cancelled"]("taken off the queue")
        if job.get("place") is not None:                 # HERESY 3073: moved by the dialog to the processor or the Intel card
            job.pop("busy", None)
            return None
        try:
            H["free_gpu"](need, why=what, only=card, claim=False, held=_held())
            job.pop("busy", None)
            return "cuda", card
        except RuntimeError as e:
            if time.time() - t0 > WAIT_S:
                raise RuntimeError(f"GPU {card} did not come free in {WAIT_S // 3600} hours: {e}")
            job["waiting"] = str(e)
            if getattr(e, "holders", None) is not None:   # HERESY 3020 (the review): who holds the card; 3073: and the Reader's other tiers that can take it
                job["busy"] = busy_offer(run, job, eng, need, e.holders, chars)
            if not said:
                _say(f"{run['id']} · waits for GPU {card}: {e}")
                said = True
            time.sleep(PLACE_LOOK_S)


# HERESY 3073 (the busy dialog offered a Reader run waiting for a card only Wait or Cancel, though the Reader's own form already picks the processor,
# the Arc or a card before a run): the run's offer names the Reader's other tiers that can take it now, each with this machine's own measure of it,
# and POST /reader/place moves the waiting run there. The Arc only as the Reader's Arc tier goes since the review (_arc_wait, _arc_claim: the
# Studio's song on it finished first, the Arc's one door taken, the writer and the Studio's models out of the card and seen out, a song that comes
# meanwhile given the card back at once), never beside another of ours.
PLACE_LOOK_S = 10                   # how often a run waiting for a card asks again
PACE_S = 600                        # this machine's past readings read again after ten minutes
_PACES = {"at": 0.0, "v": None, "load": {}}


def _median(xs):
    xs = sorted(xs)
    if not xs:
        return None
    k = len(xs) // 2
    return xs[k] if len(xs) % 2 else (xs[k - 1] + xs[k]) / 2


def paces():
    """This machine's past readings, from their runs: {(engine, device, quant, heard): [seconds of reading a character]}; device cuda, xpu or cpu
    by where each read, quant its tier's ("" for an engine without tiers), heard whether Whisper heard it (its pass is part of the time)."""
    now = time.time()
    if _PACES["v"] is not None and now - _PACES["at"] < PACE_S:
        return _PACES["v"]
    v, load = {}, {}
    home = runs_home()
    for f in home.glob("*/run.json") if home.is_dir() else []:
        r = _json(f)
        if not isinstance(r, dict) or r.get("status") != "done" or r.get("design"):
            continue
        where = str(r.get("where") or "")
        dev = "cpu" if where == "the processor" else "xpu" if where == "the Intel card" else "cuda" if where.startswith("GPU ") else ""
        chars = sum(len(str(x.get("plain") or "")) for x in r.get("pieces") or [] if isinstance(x, dict))
        try:
            took, loaded = float(r.get("read_s") or 0), float(r.get("load_s") or 0)
        except (TypeError, ValueError):
            continue
        if not dev or chars <= 0 or took <= 0:
            continue
        quant = str((r.get("tier") or {}).get("quant") or "")
        v.setdefault((str(r.get("engine") or ""), dev, quant, r.get("hear") is not False), []).append(took / chars)
        if loaded > 0:                                   # HERESY 3073 (the review): its worker's load as measured (runs since the review keep it)
            load.setdefault((str(r.get("engine") or ""), dev, quant), []).append(loaded)
    _PACES.update(at=now, v=v, load=load)
    return v


def estimate(eng, dev, tier, chars, heard):
    """How long this run would read there, from this machine's own past readings of the same engine, in the same quant and with the same ear:
    {seconds, runs, load_s} (and slower: how many times a card's own readings of this engine in that quant), {} when none was measured here, never a
    guess. HERESY 3073 (the review): a reading's time is measured from its loaded worker, and the processor and the Intel card keep none between
    runs, so the load is added: the median of its measured loads there (runs since the review keep it), else the tier's own load_s from its
    manifest; slower compares the same quant on a card, never one quant against another's."""
    pc = paces()
    quant = (tier or {}).get("quant") or ""
    rates = pc.get((eng["id"], dev, quant, heard)) or []
    if not rates or chars <= 0:
        return {}
    rate = _median(rates)
    load = _median(_PACES.get("load", {}).get((eng["id"], dev, quant)) or [])
    if load is None:
        load = float((tier or {}).get("load_s") or 0)
    out = {"seconds": max(1, round(rate * chars + load)), "runs": len(rates), "load_s": round(load)}
    card = _median([x for (e, d, q, h), xs in pc.items() if e == eng["id"] and d == "cuda" and q == quant and h == heard for x in xs])
    if dev != "cuda" and card:
        out["slower"] = round(rate / card, 1)
    return out


def busy_offer(run, job, eng, need, holders, chars=0):
    """The busy dialog's offer for a Reader run waiting for a card: who holds the cards, the Reader's other tiers that can take it now (the processor
    where its engine reads there and the memory holds a tier; the Intel card where it reads there, as its Arc tier goes), a wait, Cancel; "move"
    is where the page sends the choice (POST /reader/place)."""
    choices, at = [], _card(run, job)
    heard = run.get("hear") is not False
    ready = {d: ok for d, ok in (eng.get("ready") or {}).items()} if not eng.get("missing") else {}
    if at != "cpu" and "cpu" in eng.get("devices", ()) and ready.get("cpu"):
        try:
            t = tier_pick(eng, _ask_at(eng, run, "cpu"), "cpu")["tier"] if eng.get("tiers") else None
            choices.append(dict(estimate(eng, "cpu", t, chars, heard), way="cpu", quant=(t or {}).get("quant") or ""))
        except ValueError:                               # its memory cannot hold a tier now: the processor not offered
            pass
    if "xpu" in eng.get("devices", ()) and ready.get("xpu") and not (isinstance(at, int) and at >= ARC_BASE):
        for a in cards()["arc"][:1]:
            try:
                t = tier_pick(eng, _ask_at(eng, run, a["index"]), a["index"])["tier"] if eng.get("tiers") else None
            except ValueError:                           # no tier for the Intel card here, or too little memory for its banks
                continue
            choices.append(dict(estimate(eng, "xpu", t, chars, heard), way="arc", card=a["index"], studio=bool(a.get("studio")),
                                quant=(t or {}).get("quant") or ""))
    choices.append({"way": "wait"})
    return {"kind": "reader", "need": need, "holders": holders, "choices": choices, "move": "/reader/place"}


def _room_wait(run, job, eng, e, chars):
    """HERESY 3073: Auto refused for lack of room now (NoRoom: no job card has it, the processor wants more memory): the run waits, asking again every
    PLACE_LOOK_S, with the dialog's offer (the Intel card where it reads there, a wait), until a tier fits, the dialog moves it, or it is taken off."""
    import cards_busy
    need = min([t["need_mb"] for t in eng.get("tiers") or [] if t["device"] == "cuda" and t["ready"]] or [eng["need_mb"]])
    t0, said = time.time(), False
    while True:
        if job.get("cancel"):
            raise H["cancelled"]("taken off the queue")
        if job.get("place") is not None:
            job.pop("busy", None)
            return
        try:
            tier_pick(eng, _ask_at(eng, run, _card(run, job)), _card(run, job))
            job.pop("busy", None)
            return
        except NoRoom as x:
            e = x
        if time.time() - t0 > WAIT_S:
            raise RuntimeError(f"nothing came free in {WAIT_S // 3600} hours: {e}")
        job["waiting"] = str(e)
        job["busy"] = busy_offer(run, job, eng, need, cards_busy.holders(), chars)
        if not said:
            _say(f"{run['id']} · waits: {e}")
            said = True
        time.sleep(PLACE_LOOK_S)


def place(body):
    """POST /reader/place {key, way: cpu|arc}: a reading (or a piece read again) waiting for a card moved where the busy dialog offered it; refused
    when it no longer waits or that way is not offered now."""
    key, way = str(body.get("key") or ""), str(body.get("way") or "")
    if not key.startswith("reader:") or way not in ("cpu", "arc"):
        raise ValueError("a reading's key and a way: cpu or arc")
    with H["lock"]:
        job = H["jobs"].get(key)
        if not job or job.get("status") != "queued":
            raise ValueError("this reading no longer waits for a card")
        c = next((c for c in (job.get("busy") or {}).get("choices") or [] if c.get("way") == way), None)
        if c is None:
            raise ValueError(("the processor" if way == "cpu" else "the Intel card") + " is not offered for this reading now")
        job["place"] = "cpu" if way == "cpu" else int(c["card"])
        job.pop("busy", None)
    _say(f"{key[7:]} · moved to " + ("the processor" if way == "cpu" else "the Intel card") + " while it waited for a card")
    return {"ok": True, "key": key, "place": job["place"]}


def _unplace(rid, run, job, e):
    """HERESY 3073 (the review): a reading the dialog moved whose new place no longer holds a tier of it at its turn (the memory changed since the
    offer, asked again every PLACE_LOOK_S): back to waiting for its own card, as it did before the move, said; False when it was not moved (the
    refusal is the reading's own)."""
    if job.get("place") is None:
        return False
    was = job.pop("place")
    run.pop("placed", None)
    _say(f"{rid} · {'the processor' if was == 'cpu' else 'the Intel card'} cannot take it now ({e}): it waits for its card again")
    return True


def _studio_on(card):
    try:
        return H["studio_now"]() == card
    except Exception:                                    # noqa: BLE001
        return False


def _studio_busy():
    import urllib.request
    try:
        with urllib.request.urlopen(H["engine_url"] + "/hardware", timeout=5) as _resp:   # HERESY 3469: its socket closed on every path
            return bool(json.load(_resp).get("busy"))
    except (OSError, ValueError):
        return False


# HERESY 3073 (the review, 27.11.2026: «the claim 'never a second process on the Arc' is false»): the Reader's worker on the Intel card took no lock,
# nothing stopped the Studio's next song from loading its models onto the card while it read (19.11: a second engine beside a render, «oops xe», the
# card dead until a power cycle), and the result of the engine's unload was not read. Now a reading goes to the Intel card through the Arc's one
# door, as the Studio's writer does (2463): it waits for the card outside the lab's heavy turn (_arc_wait: the Studio's song there done, the Arc's
# watchdog quiet), then in its turn (_arc_claim) the writer leaves the card, the Arc's lock (ARC_LOCK, the one the writer, our probes and the
# nightly songs take) is taken, the Studio's idle models are let go and the engine is SEEN idle with less than 256 MB held, or it goes back to
# waiting; while it holds the card a watch looks every ARC_WATCH_S at the Studio's engine and the watchdog, and the page's Generate asks first
# (POST /lab/llm/yield): a song gets the card back at once (yield_arc: its worker ended, the lock let go), and the reading waits for the song to end
# and reads again from its start. A song sent to the engine by neither door is seen within ARC_WATCH_S, as the writer's watch sees it.
ARC = {"hold": None}                # the reading on the Intel card now: {"fd", "card", "rid", "job", "why"}
ARC_T = threading.Lock()
ARC_WATCH_S = 2                     # how often a reading on the Intel card looks at the Studio's engine (the writer's watch, 2463)
ARC_HANDBACK_S = 1.5                # the driver hands the card's memory back after the worker ends (as engine_unload waits)
ARC_ENGINE_MB = 256                 # the Studio's engine holding less than this on its card holds no models (engine_unload's own line)


class ArcGave(RuntimeError):
    """HERESY 3073 (the review): the Intel card was given to a song (or the watchdog) before this reading's worker started."""


def _arc_lock_path():
    import winx
    return H.get("arc_lock") or os.path.join(winx.TMP, "claude-arc.lock")


def _studio_hw():
    """The Studio's engine's /hardware ({busy, loaded_bytes, …}), None when it does not answer."""
    import urllib.request
    try:
        with urllib.request.urlopen(H["engine_url"] + "/hardware", timeout=5) as r:
            v = json.load(r)
        return v if isinstance(v, dict) else None
    except (OSError, ValueError):
        return None


def _arc_why(card):
    """Why the Intel card is not a reading's to take now, looked at without its lock (a reading waits for these outside the heavy turn), or None."""
    if H.get("arc_resetting"):
        try:
            if H["arc_resetting"]():
                return "the Arc's watchdog is resetting the card"
        except Exception:                                # noqa: BLE001  its flag unread: the claim and the watch look again
            pass
    if _studio_on(card) and _studio_busy():
        return "the Studio sings on it"
    return None


def _arc_wait(rid, job, card, gave=None):
    """A reading going to the Intel card waits for it outside the lab's heavy turn (the other jobs go on meanwhile), its job queued with why, said
    once a reason; gave: why its last try or its last reading there did not keep the card (one look waited first). Off the queue, it stops; after
    WAIT_S it fails, saying why."""
    t0, said, why = time.time(), None, gave
    while True:
        if job.get("cancel"):
            raise H["cancelled"]("taken off the queue")
        if why is None:
            why = _arc_why(card)
            if why is None:
                return
        if time.time() - t0 > WAIT_S:
            raise RuntimeError(f"the Intel card did not come free in {WAIT_S // 3600} hours: {why}")
        job["status"], job["waiting"] = "queued", "waits for the Intel card: " + why
        if why != said:
            _say(f"{rid} · waits for the Intel card: {why}")
            said = why
        time.sleep(PLACE_LOOK_S)
        why = None


def _arc_claim(rid, job, card):
    """In the reading's heavy turn: the Intel card made its own, or why not. The Studio's writer leaves the card first (2463), the Arc's lock is
    taken (held until _arc_let_go), and where the Studio's engine is on that card its idle models are let go and the engine is seen idle with less
    than ARC_ENGINE_MB held (engine_unload's result is not taken on trust: a song may have come between its looks); then the watch starts.
    Returns the hold (a dict) or a str why not (the lock let go again)."""
    from winx import fcntl
    why = _arc_why(card)
    if why:
        return why
    if H.get("yield_writer"):
        H["yield_writer"]("a reading of the Narrator")
    path = _arc_lock_path()
    try:
        fd = open(path, "a", encoding="utf-8")
    except OSError as e:
        return f"its lock {path} cannot be opened ({e})"
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fd.close()
        return "another job of the Studio is on it (its lock " + path + ")"
    try:                                       # HERESY 3469: a throw below let go of the lock and its file, never left holding them
        busy = _studio_on(card)
        if busy:
            H["unload_engine"]("a reading of the Narrator")
            hw = _studio_hw()
    except BaseException:
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            fd.close()
        raise
    if busy:
        why = None if hw is None else "the Studio sings on it" if hw.get("busy") else \
            (f"the Studio's engine still holds {int(hw.get('loaded_bytes') or 0) / 2 ** 30:.1f} GB of it"
             if (hw.get("loaded_bytes") or 0) >= ARC_ENGINE_MB * 2 ** 20 else None)
        if hw is None:
            _say(f"{rid} · the Studio's engine does not answer on its card: nothing of it is taken to be there")
        if why:
            fcntl.flock(fd, fcntl.LOCK_UN)
            fd.close()
            return why
    h = {"fd": fd, "card": card, "rid": rid, "job": job, "why": None}
    with ARC_T:
        ARC["hold"] = h
    threading.Thread(target=_arc_watch, args=(h,), daemon=True, name="reader-arc-watch").start()
    return h


def _arc_let_go(h):
    """The hold's lock let go (once; the watch ends with it)."""
    if h is None:
        return
    with ARC_T:
        if ARC["hold"] is h:
            ARC["hold"] = None
        fd, h["fd"] = h.get("fd"), None
    if fd is not None:
        from winx import fcntl
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
            fd.close()
        except (OSError, ValueError):
            pass


def _arc_watch(h):
    """While a reading holds the Intel card: every ARC_WATCH_S the Arc's watchdog and the Studio's engine on that card; the first that comes, the
    card is given back (yield_arc)."""
    while ARC["hold"] is h:
        time.sleep(ARC_WATCH_S)
        if ARC["hold"] is not h:
            return
        try:
            if H.get("arc_resetting") and H["arc_resetting"]():
                yield_arc("the Arc's watchdog", studio=False)
                return
        except Exception:                                # noqa: BLE001
            pass
        if _studio_on(h["card"]) and _studio_busy():
            yield_arc("the Studio's song")
            return


def yield_arc(why, studio=True):
    """The reading on the Intel card gives it back now: its worker (and what it started) ended, the Arc's lock let go, the driver given its moment;
    the run waits to read again. studio: only where the Studio's engine is on that card (a song on a CUDA card needs nothing of the Arc). The page's
    Generate asks it through POST /lab/llm/yield before a song, the Section editor before its step, the watch when a song or the watchdog comes.
    True when a reading was there."""
    h = ARC["hold"]
    if h is None or (studio and not _studio_on(h["card"])):
        return False
    with ARC_T:
        if ARC["hold"] is not h or h.get("why"):
            return False
        h["why"] = why
    with W_LOCK:                                         # a worker that started is ended; one that has not will not start (_worker's gate)
        w = W["w"] if W["w"] is not None and W["w"].device == "xpu" else None
        if w is not None:
            try:
                winx.kill_group(w.p.pid, 9)              # its own session: the worker and the engine's server it started, nothing else
            except OSError:
                pass
    if w is not None:
        try:
            w.p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            pass
    _arc_let_go(h)
    _say(f"{h['rid']} · gave the Intel card to {why}")
    time.sleep(ARC_HANDBACK_S)
    return True


# HERESY 3101 (PLAN «Чтение на Арке продолжает с последнего куска, когда песня забирала карту», Viktor's «да» of 27.11.2026): a reading that gave the
# Intel card to a song read again from its first piece (3073's review). Now each piece the reading finished on the card is marked as it ends (_mark:
# its file whole by its own header against the seconds its worker said, the sha1 of its sound and of its codes, the piece and what the run and the
# loop held after it); when the card comes back the reading goes on from the first piece not finished (_resume_at): the pieces before it kept byte
# for byte if their files are still what was marked (a piece the ear's pass had swapped for a re-read put back as it was read, the re-reads'
# leftovers taken away), the run, the anchors, the bridge and the window's history set as an unbroken reading had them there, the anchor given to the
# new worker from the anchor piece's own sound and words (the worker that held it ended with the card), the pieces kept handed to the ear first; the
# piece the song cut, and every one after it, read again. The place (device, card, tier), a voice's clip, words or pitch, or the text and settings
# changed since: it reads again from its start, saying why (resume_refused). The run says kept_pieces, read_again_pieces and resumed_from.
RESUME_RUN_KEYS = ("anchors", "stalls", "bridge_missing", "limits", "moods")   # what the reading loop writes on the run as it reads (HERESY 3253: moods)
RESUME_SETTINGS = ("engine", "mode", "lang", "tags", "carry", "style", "temperature", "top_k", "top_p", "seed", "bridge", "window", "scene", "hear",
                   "voices", "design", "piece_chars")


def _file_print(path):
    """A file's sha1 and size ("sha1:size"), None when it is not there or cannot be read."""
    import hashlib
    try:
        b = Path(path).read_bytes()
    except OSError:
        return None
    return hashlib.sha1(b).hexdigest() + ":" + str(len(b))


def _piece_print(d, i, wav=None):
    """A piece as read: its sound's print and its codes' print (None where the engine keeps none)."""
    return {"wav": _file_print(wav or _piece_path(d, i)), "codes": _file_print(d / f"piece-{i:03d}.codes.npz")}


def _resume_sig(run, dev, card, tier, vs):
    """What a reading's pieces were read with: its place (device, card, tier), its cast voices (their clip's sha1, words, pitch), its text and settings."""
    import hashlib
    voices = {}
    for v in sorted({x for x in (run.get("voices") or {}).values() if x}):
        row = vs.get(v) or {}
        voices[v] = [(_file_print(voices_home() / (v + ".wav")) or "").split(":")[0] or None, row.get("text"), row.get("f0")]
        if row.get("moods"):                             # HERESY 3253: its mood samples too
            voices[v].append({m: [(_file_print(_mood_path(v, m)) or "").split(":")[0] or None, x.get("text")] for m, x in sorted(row["moods"].items())})
    said = [[p.get("i"), p.get("speaker"), p.get("speakers"), p.get("text"), p.get("said"), p.get("plain"), p.get("seed")] + ([p["mood"]] if p.get("mood") else [])
            for p in run["pieces"]]
    sets = json.dumps([{k: run.get(k) for k in RESUME_SETTINGS}, said], sort_keys=True, ensure_ascii=False, default=str)
    return {"place": [dev, card, (tier or {}).get("id")], "voices": voices, "text": hashlib.sha1(sets.encode("utf-8")).hexdigest()}


def _resume_differs(old, new):
    """Why a reading's kept pieces cannot be joined to what it reads now, or None."""
    if not old or not new:
        return "what its pieces were read with is not known"
    if old["place"] != new["place"]:
        name = lambda p: (f"GPU {p[1]}" if p[0] == "cuda" else "the Intel card" if p[0] == "xpu" else "the processor") + (f" in {p[2]}" if p[2] else "")
        return f"its pieces were read on {name(old['place'])}, it reads on {name(new['place'])} now"
    if old["voices"] != new["voices"]:
        return "a voice changed since its pieces were read: " + ", ".join(v for v in sorted(set(old["voices"]) | set(new["voices"]))
                                                                         if old["voices"].get(v) != new["voices"].get(v))
    if old["text"] != new["text"]:
        return "its text or settings changed since its pieces were read"
    return None


def _mark(d, p, run, m, req, anchors, last, hist, drifts, gen, said_s, t):
    """A piece the reading finished on the Intel card, marked: None when its file is not whole (its header's length is not the seconds its
    worker said), so a reading that gives the card back reads it again."""
    path = _piece_path(d, p["i"])
    try:
        import soundfile as sf
        info = sf.info(str(path))
        whole = info.frames > 0 and abs(info.frames / float(info.samplerate) - float(m.get("seconds") or 0)) < 0.0015
    except Exception:                                    # noqa: BLE001  unreadable: not whole
        whole = False
    if not whole:
        return None
    return {"print": _piece_print(d, p["i"]), "p": json.loads(json.dumps(p)), "req": req, "t": t, "drifts": drifts, "gen": gen, "said_s": said_s,
            "run": {k: json.loads(json.dumps(run[k])) for k in RESUME_RUN_KEYS if k in run}, "anchors": dict(anchors), "last": dict(last),
            "hist": {s: len(v) for s, v in hist.items()}}


def _kept_prefix(d, marks, of):
    """How many pieces from the first are still as they were read (their marks' prints), each piece the ear's pass had swapped for a re-read put
    back as read (piece-NNN.first.wav); every re-read's leftovers taken away (a reading before its ear's pass has none), so the pass runs again on
    the pieces as read, as in an unbroken reading. Returns (the count, why the first piece not kept is not, or None)."""
    k, why = 0, None
    for i in range(of):
        mk = marks.get(i)
        if mk is None:
            why = None if i == 0 else f"piece {i + 1} was not finished when the card went"
            break
        first = d / f"piece-{i:03d}.first.wav"
        if _piece_print(d, i) != mk["print"] and first.is_file() and _piece_print(d, i, first) == mk["print"]:
            os.replace(first, _piece_path(d, i))
        if _piece_print(d, i) != mk["print"]:
            why = f"piece {i + 1} is not as it was read"
            break
        k += 1
    for f in list(d.glob("piece-*.retry*")) + list(d.glob("piece-*.first.wav")):
        f.unlink(missing_ok=True)
    return k, why


def _anchor_ref(ref, src):
    """A bare anchor reference ({"key": akey}) given its piece's sound and words, so a new worker makes it as the worker that held it had."""
    if isinstance(ref, dict) and set(ref) == {"key"} and ref["key"] in src:
        return dict(ref, **src[ref["key"]])
    return ref


def _resume_at(d, run, resume, sig, hearer):
    """The reading going on after it gave the Intel card back: the pieces kept and the run as an unbroken reading had them there, said.
    Returns {"start", "marks", "anchors" (akey → its piece's sound and words), "why" (why it starts over, or None)}."""
    rid, of = run["id"], run["of"]
    why = _resume_differs(resume.get("sig"), sig)
    start, cut = (0, None) if why else _kept_prefix(d, resume.get("marks") or {}, of)
    marks, src = {}, {}
    if why:
        for f in list(d.glob("piece-*.retry*")) + list(d.glob("piece-*.first.wav")):
            f.unlink(missing_ok=True)
        run["resume_refused"] = why
        _say(f"{rid} · reads again from its start: {why}")
    if start:
        ms = resume["marks"]
        for i in range(start):
            run["pieces"][i] = json.loads(json.dumps(ms[i]["p"]))
        for k in RESUME_RUN_KEYS:
            if k in ms[start - 1]["run"]:
                run[k] = json.loads(json.dumps(ms[start - 1]["run"][k]))
            else:
                run.pop(k, None)
        for spk, i in (run.get("anchors") or {}).items():
            if isinstance(i, int) and i < start:
                p = run["pieces"][i]
                src[f"anchor:{rid}:{spk}"] = {"wav": str(_piece_path(d, i)), "text": str(p.get("plain") or p.get("said") or p.get("text") or "")}
        for i in range(start):
            marks[i] = dict(ms[i], req=dict(ms[i]["req"], ref=_anchor_ref(ms[i]["req"].get("ref"), src)))
            p = run["pieces"][i]
            if hearer:
                hearer.put(i, _piece_path(d, i), p["plain"] if p.get("speakers") else (p.get("said") or p["text"]))
    run["done"] = start
    run.update(kept_pieces=start, read_again_pieces=of - start)
    if 0 < start < of:
        run["resumed_from"] = start + 1
    else:
        run.pop("resumed_from", None)
    if not why:
        _say(f"{rid} · " + (f"keeps the {start} of {of} pieces read whole" + (f" and reads on from piece {start + 1}" if start < of else ", its ear's pass again")
                            if start else "nothing of it was read whole when the card went: it reads from its start") + (f" ({cut})" if cut and start else ""))
    return {"start": start, "marks": marks, "anchors": src, "why": why}


def _trim(x, sr, lead=False):
    """The reading without its silence at the edges; with lead=True also the samples cut before it (HERESY 2295: a heard word's time in the take)."""
    import numpy as np
    hop = max(1, int(sr * 0.01))
    n = len(x) // hop
    a, b = 0, len(x)
    if n >= 3:
        db = 20 * np.log10(np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12))
        on = np.where(db > max(-50.0, db.max() - 40.0))[0]
        if len(on):
            pad = int(sr * 0.04)
            a, b = max(0, on[0] * hop - pad), min(len(x), (on[-1] + 1) * hop + pad)
    y = x[a:b] if (a, b) != (0, len(x)) else x
    return (y, a) if lead else y


def _active_db(x, sr):
    """The level of a sound's active frames (those within 40 dB of its loudest, above -50 dBFS), dBFS."""
    import numpy as np
    hop = max(1, int(sr * 0.01))
    n = len(x) // hop
    db = 20 * np.log10(np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12)) if n else np.array([-120.0])
    on = db > max(-50.0, db.max() - 40.0)
    return float(10 * np.log10(np.mean(10 ** (db[on] / 10)))) if on.any() else float(db.max())


def _gain(x, sr, target=-20.0):
    """One gain for the whole take, its speech at target dBFS (the active frames), never a clipped peak: a peak above 0.97 brings the gain down."""
    import numpy as np
    if not len(x):
        return 1.0
    g = 10 ** ((target - _active_db(x, sr)) / 20)
    pk = float(np.abs(x).max()) * g
    return g * (0.97 / pk) if pk > 0.97 else g


def _level(x, sr, target=-20.0):
    return x * _gain(x, sr, target) if len(x) else x


def _work(d, run, job):
    rid, key = run["id"], "reader:" + run["id"]
    w, dev, keep, hearer, arc = None, None, False, None, None
    try:
        eng = _engine(run["engine"])
        vs = {r["id"]: r for r in _voice_rows()}
        chars = sum(len(p["plain"]) for p in run["pieces"])
        base, label = json.loads(json.dumps(run)), job.get("label")   # HERESY 3073 (the review): the run before it read, to read again from
        gave, arc = None, None                           # HERESY 3073 (the review): why it did not keep the Intel card; its hold there
        resume, marks, hist = None, None, {}             # HERESY 3101: what a reading that gave the card back keeps; this try's pieces read whole
        while True:
            try:
                tier = _tier_for(run, eng, job)
            except NoRoom as e:                          # HERESY 3073: no room now: it waits with the dialog's offer, never fails at once
                _room_wait(run, job, eng, e, chars)
                continue
            except ValueError as e:                      # HERESY 3073 (the review): where the dialog moved it holds no tier of it now
                if not _unplace(rid, run, job, e):
                    raise
                continue
            placed = _place(run, job, eng, tier, chars)
            if placed is None:                           # HERESY 3073: moved by the dialog: its tier picked again there
                run["placed"] = job["place"]
                continue
            dev, card = placed
            if tier and run.get("window"):                # HERESY 2698: its server starts with the window; a worker of its own
                tier, run["window"] = window_tier(eng, tier, dev)   # HERESY 3267: a whole 3090's own window, its history counted by it
            if dev == "xpu":                             # HERESY 3073 (the review): the Intel card waited for outside the heavy turn
                _arc_wait(rid, job, card, gave)
                gave = None
            with H["turn"](job):
                if dev == "cuda":
                    try:
                        card, _free = H["free_gpu"]((tier or eng)["need_mb"], why=f"the Reader · {rid}", only=card, held=_held())
                    except RuntimeError:
                        job["status"] = "queued"
                        if tier and _picks(eng, run.get("tier_ask")):
                            time.sleep(5)                # the card filled since the pick: the next look picks again
                        continue
                elif dev == "xpu":                           # HERESY 3073 (the review): the Arc's door; the writer and the Studio's models out, seen out
                    arc = _arc_claim(rid, job, card)
                    if isinstance(arc, str):
                        job["status"], gave, arc = "queued", arc, None
                        continue
                marks, sig = None, None                  # HERESY 3101: set once this try reads (a resume pending stays until then)
                try:
                    if run.get("arc_gave"):              # HERESY 3101: after the card went, the voices as they are now
                        vs = {r["id"]: r for r in _voice_rows()}
                    if dev == "xpu" or resume is not None:
                        sig = _resume_sig(run, dev, card, tier, vs)
                    where = f"GPU {card}" if dev == "cuda" else "the Intel card" if dev == "xpu" else "the processor"
                    job.update(status="running", gpu=card if dev == "cuda" else "arc" if dev == "xpu" else "cpu", since=time.time())
                    job.pop("waiting", None)
                    job["expect"] = 40 + chars * 0.12 * (2.2 if dev == "xpu" else 1.0)
                    if tier:                                 # HERESY 2263: its load, then the tier's measured speed
                        job["expect"] = round(tier["load_s"] + chars / SPEECH_CPS * tier["rtf"])
                        job["tier"] = tier["quant"]
                        run["tier"] = _tier_public(tier)
                    run.update(status="running", began=time.time(), where=where, backend=_backend_of(dev, card))   # HERESY 3361
                    _write(d / "run.json", run)
                    _say(f"{rid} · reading {run['of']} pieces on {where}" + (f" in {tier['quant']} (RTF {tier['rtf']} measured on a 3090)" if tier else ""))
                    w, fresh = _worker(eng, dev, card, tier, gate=(lambda h=arc: h.get("why")) if arc else None)
                    run["load_s"] = round(w.load_s, 1) if fresh else 0.0   # HERESY 3073 (the review): its load, measured
                    t1, anchors, said_s, gen, drifts, reqs = time.time(), {}, 0.0, 0.0, 0, {}
                    last = {}                                # HERESY 2474: a speaker's piece before: (its index, its words as sent, its codes)
                    hist = {}                                # HERESY 2698: a speaker's pieces read so far: (index, words, codes, frames)
                    # HERESY 2266: heard while the next piece is read; twice the threads when the engine leaves the processor free (a card, few banks in RAM)
                    ear_threads = HEAR_THREADS * 2 if tier and tier["device"] == "cuda" and tier.get("cel", 40) <= 16 else HEAR_THREADS
                    hearer = Hearer(run["lang"], eng["tag_re"], ear_threads) if run.get("hear") else None
                    start, marks, t_kept, asrc = 0, {}, 0.0, {}   # HERESY 3101: the pieces kept from before the card went, if any
                    if resume is not None:
                        got = _resume_at(d, run, resume, sig, hearer)
                        start, marks, asrc = got["start"], got["marks"], got["anchors"]
                        if start:
                            m0 = marks[start - 1]
                            anchors, last, drifts, gen, said_s, t_kept = dict(m0["anchors"]), dict(m0["last"]), m0["drifts"], m0["gen"], m0["said_s"], m0["t"]
                            hist = {s: list(resume["hist"].get(s) or [])[:n] for s, n in m0["hist"].items()}
                            reqs = {i: marks[i]["req"] for i in range(start)}
                        resume = None
                        _write(d / "run.json", run)
                    if not start and isinstance(run.get("moods"), dict):   # HERESY 3253: a reading from its start counts its moods anew
                        run["moods"].update(used={}, missing={})
                    for p in run["pieces"][start:]:
                        if job.get("cancel"):
                            raise H["cancelled"]("stopped")
                        spk, vid = p["speaker"], run["voices"].get(p["speaker"]) or ""
                        if p.get("speakers"):                     # HERESY 2699: a scene: its voices' samples, one window for the scene
                            vid, spk = "", "\u0000scene"
                        akey = f"anchor:{rid}:{spk}"
                        hold, ref, keep = piece_ref(run, p, spk, vid, vs, anchors, akey)   # HERESY 3089: a cast clip reads every piece
                        if p.get("mood") in MOOD_SAMPLES and isinstance(run.get("moods"), dict) and vid:   # HERESY 3253: said in the take's note
                            k = "used" if isinstance(ref, dict) and str(ref.get("key", "")).startswith(f"voice:{vid}#{p['mood']}@") else "missing"
                            run["moods"][k][p["mood"]] = run["moods"][k].get(p["mood"], 0) + 1
                        if asrc:                                  # HERESY 3101: the anchor held by the worker that ended, given to the new one
                            ref = _anchor_ref(ref, asrc)
                        req = {"op": "say", "text": p.get("said") or p["text"], "plain": p["plain"], "ref": ref, "out": str(d / f"piece-{p['i']:03d}.wav"),
                               "opts": {"temperature": run["temperature"], "top_k": run["top_k"], "top_p": run.get("top_p"),   # HERESY 2912
                                        "seed": p["seed"] if p.get("seed") is not None else run["seed"] + p["i"]}}   # HERESY 2455: a candidate's own
                        if p.get("speakers"):                     # HERESY 2699
                            sv = [run["voices"].get(s) or run["voices"].get("") or "" for s in p["speakers"]]
                            req["opts"]["references"] = [{"text": f"<|speaker:{k}|> " + str((vs.get(v) or {}).get("text") or ""),
                                                          "audio_path": str(voices_home() / (v + ".wav"))} for k, v in enumerate(sv) if v in vs]
                            if len(req["opts"]["references"]) != len(sv):
                                raise RuntimeError(f"piece {p['i'] + 1}: a voice of the scene is not here ({', '.join(s for s, v in zip(p['speakers'], sv) if v not in vs)})")
                        if keep:
                            req["keep"] = akey
                        if run.get("window"):                      # HERESY 2698: the first piece and the latest the window holds
                            refs_of = [vid] if not p.get("speakers") else [run["voices"].get(s) or "" for s in p["speakers"]]   # HERESY 2699: a scene's every sample
                            srow = lambda v: ((vs.get(v) or {}).get("moods") or {}).get(p.get("mood")) or vs.get(v) or {}   # noqa: E731  HERESY 3253: the sample read
                            rows = sum(int(float(srow(v).get("seconds") or 15.0) * 21.5) + (len(srow(v).get("text") or "") + 1) // 2 for v in refs_of)
                            hx = window_history(hist.get(spk) or [], run["window"], rows, len(req["text"]))
                            if hx:
                                req["opts"]["previous"] = [{"text": x[1], "codes": str(x[2])} for x in hx]
                                p["window"] = [x[0] for x in hx]
                        pv = last.get(spk) if run.get("bridge") else None
                        if pv and pv[0] != (run.get("anchors") or {}).get(spk):   # HERESY 2474: the anchor is the reference already
                            if pv[2].is_file():
                                req["opts"]["previous"] = [{"text": pv[1], "codes": str(pv[2])}]
                            else:                            # an engine that keeps no codes: said, never a bridge that silently is not
                                run["bridge_missing"] = run.get("bridge_missing", 0) + 1
                                _say(f"{rid} · piece {p['i'] + 1}: no codes kept for the piece before it, read without the bridge")
                        held = anchors.get(spk)
                        target = held if hold and isinstance(held, float) else (vs.get(vid) or {}).get("f0") if vid else None
                        if p.get("speakers"):                     # HERESY 2699: several voices in one pass: no single pitch to hold it to
                            target = None
                        req["pitch"] = True
                        for k in range(RETRIES + 1):         # a voice that drifted across the line of gender read again with another seed
                            m = _ask_again(w, req, rid, p, run)   # HERESY 2422
                            hole = _stalled(d / f"piece-{p['i']:03d}.wav")   # HERESY 2700: an engine that stalled inside the piece
                            if k == RETRIES or not (drifted(target, m.get("f0")) or hole):
                                break
                            if hole:
                                run["stalls"] = run.get("stalls", 0) + 1
                                _say(f"{rid} · piece {p['i'] + 1}: {hole:.1f} s of silence inside it (the engine stalled), read again with another seed")
                            else:
                                drifts += 1
                                _say(f"{rid} · piece {p['i'] + 1} read at {m['f0']:.0f} Hz, its voice is {target:.0f} Hz: read again with another seed")
                            req["opts"]["seed"] += 1000
                        p["f0"], p["tries"] = m.get("f0"), k + 1
                        if req.get("keep") and m.get("seconds", 0) >= ANCHOR_MIN_S:
                            anchors[spk] = float(m["f0"]) if m.get("f0") else True
                            run.setdefault("anchors", {})[spk] = p["i"]
                        p["seconds"], p["gen_s"] = m.get("seconds"), m.get("gen_s")
                        said_s, gen = said_s + float(m.get("seconds") or 0), gen + float(m.get("gen_s") or 0)
                        reqs[p["i"]] = req
                        last[spk] = (p["i"], req["text"], d / f"piece-{p['i']:03d}.codes.npz")   # HERESY 2474
                        said_of(rid, run, p, d / f"piece-{p['i']:03d}.codes.npz", hist.setdefault(spk, []), req["text"])   # HERESY 2698
                        if hearer:
                            hearer.put(p["i"], d / f"piece-{p['i']:03d}.wav", p["plain"] if p.get("speakers") else (p.get("said") or p["text"]))   # HERESY 2699: a scene heard by its words
                        run["done"] = p["i"] + 1
                        if arc is not None:                  # HERESY 3101: finished on the Intel card: kept if the card goes before the end
                            mk = _mark(d, p, run, m, req, anchors, last, hist, drifts, gen, said_s, time.time() - t1 + t_kept)
                            if mk is not None:
                                marks[p["i"]] = mk
                        el = time.time() - job["since"]
                        job["expect"] = round(el / (run["done"] - start) * (run["of"] - start) + 2, 1)   # HERESY 3101: the pieces read in this try
                        job["label"] = f"{run['title'][:48]} · {run['done']}/{run['of']}"
                        if run["done"] % 4 == 0 or run["done"] == run["of"]:
                            _write(d / "run.json", run)
                    if hearer:                               # HERESY 2266: before the anchors go, a piece read again keeps its voice
                        try:
                            _hear_pass(d, run, eng, w, hearer, reqs, job)
                        finally:
                            hearer.close()
                        _tail_pass(d, run, hearer)           # HERESY 2335: each piece as kept: its tail, a tone, its level
                    if arc is None:                          # an Intel card's worker ends right below: nothing of it to forget
                        for k in anchors:
                            w.ask({"op": "forget", "key": f"anchor:{rid}:{k}"}, timeout=30)
                except Exception:                            # noqa: BLE001  HERESY 3073 (the review): the card given back meanwhile, or its own failure
                    if arc is None or not arc.get("why"):
                        raise
                    gave, done = arc["why"], run.get("done", 0)
                    if marks is not None:                    # HERESY 3101: what this try read whole, kept for the next (a try that never read keeps the one before)
                        resume = {"marks": marks, "sig": sig, "hist": hist}
                    kept = 0
                    while resume is not None and kept in resume["marks"]:
                        kept += 1
                    if hearer is not None:
                        hearer.close()
                        hearer = None
                    if w is not None:
                        _release(w, False)
                        w = None
                    _arc_let_go(arc)
                    arc, n, was = None, run.get("arc_gave", 0) + 1, run.get("placed")
                    run.clear()
                    run.update(json.loads(json.dumps(base)), arc_gave=n)   # what this reading set goes; HERESY 3101: its pieces read whole come back when it reads on
                    if was is not None:
                        run["placed"] = was
                    _write(d / "run.json", run)
                    job["status"] = "queued"
                    if label is not None:
                        job["label"] = label
                    _say(f"{rid} · gave the Intel card back after {done} of {run['of']} pieces: " +
                         (f"it keeps the {kept} read whole and reads on from there when the card is free" if kept else
                          "it reads again from its start when the card is free"))
                    continue
                if arc is not None:                          # the engine's part done: the Intel card let go before the take is joined
                    _release(w, False)
                    w = None
                    _arc_let_go(arc)
                    arc = None
                keep = dev == "cuda"
                run["gen_s"], run["read_s"], run["drifts"] = round(gen, 1), round(time.time() - t1 + t_kept, 1), drifts   # HERESY 3101: with the pieces kept
                jobtable.lands()                             # HERESY 3573: a Stop up to here leaves no take
                take = ({"name": "", "seconds": round(sum(float(p.get("seconds") or 0) for p in run["pieces"]), 2)} if run.get("air") else   # HERESY 3566
                        rdz.land(d, run, eng) if run.get("design") else   # HERESY 2455: the builder's candidates, no take
                        _land_book(d, run, eng) if run.get("book") else _land(d, run, eng))   # HERESY 2344: a book lands part by part
                if take.get("parts"):
                    run["takes"] = take["parts"]
                run.update(status="done", take=take["name"], seconds=take["seconds"], ended=time.time())
                _link_doc(run)                           # HERESY 2487
                _say(f"{rid} · done: {take['seconds']:.1f} s of speech in {run['read_s']:.0f} s, " +
                     (f"the take {take['name']}" if take["name"] else "the Radio's host" if run.get("air") else f"{run['design']['n']} candidates of the voice builder") +
                     (f" in “{take['workspace']}”" if take.get("workspace") else ""))
                break
    except Exception as e:                               # noqa: BLE001  the run ends said: stopped or failed, with why
        stopped = isinstance(e, H["cancelled"]) or jobtable.gone(job)
        run.update(status="stopped" if stopped else "failed", error=str(e)[:600] if not stopped else "", ended=time.time())
        if w is not None and not stopped and not w.alive():
            run["error"] += (" · " + w.tail()) if w.tail() else ""
        _say(f"{rid} · " + ("stopped" if stopped else f"failed: {str(e)[:300]}"))
        if not stopped:
            job["error"] = str(e)[:300]
    finally:
        if hearer is not None:                           # HERESY 2266: the ear never outlives its run
            hearer.close()
        if w is not None:
            _release(w, keep and run.get("status") == "done")
        if isinstance(arc, dict):                        # HERESY 3073 (the review): the Arc's lock after its worker, never before
            _arc_let_go(arc)
        try:                                             # HERESY 3357: how it ended on disk before its job leaves the table, as a transcript does:
            _write(d / "run.json", run)                  # whoever sees the job gone (runs(), fix(), a test) reads it ended, never «running»
        finally:
            _off_table(key, job, run.get("status") == "failed")   # jobtable remembers a failed job popped (the audit's C4)


def _link_doc(run):
    """HERESY 2487: the take (a book: every part's) linked to the Writer's document the text came from, by the lab itself, so a page closed
    meanwhile loses nothing; a document gone by then is said in the log, never a failure of the run."""
    did = run.get("doc")
    if not did or not run.get("take"):
        return
    names = [p.get("take") for p in run.get("takes") or [] if isinstance(p, dict) and p.get("take")] or [run["take"]]
    try:
        import writer
        writer.link_takes(kit(), did, names, run.get("doc_scope") or "")
        _say(f"{run['id']} · linked to the Writer's document {did}")
    except FileNotFoundError:
        _say(f"{run['id']} · the Writer's document {did} is gone: the take stays in the Library, not linked")
    except (OSError, ValueError, ImportError) as e:
        _say(f"{run['id']} · the take not linked to the Writer's document {did}: {e}")


def _ask_again(w, req, rid, p, run):
    """HERESY 2422 (A14, Viktor 11.11.2026: «ретрай с другим сидом при ошибке движка, вместо падения всего чтения»): one piece asked of the
    engine; an engine error asked again with another seed while its worker lives, ENGINE_TRIES times in all; the last error said."""
    m = {}
    for t in range(ENGINE_TRIES):
        m = w.ask(req)
        if m.get("ok"):
            if t:
                p["engine_tries"] = t + 1
            if m.get("clipped"):                       # HERESY 2420: audio.cpp clamps its 16-bit sound at full scale; a piece that reached it is said
                p["clipped"] = m["clipped"]
                _say(f"{rid} · piece {p['i'] + 1}: {m['clipped']} samples at full scale (clipped by the engine)")
            return m
        if t == ENGINE_TRIES - 1 or not w.alive():
            break
        _say(f"{rid} · piece {p['i'] + 1}: the engine said «{str(m.get('error'))[:160]}», asked again with another seed")
        req["opts"]["seed"] += 7919
    raise RuntimeError(f"piece {p['i'] + 1} of {run['of']}: {m.get('error')}")


def _land(d, run, eng):
    """The run's pieces joined (each trimmed, its silence after it), one gain, the take in the Library: 48 kHz 24-bit like an import, its meta
    and request marked never for training, its WAV's comment tag saying so too; the text and the settings in its note; filed where it was asked."""
    secs = _join(d, run, eng)
    out = Path(H["outputs"])
    stamp, k = time.strftime("%Y%m%d-%H%M%S"), 1
    while True:
        name = f"{stamp}-{k:02d}-read-" + H["slug"](run["title"])
        t = out / name
        try:
            t.mkdir(parents=True)
            break
        except FileExistsError:
            if k >= 99:
                raise
            k += 1
    by, why = f"the Reader · {eng['id']}", "speech of an engine whose terms forbid training on what it makes"
    try:
        _to_library(d, t, run, by, why)
    except RuntimeError:
        shutil.rmtree(t, ignore_errors=True)
        raise
    _codes_to_take(d, t, run)                            # HERESY 2419
    meta = {"title": run["title"], "created": int(time.time()), "seconds": secs, "format": "wav24", "favorite": False, "truncated": False,
            "render_seconds": run.get("read_s", 0), "song": 0, "variation": 0, "provided_score": False, "model": "reader"}
    if not run.get("book") and not run.get("parent_run"):   # HERESY 3361: a book's part gets the book's reading (_land_book); a copy, joined again, none
        rt = run_rtf(run, secs, 1)
        if rt:
            meta["rtf"] = rt
    no_train.mark(meta, by, why)
    Path(t / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=4), encoding="utf-8")
    voices_said = ", ".join(("\u00b6 " if s.startswith("\u00b6") else f"{s}: " if s else "") + run["voice_labels"].get(s, "") for s in run["voice_labels"]
                            if s or run["mode"] == "narration" or any(p["speaker"] == "" for p in run["pieces"]))
    settings = {k: run[k] for k in ("mode", "split", "tags", "engine", "engine_label", "voices", "voice_labels", "temperature", "top_k", "top_p", "seed",
                                    "gap", "turn_gap", "card", "where", "of", "gen_s", "read_s", "tier") if k in run}
    if (eng.get("license") or {}).get("credit"):         # HERESY 2333: the engine's credit, said by the Content Credentials of its downloads
        settings["credit"] = eng["license"]["credit"]
    req = {"title": run["title"], "style": "spoken word · " + run["mode"] + (" · " + voices_said if voices_said else ""), "lyrics": run["text"],
           "cot": "off", "reader": dict(settings, run=run["id"]), "no_train": True}
    if run.get("parent_take"):                           # HERESY 2334: a copy with its pauses shaped, a child of its take in the family tree
        req.update(parent=run["parent_take"], what=run.get("parent_what") or "its pauses shaped")   # 2344: or the book's next part
    if run.get("book"):
        req["book"] = run["book"]
    Path(t / "request.json").write_text(json.dumps(req, ensure_ascii=False), encoding="utf-8")
    ui = run.get("ui") or "en"                           # HERESY 2860: the note in the page's language (UIX №91)
    where = str(run.get("where") or "")
    where = NW.w(ui, "cpu") if where == "the processor" else NW.w(ui, "xpu") if where == "the Intel card" else where
    mode = NW.w(ui, run["mode"]) if run["mode"] in ("narration", "dialog") else run["mode"]
    tags = (NW.w(ui, "tagsMood") if run.get("carry") else NW.w(ui, "tagsRead")) if run["tags"] else NW.w(ui, "tagsOut")
    by = NW.w(ui, "byTurns") if run["mode"] != "narration" else NW.w(ui, "byVerse") if run["split"] == "verse" else NW.w(ui, "bySentence") if run["split"] == "sentence" else f"by {run['split']}"
    head = (f"🗣 {NW.w(ui, 'narrator')} · {mode} · {voices_said or NW.w(ui, 'ownVoice')} · {run['engine_label']} · {NW.w(ui, 'temperature', run['temperature'])} · "
            + (f"top-k {run['top_k']} · " if eng.get("top_k", True) else "") + (f"top-p {run['top_p']} · " if run.get("top_p") is not None else "")   # HERESY 2912
            + f"{NW.w(ui, 'seed', run['seed'])} · {tags} · {by}"
            f" · {NW.w(ui, 'pieces', run['of'])} · {where}"
            + (" · " + NW.w(ui, "bridge") if run.get("bridge") else "")   # HERESY 2474
            + (" · " + NW.w(ui, "window") if run.get("window") else "")
            + (" · " + NW.w(ui, "windowCard", run["window"]["context"]) if (run.get("window") or {}).get("stream") else "")   # HERESY 3267
            + (" · " + NW.w(ui, "limits", run["limits"]) if run.get("limits") else "")   # HERESY 2698
            + (" · " + NW.w(ui, "scene", run["scene"]) if run.get("scene") else "")   # HERESY 2699
            + (" · " + NW.w(ui, "stalls", run["stalls"]) if run.get("stalls") else "")   # HERESY 2700
            + _moods_note(run, ui)   # HERESY 3253
            + (" · " + NW.w(ui, "pieceChars", run["piece_chars"]) if run.get("piece_chars") else "") + (f" · {run['tier']['quant']}" if run.get("tier") else "") +
            " · " + NW.w(ui, "read", f"{secs:.1f}", f"{run.get('read_s', 0):.0f}") + _heard_note(run) + " · " + NW.w(ui, "never") +
            (f" · {eng['license']['credit']}" if (eng.get("license") or {}).get("credit") else "") + "\n—\n")
    note = head + run["text"]
    most = getattr(H["collection"], "TAKE_NOTE_MAX", 6000)   # HERESY 2438: 6000 (4000 cut the testimony's scripts)
    if len(note) > most:
        note = note[:most - 10].rstrip() + " …"
    res = {"name": name, "seconds": round(secs, 2)}
    cfg = H["config_dir"]()
    try:
        H["collection"].collection_post(cfg, out, {"op": "note", "names": [name], "text": note})
        if run.get("workspace"):
            # HERESY 2437 (Viktor 12.11.2026: «в мире Чтеца я не вижу пространство, где генерится свидетельство»): a workspace a reading makes is the
            # Narrator's; one the Musician's that holds only the Narrator's takes is given to the Narrator; one with songs in it keeps them, the take
            # standing there as a link, said in the log
            C = H["collection"]
            C.collection_post(cfg, out, {"op": "ws-add", "workspace": run["workspace"], "names": [name], "realm": "reader"})
            res["workspace"] = run["workspace"]
            if C.realm_ws(C.load(cfg), run["workspace"]) != "reader":
                try:
                    C.collection_post(cfg, out, {"op": "ws-realm", "workspace": run["workspace"], "realm": "reader"})
                except ValueError as e:
                    _say(f"{run['id']} · the take {name} stands in the Musician's “{run['workspace']}” as a link: {e}")
    except (OSError, ValueError) as e:
        _say(f"{run['id']} · the take {name} is in the library, its note or workspace not set: {e}")
    return res


def _land_book(d, run, eng):
    """HERESY 2344: a book read in one run landed part by part. The whole joined once for the book's one gain (each part at the book's level);
    each part a run of its own (its pieces and their versions copied, numbered from 0, their words, ear and guard kept), its take landed in a
    section of the workspace named after the book, the child of the part before it. The book's run keeps the parts' takes (and is fixed part by
    part, never whole). Returns {name: the first part's take, seconds: all of them, parts: [{k, title, run, take, seconds}], workspace}."""
    book = run["book"]
    if run.get("gain") is None:
        _join(d, run, eng)                               # the whole book once: its gain, its loudness
    ws = run.get("workspace") or ""
    if ws and ws.count(" / ") < 2:
        ws = ws + " / " + (" ".join(book["title"].replace(" / ", " ").split())[:56] or "book")
    prev, parts, total = None, [], 0.0
    for part in book["parts"]:
        while True:
            rid = time.strftime("%Y%m%d-%H%M%S-") + os.urandom(2).hex()
            d2 = runs_home() / rid
            try:
                d2.mkdir(parents=True)
                break
            except FileExistsError:
                continue
        sub = []
        for j, p in enumerate(run["pieces"][part["first"]:part["last"] + 1]):
            for f in d.glob(f"piece-{p['i']:03d}.*wav"):    # moved, not copied: the book is fixed part by part, its own run never again
                os.replace(f, d2 / f.name.replace(f"piece-{p['i']:03d}", f"piece-{j:03d}", 1))
            q = dict(p, i=j)
            q.pop("part", None)
            sub.append(q)
        if sub[-1].get("pause") is None:
            sub[-1]["gap"] = 0.0
        heard = [q for q in sub if q.get("cer") is not None]
        r2 = {k: v for k, v in run.items() if k not in ("pieces", "book", "take", "takes", "anchors", "cer", "rereads", "heard", "lufs", "tails", "tones",
                                                         "holes", "level_off", "fixes", "pauses")}
        r2.update(id=rid, created=time.time(), pieces=sub, of=len(sub), done=len(sub), text=part["text"], status="done", workspace=ws,
                  title=name_rule.cleaned(book["title"][:60] + " · " + part["title"], 120), book={"run": run["id"], "title": book["title"], "k": part["k"] + 1, "of": len(book["parts"])},
                  gain=run["gain"], rereads=sum(1 for q in sub if q.get("reread")), heard=len(heard),
                  cer=round(sum(q["cer"] * len(q["plain"]) for q in heard) / max(1, sum(len(q["plain"]) for q in heard)), 4) if heard else None,
                  tails=sum(1 for q in sub if (q.get("tail") or {}).get("cut_done")), tones=sum(1 for q in sub if q.get("tone")),
                  holes=sum(1 for q in sub if q.get("hole")), level_off=sum(1 for q in sub if q.get("level_off") is not None))
        if prev:
            r2["parent_take"], r2["parent_what"] = prev, "the book's next part"
        take = _land(d2, r2, eng)
        r2.update(take=take["name"], seconds=take["seconds"], ended=time.time())
        _write(d2 / "run.json", r2)
        parts.append({"k": part["k"] + 1, "title": part["title"], "run": rid, "take": take["name"], "seconds": take["seconds"]})
        total += float(take["seconds"])
        prev = take["name"]
        _say(f"{run['id']} · part {part['k'] + 1} of {len(book['parts'])}: the take {take['name']}")
    (d / "take.wav").unlink(missing_ok=True)            # the whole joined only for the book's gain: its parts are the takes
    rt = run_rtf(run, total, len(parts))                 # HERESY 3361: every part keeps the book's one reading, as a song's takes keep their run
    for p in parts if rt else []:
        f = Path(H["outputs"]) / p["take"] / "meta.json"
        try:
            m = json.loads(Path(f).read_text(encoding="utf-8"))
            m["rtf"] = rt
            _write(f, m, indent=4)                       # HERESY 3456: a take in the Library, never half-written in place
        except (OSError, ValueError) as e:
            _say(f"{run['id']} · part {p['k']}: its reading's speed not written: {e}")
    return {"name": parts[0]["take"], "seconds": round(total, 2), "parts": parts, "workspace": ws}


def _backend_of(dev, card):
    """HERESY 3361: the device a reading reads on, named as the engine names its own («[Load] LM backend: CUDA0»): CUDAn for the n-th NVIDIA card as
    nvidia-smi numbers it (the worker's CUDA_DEVICE_ORDER=PCI_BUS_ID), XPUn for the n-th Intel card (as the bar names it), CPU for the processor"""
    if dev == "cuda":
        return f"CUDA{card}" if isinstance(card, int) else "CUDA"
    if dev == "xpu":
        return f"XPU{card - ARC_BASE}" if isinstance(card, int) and card >= ARC_BASE else "XPU"
    return "CPU"


def _cpu_name():
    try:
        with open("/proc/cpuinfo", encoding="utf-8", errors="replace") as f:   # HERESY 3469: closed, the answer found mid-file too
            for line in f:
                if line.startswith("model name"):
                    return " ".join(line.split(":", 1)[1].split())
    except OSError:
        pass
    import platform
    return platform.processor() or platform.machine()


def _device_name(backend):
    """The card's own name as the lab's look at the cards gives it (the processor's from the system), "" when it is not known"""
    if backend == "CPU":
        return _cpu_name()
    m = re.fullmatch(r"(CUDA|XPU)(\d+)", backend or "")
    if not m:
        return ""
    try:
        s = H["gpus_state"]()
    except Exception:                                    # noqa: BLE001  the cards unread: the name left out, the speed still said
        return ""
    rows, index = (s.get("cards"), int(m.group(2))) if m.group(1) == "CUDA" else (s.get("arc"), ARC_BASE + int(m.group(2)))
    for c in rows if isinstance(rows, list) else []:
        if isinstance(c, dict) and c.get("index") == index:
            return str(c.get("name") or "")
    return ""


def run_rtf(run, audio, takes):
    """HERESY 3361 (Viktor 05.12.2026: «на паспорт карточек Музыканта и Чтеца… добавить бы просчёт RTF… Многих интересует, какая скорость генераций
    аудио»): the reading that made a take, in its meta.json's "rtf" as the engine writes a song's run (yue-server.cpp, run_speed_json): its audio (every
    take it made: all a book's parts), its seconds (read_s: from its loaded worker to its end, its rereads and its ear in it: what the passport says
    «read in»), how many takes, the device it read on and that device's own name, "reading". None when the run kept no time or no device (a run read
    before this), never a guess"""
    try:
        secs, audio = float(run.get("read_s") or 0), float(audio or 0)
    except (TypeError, ValueError):
        return None
    backend = str(run.get("backend") or "")
    if secs <= 0 or audio <= 0 or not backend:
        return None
    return {"audio": round(audio, 2), "seconds": round(secs, 2), "takes": int(takes), "backend": backend, "device": _device_name(backend), "run": "reading"}


def _moods_note(run, ui):
    """HERESY 3253: the moods in the take's note: which samples read how many pieces, which moods a voice had no sample of, or the tags not heeded."""
    m = run.get("moods")
    if not isinstance(m, dict):
        return ""
    if not m.get("on"):
        return " · " + NW.w(ui, "moodsOff")
    out = ""
    if m.get("used"):
        out += " · " + NW.w(ui, "moods", ", ".join(f"{k} {n}" for k, n in sorted(m["used"].items())))
    if m.get("missing"):
        out += " · " + NW.w(ui, "moodMissing", ", ".join(f"{k} {n}" for k, n in sorted(m["missing"].items())))
    if m.get("unknown"):                                 # 3253b
        out += " · " + NW.w(ui, "moodUnknown", ", ".join(f"{k or '∅'} {n}" for k, n in sorted(m["unknown"].items())))
    return out


def _heard_note(run):
    """HERESY 2266: the ear's word and the loudness for the take's note; in the page's language (HERESY 2860)."""
    ui, out = run.get("ui") or "en", ""
    if run.get("cer") is not None:
        out += " · " + NW.w(ui, "whisper", f"{run['cer'] * 100:.1f}") + (", " + NW.w(ui, "rereads", run["rereads"]) if run.get("rereads") else "")
        for p in run.get("pieces") or []:                # HERESY 2295: which and why
            rr = p.get("reread")
            if isinstance(rr, dict):
                out += (" (" + NW.w(ui, "piece", p["i"] + 1) + ": " + (_why_text(rr.get("why") or [], p, ui) or NW.w(ui, "lettersOff", f"{(rr.get('cer_first') or 0) * 100:.0f}"))
                        + ", " + NW.w(ui, "kept", rr.get("kept_read") or (2 if rr.get("kept") == "again" else 1), rr.get("reads") or 2) + ")")
    elif run.get("hear_error"):
        out += " · " + NW.w(ui, "notHeardBy", run["hear_error"][:120])
    elif run.get("hear") is False:                       # HERESY 2434: the room's ear off; Whisper's check in the take's menu hears it later
        out += " · " + NW.w(ui, "whisperOff")
    if run.get("tails"):                                 # HERESY 2335: the tail guard
        out += " · " + NW.w(ui, "tails", run["tails"])
    if run.get("tones"):
        out += " · " + NW.w(ui, "tones", run["tones"])
    if run.get("holes"):
        out += " · " + NW.w(ui, "holes", run["holes"])
    if run.get("level_off"):
        out += " · " + NW.w(ui, "levelOff", run["level_off"], f"{LEVEL_OFF:g}")
    if run.get("tail_error"):
        out += " · " + NW.w(ui, "tailError", run["tail_error"][:80])
    if run.get("lufs") is not None:
        out += f" · {run['lufs']:.1f} LUFS"
    if run.get("mended"):                                # HERESY 2420
        out += " · " + NW.w(ui, "mended", run["mended"], n=run["mended"])
    if run.get("acutes_off"):                            # HERESY 2343
        out += " · " + NW.w(ui, "acutesOff")
    g = run.get("glyphs")
    if g:
        out += " · " + NW.w(ui, "glyphsUser" if g.get("source") == "user" else "glyphsAuthor", g.get("hits", 0))
    return out


def _codes_to_take(d, t, run):
    """HERESY 2419 (Viktor 11.11.2026: «латенты стоят копейки»): each piece's codec codes as the engine read it (the worker keeps them beside
    the piece, piece-NNN[.vK].codes.npz), the chosen version's, bundled beside the take as reader-codes.npz: one array a piece (p000…) and
    the layout (engine, codec, its rate and hop, each piece's place in the take and its words), for a decoder of tomorrow. Never fails a take."""
    import numpy as np
    arrs, meta = {}, []
    try:
        for p in run["pieces"]:
            v = int(p.get("v") or 0)
            f = _piece_path(d, p["i"], v).with_suffix(".codes.npz")
            if not f.is_file():
                continue
            with np.load(f) as z:
                arrs[f"p{p['i']:03d}"] = z["codes"]
                m = json.loads(str(z["meta"]))
            meta.append(dict(m, i=p["i"], v=v, at=p.get("at"), lead=p.get("lead"), text=p.get("said") or p["text"]))
        if arrs:
            np.savez_compressed(t / "reader-codes.npz", meta=np.array(json.dumps({"run": run["id"], "engine": run["engine"], "pieces": meta},
                                ensure_ascii=False)), **arrs)
            run["codes"] = len(arrs)
    except (OSError, ValueError, KeyError) as e:
        _say(f"{run['id']} · the codes not kept beside the take: {e}")


def _to_library(d, t, run, by, why):
    """take.wav into the Library's take folder t: 48 kHz 24-bit stereo, its comment tag saying never for training (written beside, then moved)."""
    part = t / "audio.part.wav"
    p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(d / "take.wav"), "-ac", "2", "-ar", "48000", "-c:a", "pcm_s24le",
                        "-metadata", "comment=" + no_train.comment(by, why), "-metadata", "title=" + run["title"], str(part)],
                       capture_output=True, text=True, timeout=600, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        part.unlink(missing_ok=True)
        raise RuntimeError("ffmpeg could not write the take: " + failwords.cause(p.stderr, "?", code=p.returncode))
    part.replace(t / "audio.wav")


def _piece_path(d, i, v=0):
    return d / (f"piece-{i:03d}.v{v}.wav" if v else f"piece-{i:03d}.wav")


def _fade(y, sr, s=FADE_S):
    import numpy as np
    n = min(int(sr * s), len(y) // 2)
    if n > 1:
        ramp = (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, n))).astype(np.float32)
        y[:n] *= ramp
        y[-n:] *= ramp[::-1]
    return y


def _seam(p, raw, y, cut, sr):
    """HERESY 2420: a trimmed piece y (cut samples after its raw start) with the codec's end-of-sound knocks found in the raw piece mended
    (reader_seam.find and .repair: the window above 100 Hz and faded to the floor; outside the windows sample for sample), then its offset
    and its lows under 20 Hz out (reader_seam.guard). p["mended"]: the knocks' places in the piece as read, seconds."""
    import numpy as np
    spots = [sp for sp in seam.find(raw, sr) if cut <= sp["start"] * sr and sp["end"] * sr <= cut + len(y)]
    if spots:
        sh = cut / sr
        y = seam.repair(y, sr, [dict(sp, at=sp["at"] - sh, start=sp["start"] - sh, end=sp["end"] - sh) for sp in spots]).astype(np.float32)
    p["mended"] = [sp["at"] for sp in spots]
    return seam.guard(y, sr)


def _quiet(y, sr):
    """HERESY 2334: the quiet a trimmed piece keeps at its head and its tail (frames under _trim's line), seconds: counted into a pause."""
    import numpy as np
    hop = max(1, int(sr * 0.01))
    n = len(y) // hop
    if n < 3:
        return 0.0, 0.0
    db = 20 * np.log10(np.sqrt((y[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12))
    on = np.where(db > max(-50.0, db.max() - 40.0))[0]
    if not len(on):
        return 0.0, 0.0
    return on[0] * hop / sr, (len(y) - (on[-1] + 1) * hop) / sr


def _join(d, run, eng):
    """take.wav from each piece's chosen version (trimmed, its edges faded, a fixed version at its own level match), its silence after it, and
    the take's one gain (kept in the run from its first joining, so a take joined again keeps every untouched piece as it was). The seconds."""
    import numpy as np
    import soundfile as sf
    parts, sr, pos, ys = [], eng["sample_rate"], 0, []
    guard = bool(run.get("seam"))                      # HERESY 2420: a run before it joined again as it was, bit for bit
    for p in run["pieces"]:
        v = int(p.get("v") or 0)
        x, sr = sf.read(str(_piece_path(d, p["i"], v)), dtype="float32", always_2d=True)
        y, cut = _trim(x.mean(1), sr, lead=True)
        if guard:                                        # HERESY 2420: the codec's knocks inside the piece mended, its lows under
            y = _seam(p, x.mean(1), y, cut, sr)          # 20 Hz and its offset out, then a fade long enough for them
        y = _fade(y, sr, SEAM_FADE_S if guard else FADE_S)
        g = next((float(e.get("gain") or 1.0) for e in p.get("versions") or [] if e.get("v") == v), 1.0)
        ys.append((p, y * g if g != 1.0 else y, cut))
    if ys and ys[0][0].get("lead_pause"):              # HERESY 2334: a pause before the first words, as heard
        z = np.zeros(int(round(sr * max(0.0, float(ys[0][0]["lead_pause"]) - _quiet(ys[0][1], sr)[0]))), np.float32)
        pos += len(z)
        parts.append(z)
    for k, (p, y, cut) in enumerate(ys):
        if p.get("pause") is not None:                   # HERESY 2334: a pause asked (a tag, the editor) is the pause heard: the quiet at the
            nxt = _quiet(ys[k + 1][1], sr)[0] if k + 1 < len(ys) else 0.0   # pieces' edges counted in, to the sample
            gap = np.zeros(int(round(sr * max(0.0, float(p["pause"]) - _quiet(y, sr)[1] - nxt))), np.float32)
        else:
            gap = np.zeros(int(sr * float(p["gap"])), np.float32)
        p["at"] = [round(pos / sr, 3), round((pos + len(y)) / sr, 3)]
        p["lead"] = round(cut / sr, 3)
        if k + 1 < len(ys):                              # HERESY 2334: the pause heard after it, for the editor
            p["after"] = round((len(gap) / sr) + _quiet(y, sr)[1] + _quiet(ys[k + 1][1], sr)[0], 2)
        pos += len(y) + len(gap)
        parts += [y, gap]
    x = np.concatenate(parts) if parts else np.zeros(0, np.float32)
    if guard:
        run["mended"] = sum(len(p.get("mended") or []) for p in run["pieces"])
    loud = run.get("lufs_target") is not None             # HERESY 2266: a run since 2266 is joined to -16 LUFS
    if run.get("gain") is None:
        run["gain"] = _gain(x, sr)
        if loud and len(x):
            tmp = d / "take.measure.wav"
            sf.write(str(tmp), x, sr, subtype="FLOAT")
            lufs = _lufs(tmp)
            tmp.unlink(missing_ok=True)
            if lufs is None:
                run["lufs_error"] = "ffmpeg could not measure the loudness: the take kept at its speech level of -20 dBFS"
            else:
                run["gain"] = 10 ** ((float(run["lufs_target"]) - lufs) / 20)
    x = x * float(run["gain"])
    if loud:
        x = _knee(x)
    pk = float(np.abs(x).max()) if len(x) else 0.0
    if pk > 0.99:                                        # a fixed piece louder than its take allows: the take brought under the line
        x = x * (0.99 / pk)
    sf.write(str(d / "take.wav"), x, sr, subtype="PCM_24")
    if loud:
        run["lufs"] = _lufs(d / "take.wav")
    return len(x) / sr


def _knee(x):
    """A soft knee above -3 dBFS that never lets a peak past -1 dBFS (each sample on its own: a take joined again stays bit for bit)."""
    import numpy as np
    a = np.abs(x)
    over = a > LIM_KNEE
    if over.any():
        span = LIM_CEIL - LIM_KNEE
        x = x.copy()
        x[over] = np.sign(x[over]) * (LIM_KNEE + span * np.tanh((a[over] - LIM_KNEE) / span))
    return x.astype(np.float32)


def _lufs(path):
    """The integrated loudness of a file by ffmpeg's EBU R128 filter, LUFS; None when it cannot say (said by the caller)."""
    try:
        p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
                           capture_output=True, text=True, timeout=600, encoding="utf-8", errors="replace")
        m = re.findall(r"^\s*I:\s*(-?[\d.]+)\s*LUFS", p.stderr, re.M)
        return round(float(m[-1]), 2) if m else None
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


# ---------------------------------------------------------------- a take fixed piece by piece (HERESY 2257)
FIX_LOCK = threading.Lock()
VERSIONS_MAX = 40


def _run_of(rid):
    if not RUN_RE.match(str(rid or "")):
        raise ValueError("bad run")
    d = runs_home() / rid
    r = _json(d / "run.json")
    if not isinstance(r, dict):
        raise FileNotFoundError(f"no run {rid}")
    return d, r


def _fixable(r):
    if r.get("status") != "done" or not r.get("take"):
        raise ValueError("only a finished take is fixed")
    if r.get("book") and "parts" in r["book"]:           # HERESY 2344: a book is fixed part by part, each part its own run
        raise ValueError("a book is fixed part by part: open the take of the part")
    with H["lock"]:
        if "reader:" + r["id"] + "~fix" in H["jobs"]:
            raise ValueError("a piece of this take is being read again: the next fix when it is done")


def _reader_take(name):
    """HERESY 2510: a Narrator take of the Library by its name -> (name, its run id); anything else refused aloud."""
    name = str(name or "").strip()
    if not name or "/" in name or "\\" in name or name.startswith("."):
        raise ValueError("bad take")
    req = _json(Path(H["outputs"]) / name / "request.json")
    if not isinstance(req, dict):
        raise FileNotFoundError(f"no take {name}")
    rid = (req.get("reader") or {}).get("run") if isinstance(req.get("reader"), dict) else None
    if not RUN_RE.match(str(rid or "")):
        raise ValueError(f"{name} is not a take of the Narrator")
    return name, rid


def run_of_take(name):
    """HERESY 2510: GET /reader/run?take=NAME, the run a take was read by."""
    return _reader_take(name)[1]


def form_of(r):
    """HERESY 2510 (Viktor 12.11.2026: «Сделай Чтеца практически зеркалом Музыканта»): a run's reading as the room's form holds it, for
    Reuse, Take as a base, Retake and Regenerate. What is gone from this machine since (a voice removed, an engine or a tier no longer here) is
    named in "missing", never quietly replaced."""
    style = str(r.get("style") or "")
    try:
        eng = _engine(str(r.get("engine") or ""))
        gone_engine = eng["id"] != r.get("engine")
    except ValueError:
        eng, gone_engine = None, True
    if eng and (eng.get("style") or {}).get("kind") == "bracket" and style.startswith("[") and style.endswith("]"):
        style = style[1:-1]
    cast = r.get("voices") if isinstance(r.get("voices"), dict) else {}
    try:
        here = {v["id"] for v in voices()["voices"]}
    except Exception:                                    # the voices' list unreadable: nothing can be said gone
        here = None
    gone = sorted({v for v in cast.values() if v and here is not None and v not in here})
    tier = r.get("tier_ask")
    gone_tier = bool(eng and tier and tier not in TIER_AUTO and not any(t["id"] == tier and t["ready"] for t in eng.get("tiers") or []))
    f = {"title": r.get("title") or "", "text": r.get("text") or "", "mode": r.get("mode"), "split": r.get("split"), "tags": r.get("tags"),
         "carry": r.get("carry"), "engine": r.get("engine"), "voice": cast.get("", ""), "voices": {k: v for k, v in cast.items() if k and not k.startswith("\u00b6")},
         "par_voices": r.get("par_voices") if isinstance(r.get("par_voices"), list) else None,   # HERESY 2947: the paragraphs' voices, their cast derived again
         "voice_labels": r.get("voice_labels") or {}, "temperature": r.get("temperature"), "top_k": r.get("top_k"), "top_p": r.get("top_p"), "seed": r.get("seed"),
         "gap": r.get("gap"), "turn_gap": r.get("turn_gap"), "lang": r.get("lang"), "style": style, "stress": r.get("stress") is not False,
         "glyphs": bool(r.get("glyphs")), "tier": tier, "card": r.get("card"), "hear": r.get("hear") is not False,
         "bridge": bool(r.get("bridge")), "piece_chars": r.get("piece_chars"), "workspace": r.get("workspace") or ""}
    f["missing"] = {"voices": gone, "engine": r.get("engine") if gone_engine else "", "tier": tier if gone_tier else ""}
    return f


def again(name, same_seed=False):
    """HERESY 2510: a Narrator take read again with all its run's settings, a new seed (or its own: a retake), straight into the queue; the new
    take lands beside the old one and is its child in the family tree. lab.regen() sends a Narrator take here instead of YuE2."""
    name, rid = _reader_take(name)
    _, r = _run_of(rid)
    f = form_of(r)
    if f["missing"]["engine"] in RETIRED:                # HERESY 3094: a take of an engine taken out is read again by Drama 3 (say() says it)
        f["missing"]["engine"], f["style"], f["tier"] = "", "", None
    if f["missing"]["engine"] or f["missing"]["voices"] or f["missing"]["tier"]:
        m = f["missing"]
        raise ValueError("cannot read it again as it was: " + "; ".join(
            ([f"no engine {m['engine']} here"] if m["engine"] else []) + ([f"no voice {', '.join(m['voices'])} here"] if m["voices"] else [])
            + ([f"no tier {m['tier']} here"] if m["tier"] else [])))
    body = {k: v for k, v in f.items() if k not in ("missing", "voice_labels") and v is not None}
    if body.get("card") is None:
        body.pop("card", None)
    if not same_seed:
        body.pop("seed", None)
    body.update(parent=name, what="reread exactly, the same seed" if same_seed else "read again, a new seed")
    return say(body)


def run_detail(rid):
    """A run for the take's editor: its pieces (words, what was read, where each sits in the take, its versions), its fixes, the history."""
    d, r = _run_of(rid)
    with H["lock"]:
        job = H["jobs"].get("reader:" + rid + "~fix")
        fixing = dict(job) if job else None
    keep = ("id", "status", "title", "mode", "engine", "engine_label", "lang", "style", "stress", "stress_report", "seconds", "take", "of", "fixes", "fix_error",
            "tier")
    out = {k: r.get(k) for k in keep}
    out["pieces"] = [{k: p.get(k) for k in ("i", "speaker", "text", "said", "plain", "at", "v", "versions", "seconds", "cer", "heard", "reread",
                                            "gap", "pause", "after", "tail", "tone", "hole", "db", "level_off")}   # HERESY 2334, 2335: pauses and the tail guard
                     for p in r.get("pieces") or []]
    out["fixing"] = {k: fixing.get(k) for k in ("status", "piece", "waiting")} if fixing else None
    out["form"] = form_of(r)                             # HERESY 2510: the reading as the form holds it; its passport's facts beside
    out["facts"] = {k: r.get(k) for k in ("created", "where", "read_s", "gen_s", "cer", "rereads", "heard", "lufs", "lufs_target", "tails", "tones", "holes",
                                          "level_off", "pauses", "parent_take", "parent_what", "carry", "acutes_off", "glyphs", "workspace", "doc")}
    b = r.get("book")
    out["facts"]["book"] = ({"title": b.get("title"), "parts": [{k: p.get(k) for k in ("k", "title", "take", "seconds")} for p in b.get("parts") or []],
                             "k": b.get("k"), "of": b.get("of")} if isinstance(b, dict) else None)
    return out


def fix(body):
    """One piece of a finished take read again: its words (corrected text or stresses) through the same stress pass and style, its voice the
    run's (the voice it was cast, or the run's own anchor piece as its reference), a new seed. Its own little job: waits for a card as a run."""
    d, r = _run_of(body.get("id"))
    _fixable(r)
    eng = _engine(r["engine"])
    try:
        i = int(body.get("piece"))
        p = r["pieces"][i]
    except (TypeError, ValueError, IndexError):
        raise ValueError("no such piece in this take")
    if len(p.get("versions") or []) >= VERSIONS_MAX:
        raise ValueError(f"{VERSIONS_MAX} versions of one piece at most: pick one of them")
    text = rs.normal_form(body.get("text") or p["text"])   # a stress written as a + before its vowel taken as the acute
    if not text:
        raise ValueError("the piece's words, at least one")
    if len(text) > eng["max_chars"] * 2:
        raise ValueError(f"a piece of {eng['max_chars'] * 2} characters at most")
    plain = " ".join(eng["tag_re"].sub(" ", text).split())
    words, rep = said(text, eng, r.get("lang") or rs.detect(text), r.get("style") or "", r.get("stress", True) is not False)
    if r.get("acutes_off"):                              # HERESY 2343: a test read without acutes is fixed without them too
        words = rs.transport(words, "none")
    seed = body.get("seed")
    seed = int(seed) if re.fullmatch(r"\d{1,9}", str(seed if seed is not None else "").strip()) else random.randint(1000, 999999999)
    job = {"status": "queued", "started": time.time(), "label": f"{r['title'][:40]} · piece {i + 1}", "seconds": 0, "piece": i}
    with H["lock"]:
        if "reader:" + r["id"] + "~fix" in H["jobs"]:
            raise ValueError("a piece of this take is being read again: the next fix when it is done")
        H["jobs"]["reader:" + r["id"] + "~fix"] = job
    _go(job, _fix_work, (d, r["id"], i, text, plain, words, seed, job), "reader-fix-" + r["id"])
    _say(f"{r['id']} · piece {i + 1} queued to be read again")
    return {"id": r["id"], "piece": i, "status": "queued", "said": words, "stress_report": rep}


def _ref_for(d, run, p, vs):
    """The voice a piece is read again in: its cast voice, else the run's anchor piece of its speaker (its chosen version, its plain words)."""
    spk, vid = p["speaker"], run["voices"].get(p["speaker"]) or ""
    mr = _mood_ref(vid, vs, p.get("mood")) if vid and vid in vs else None   # HERESY 3253: a piece of a mood read again in that sample
    if mr:
        return mr
    if run["mode"] == "dialog" and vid and vid in vs:
        return _voice_ref(vid, vs)                       # HERESY 2885
    a = (run.get("anchors") or {}).get(spk)
    if a is None:                                        # a run before 2257: its speaker's first piece long enough
        a = next((q["i"] for q in run["pieces"] if q["speaker"] == spk and float(q.get("seconds") or 0) >= ANCHOR_MIN_S), None)
    if a is not None and a != p["i"]:
        q = run["pieces"][a]
        return {"key": f"fix:{run['id']}:{a}:{q.get('v') or 0}", "wav": str(_piece_path(d, a, int(q.get("v") or 0))), "text": q["plain"]}
    if vid and vid in vs:
        return _voice_ref(vid, vs)                       # HERESY 2885
    return None


def _fix_work(d, rid, i, text, plain, words, seed, job):
    key, w, dev, keep, arc, v = "reader:" + rid + "~fix", None, None, False, None, None
    try:
        run = _json(d / "run.json")
        eng = _engine(run["engine"])
        vs = {x["id"]: x for x in _voice_rows()}
        gave = None                                      # HERESY 3073 (the review): why it did not keep the Intel card
        while True:
            try:
                tier = _tier_for(run, eng, job)
            except NoRoom as e:                          # HERESY 3073: as a run: it waits with the dialog's offer
                _room_wait(run, job, eng, e, len(plain))
                continue
            except ValueError as e:                      # HERESY 3073 (the review): where the dialog moved it holds no tier of it now
                if not _unplace(rid, run, job, e):
                    raise
                continue
            placed = _place(run, job, eng, tier, len(plain))
            if placed is None:                           # HERESY 3073: moved by the dialog: its tier picked again there
                continue
            dev, card = placed
            if tier and run.get("window"):                # HERESY 2698: its server starts with the window; a worker of its own
                tier, _win = window_tier(eng, tier, dev)   # HERESY 3267: the same worker as the run's on a whole 3090
            if dev == "xpu":                             # HERESY 3073 (the review): as a run: the Intel card waited for outside the heavy turn
                _arc_wait(rid, job, card, gave)          # (a piece read again while the Studio sang there failed at once before)
                gave = None
            with H["turn"](job):
                if dev == "cuda":
                    try:
                        card, _free = H["free_gpu"]((tier or eng)["need_mb"], why=f"the Reader · {rid}", only=card, held=_held())
                    except RuntimeError:
                        job["status"] = "queued"
                        if tier and _picks(eng, run.get("tier_ask")):
                            time.sleep(5)
                        continue
                elif dev == "xpu":                       # HERESY 3073 (the review): the Arc's door, as a run
                    arc = _arc_claim(rid, job, card)
                    if isinstance(arc, str):
                        job["status"], gave, arc = "queued", arc, None
                        continue
                job.update(status="running", since=time.time(), expect=30 + len(plain) * 0.12, gpu=card if dev == "cuda" else "arc" if dev == "xpu" else "cpu")
                job.pop("waiting", None)
                if tier:
                    job["expect"], job["tier"] = round(tier["load_s"] + len(plain) / SPEECH_CPS * tier["rtf"]), tier["quant"]
                try:
                    w, _fresh = _worker(eng, dev, card, tier, gate=(lambda h=arc: h.get("why")) if arc else None)
                    p = run["pieces"][i]
                    vers = p.setdefault("versions", [{"v": 0, "text": p["text"], "said": p.get("said") or p["text"], "seconds": p.get("seconds"), "at": run.get("ended")}])
                    v = max(e["v"] for e in vers) + 1
                    ref = _ref_for(d, run, p, vs)
                    m = w.ask({"op": "say", "text": words, "plain": plain, "ref": ref, "out": str(_piece_path(d, i, v)),
                               "opts": {"temperature": run["temperature"], "top_k": run["top_k"], "top_p": run.get("top_p"), "seed": seed}})   # HERESY 2912
                    if ref and ref["key"].startswith("fix:") and arc is None:
                        w.ask({"op": "forget", "key": ref["key"]}, timeout=30)
                except Exception:                        # noqa: BLE001  HERESY 3073 (the review): the card given back meanwhile, or its own failure
                    if arc is None or not arc.get("why"):
                        raise
                    gave = arc["why"]
                    if w is not None:
                        _release(w, False)
                        w = None
                    _arc_let_go(arc)
                    arc = None
                    job["status"] = "queued"
                    _say(f"{rid} · piece {i + 1}: gave the Intel card back before it was read again: it is read when the card is free")
                    continue
                if arc is not None:                      # the engine's part done: the Intel card let go before the take is joined
                    _release(w, False)
                    w = None
                    _arc_let_go(arc)
                    arc = None
                if not m.get("ok"):
                    raise RuntimeError(f"piece {i + 1}: {m.get('error')}")
                keep = dev == "cuda"
                break
        jobtable.lands()
        import soundfile as sf
        with FIX_LOCK:
            run = _json(d / "run.json")                  # the run as it is now (a pick or an undo may have come meanwhile)
            p = run["pieces"][i]
            vers = p.setdefault("versions", [{"v": 0, "text": p["text"], "said": p.get("said") or p["text"], "seconds": p.get("seconds"), "at": run.get("ended")}])
            if run.get("gain") is None:
                _join(d, run, eng)                       # a take landed before 2257: its gain from the take as it was
            old, _sr = sf.read(str(_piece_path(d, i, int(p.get("v") or 0))), dtype="float32", always_2d=True)
            new, sr = sf.read(str(_piece_path(d, i, v)), dtype="float32", always_2d=True)
            g_old = next((float(e.get("gain") or 1.0) for e in vers if e["v"] == int(p.get("v") or 0)), 1.0)
            match = _active_db(_trim(old.mean(1), sr), sr) - _active_db(_trim(new.mean(1), sr), sr)
            gain = g_old * 10 ** (max(-9.0, min(9.0, match)) / 20)
            vers.append({"v": v, "text": text, "said": words, "seconds": m.get("seconds"), "seed": seed, "gain": round(gain, 4), "at": time.time()})
            _choose(d, run, eng, i, v, "fix")
        _say(f"{rid} · piece {i + 1} read again (version {v}), the take joined anew")
    except Exception as e:                               # noqa: BLE001  said, the take as it was
        stopped = isinstance(e, H["cancelled"]) or jobtable.gone(job)
        for f in d.glob(f"piece-{i:03d}.v{v}.*") if stopped and v is not None else ():   # HERESY 3573: the half-read version
            f.unlink(missing_ok=True)
        _say(f"{rid} · piece {i + 1} " + ("not read again: stopped" if stopped else f"not read again: {str(e)[:300]}"))
        with FIX_LOCK:
            run = _json(d / "run.json")
            if isinstance(run, dict):
                run["fix_error"] = "" if stopped else f"piece {i + 1}: {str(e)[:300]}"
                _write(d / "run.json", run)
    finally:
        if w is not None:
            _release(w, keep)
        if isinstance(arc, dict):                        # HERESY 3073 (the review): the Arc's lock after its worker
            _arc_let_go(arc)
        _off_table(key, job)


def _choose(d, run, eng, i, v, kind):
    """Piece i takes version v (under FIX_LOCK): the history keeps what it had, the take is joined anew and the Library's take rewritten."""
    p = run["pieces"][i]
    was = int(p.get("v") or 0)
    p["v"] = v
    e = next(x for x in p["versions"] if x["v"] == v)
    p["text"], p["said"], p["plain"] = e["text"], e["said"], " ".join(eng["tag_re"].sub(" ", e["text"]).split()) or p["plain"]
    run.setdefault("fixes", []).append({"n": len(run["fixes"]) + 1, "at": time.time(), "kind": kind, "piece": i, "v": v, "was": was})
    run["fix_error"] = ""
    _relanded(d, run, eng)


def _relanded(d, run, eng):
    secs = _join(d, run, eng)
    run["seconds"] = round(secs, 2)
    t = Path(H["outputs"]) / run["take"]
    if t.is_dir():
        _to_library(d, t, run, f"the Reader · {eng['id']}", "speech of an engine whose terms forbid training on what it makes")
        try:
            meta = json.loads(Path(t / "meta.json").read_text(encoding="utf-8"))
            meta.update(seconds=secs, edited=int(time.time()))
            _write(t / "meta.json", meta, indent=4)       # HERESY 3456: never half-written in place
        except (OSError, ValueError) as x:
            _say(f"{run['id']} · the take's meta not updated: {x}")
    else:
        _say(f"{run['id']} · its take {run['take']} is no longer in the Library: the joined take stays in the run")
    _write(d / "run.json", run)


def fix_pick(body):
    """Piece i back to (or forward to) one of its versions."""
    d, r = _run_of(body.get("id"))
    _fixable(r)
    eng = _engine(r["engine"])
    with FIX_LOCK:
        d, r = _run_of(body.get("id"))
        try:
            i, v = int(body.get("piece")), int(body.get("v"))
            p = r["pieces"][i]
        except (TypeError, ValueError, IndexError):
            raise ValueError("no such piece in this take")
        if not any(e["v"] == v for e in p.get("versions") or []) or not _piece_path(d, i, v).is_file():
            raise ValueError(f"piece {i + 1} has no version {v}")
        if int(p.get("v") or 0) != v:
            _choose(d, r, eng, i, v, "pick")
    return run_detail(r["id"])


def fix_gaps(body):
    """HERESY 2334 (Viktor 08.11.2026: «режем копию и удлиняем паузы до сотой секунды… оригинальный выхлоп никогда не удаляется, всё дитя в
    древе дубля, как в Творце»): the pauses after the pieces shaped by hand, each to the hundredth of a second as heard: {id, gaps: {piece:
    seconds}, copy, title}. copy: the run copied, the copy's pauses set and its take landed beside the original as its child (the original
    left as it was, its pieces untouched in the copy bit for bit: the same gain). Without copy: in place, a step of the history Undo takes back."""
    d, r = _run_of(body.get("id"))
    _fixable(r)
    eng = _engine(r["engine"])
    asked = body.get("gaps") if isinstance(body.get("gaps"), dict) else {}
    gaps = {}
    for k, v in asked.items():
        try:
            i, s = int(k), round(float(v), 2)
        except (TypeError, ValueError):
            raise ValueError("a pause: a piece of this take and its seconds")
        if not 0 <= i < len(r["pieces"]) or not 0.0 <= s <= PAUSE_MAX:
            raise ValueError(f"a pause from 0 to {PAUSE_MAX:g} s after a piece of this take")
        gaps[i] = s
    if not gaps:
        raise ValueError("no pause changed")
    if body.get("copy"):
        rid = time.strftime("%Y%m%d-%H%M%S-") + os.urandom(2).hex()
        d2 = runs_home() / rid
        with FIX_LOCK:
            shutil.copytree(d, d2, ignore=shutil.ignore_patterns("take.wav", "take.measure.wav"))
        r2 = _json(d2 / "run.json")
        r2.update(id=rid, created=time.time(), parent_run=r["id"], parent_take=r["take"], fixes=[], fix_error="", status="done")
        if body.get("ui"):                               # HERESY 2860
            r2["ui"] = NW.lang_of(body["ui"])
        r2["title"] = " ".join(str(body.get("title") or "").split())[:120] or (r["title"][:110] + " · ⏸")
        for i, s in gaps.items():
            r2["pieces"][i]["gap"] = r2["pieces"][i]["pause"] = s
        take = _land(d2, r2, eng)
        r2.update(take=take["name"], seconds=take["seconds"], ended=time.time())
        _write(d2 / "run.json", r2)
        _say(f"{r['id']} · its pauses shaped in a copy: the take {take['name']}, a child of {r['take']}")
        return dict(run_detail(rid), copied_from=r["id"])
    with FIX_LOCK:
        d, r = _run_of(body.get("id"))
        was = {}
        for i, s in gaps.items():
            p = r["pieces"][i]
            was[str(i)] = [p.get("gap"), p.get("pause")]
            p["gap"] = p["pause"] = s
        r.setdefault("fixes", []).append({"n": len(r["fixes"]) + 1, "at": time.time(), "kind": "gaps", "gaps": was, "piece": min(gaps), "v": None, "was": None})
        r["fix_error"] = ""
        _relanded(d, r, eng)
    return run_detail(r["id"])


def fix_undo(body):
    """The last step of the history taken back: its piece returns to the version it had before."""
    d, r = _run_of(body.get("id"))
    _fixable(r)
    eng = _engine(r["engine"])
    with FIX_LOCK:
        d, r = _run_of(body.get("id"))
        hist = r.get("fixes") or []
        if not hist:
            raise ValueError("nothing to undo in this take")
        last = hist.pop()
        if last.get("kind") == "gaps":                   # HERESY 2334: the pauses as they were before the shaping
            for k, (g, ps) in (last.get("gaps") or {}).items():
                p = r["pieces"][int(k)]
                p["gap"] = g
                if ps is None:
                    p.pop("pause", None)
                else:
                    p["pause"] = ps
            _relanded(d, r, eng)
            return run_detail(r["id"])
        p = r["pieces"][last["piece"]]
        p["v"] = last["was"]
        e = next((x for x in p.get("versions") or [] if x["v"] == last["was"]), None)
        if e:
            p["text"], p["said"] = e["text"], e["said"]
        _relanded(d, r, eng)
    return run_detail(r["id"])


# ---------------------------------------------------------------- the room's lists
def runs():
    out = []
    for d in sorted((x for x in runs_home().iterdir() if x.is_dir() and RUN_RE.match(x.name)), reverse=True)[:60] if runs_home().is_dir() else []:
        r = _json(d / "run.json")
        if isinstance(r, dict) and not r.get("design") and not r.get("air"):  # HERESY 2455: the builder's runs live in its own panel; 3566: the Radio's host's nowhere
            out.append((d, r))
    with H["lock"]:
        live = {k[7:]: dict(v) for k, v in H["jobs"].items() if k.startswith("reader:")}
    rows = []
    for d, r in out:
        job = live.get(r.get("id"))
        if job:
            r.update(status=job.get("status"), waiting=job.get("waiting"), expect=job.get("expect"),
                     elapsed=round(time.time() - job["since"], 1) if job.get("since") else None)
        elif r.get("status") in ("queued", "running") and float(r.get("created") or 0) < LAB_START:   # HERESY 2446: a run of this lab is never «restarted»
            r.update(status="failed", error=STOPPED)
            _write(d / "run.json", r)
        row = {k: r.get(k) for k in ("id", "status", "created", "title", "mode", "split", "tags", "engine", "engine_label", "voice_labels", "card",
                                     "where", "temperature", "top_k", "top_p", "seed", "of", "done", "take", "seconds", "error", "waiting", "expect", "elapsed",
                                     "read_s", "workspace", "tier", "tier_ask", "gen_s", "cer", "rereads", "heard", "hear_error", "lufs",
                                     "tails", "tones", "holes", "level_off", "tail_error", "pauses", "book", "takes", "doc")}   # HERESY 2334, 2335; 2344; 2487
        if isinstance(row.get("book"), dict) and isinstance(row["book"].get("parts"), list):   # HERESY 2344: a book's card says how many parts
            row["book"] = {"title": row["book"].get("title"), "parts": len(row["book"]["parts"])}
        fj = live.get(r.get("id", "") + "~fix")
        row["fixing"] = {"status": fj.get("status"), "piece": fj.get("piece")} if fj else None
        row["fixes"] = len(r.get("fixes") or [])
        row["reread_why"] = reread_why(r)
        row["lang"], row["stress_report"] = r.get("lang"), r.get("stress_report")
        row["chars"] = len(r.get("text") or "")
        row["text"] = (r.get("text") or "")[:400]
        row["hear"] = r.get("hear") is not False         # HERESY 2434: the ear off said on the card; the take's check beside it
        ck = _json(Path(H["outputs"]) / str(r.get("take") or "-") / CHECK_FILE) if r.get("take") else None
        row["check"] = {k: ck.get(k) for k in ("checked", "cer", "flagged_n", "error")} if isinstance(ck, dict) else None
        rows.append(row)
    return {"runs": rows}


def air_sweep():
    """HERESY 3566: what the Radio's host was reading when the lab ended: shown nowhere, wanted by nobody (he reads it again), so its folder goes. A run of
    this very lab is left to who asked for it. The ids deleted."""
    gone = []
    for d in sorted(x for x in runs_home().iterdir() if x.is_dir() and RUN_RE.match(x.name)) if runs_home().is_dir() else []:
        r = _json(d / "run.json")
        if not isinstance(r, dict) or r.get("air") is not True or float(r.get("created") or 0) >= LAB_START:
            continue
        with H["lock"]:
            if "reader:" + d.name in H["jobs"]:
                continue
        shutil.rmtree(d, ignore_errors=True)
        gone.append(d.name)
    return gone


RUN_KEEP_S = 86400                                       # HERESY 2866: a run younger than a day is never taken for an orphan


def run_takes(r):
    """HERESY 2866: every take a run landed: its own, a book's parts (on the book's run and in its "takes")."""
    names = [r.get("take")] + [p.get("take") for p in r.get("takes") or [] if isinstance(p, dict)]
    if isinstance(r.get("book"), dict):
        names += [p.get("take") for p in r["book"].get("parts") or [] if isinstance(p, dict)]
    return {str(n) for n in names if n}


def prune_runs(present, names=None, now=None):
    """HERESY 2866 (the disk inventory of 19.11.2026: reader/runs/ kept the pieces and the joined take of a Narrator take deleted for good,
    nothing pruned them): a run whose takes are all gone for good is deleted (present(name) says a take of that name is in the library or in
    the trash; a take only in the trash keeps its run, so a restore finds it whole). names: the takes just emptied from the trash, their runs
    at once whatever their age; None: the hourly pass over every run, never one younger than a day (RUN_KEEP_S). Never a run in the queue or
    reading (its job or its fix's), a voice builder's run, or a run that never landed a take (a failed or stopped one stays on its card).
    The ids deleted."""
    home, now = runs_home(), now or time.time()
    if not home.is_dir():
        return []
    want = None if names is None else {str(n) for n in names}
    with H["lock"]:
        busy = {k[7:].split("~")[0] for k in H["jobs"] if k.startswith("reader:")}
    gone = []
    for d in sorted(x for x in home.iterdir() if x.is_dir() and RUN_RE.match(x.name)):
        r = _json(d / "run.json")
        if not isinstance(r, dict) or r.get("design") or d.name in busy or r.get("status") in ("queued", "running"):
            continue
        takes = run_takes(r)
        if not takes or (want is not None and not takes & want) or any(present(t) for t in takes):
            continue
        if want is None:
            try:
                age = now - max(float(r.get("created") or 0), float(r.get("ended") or 0), (d / "run.json").stat().st_mtime)
            except (OSError, TypeError, ValueError):
                continue
            if age < RUN_KEEP_S:
                continue
        shutil.rmtree(d, ignore_errors=True)
        if d.exists():
            print(f"[lab] the Reader · run {d.name} of a take gone for good could not be deleted", file=sys.stderr, flush=True)
            continue
        gone.append(d.name)
    return gone


def file(rid, f):
    if not RUN_RE.match(str(rid or "")) or not re.fullmatch(r"take\.wav|piece-\d{3}(?:\.v\d{1,2})?\.wav|cand-[a-d]\.wav", str(f or "")):
        raise ValueError("bad run or file")
    p = runs_home() / rid / f
    if not p.is_file():
        raise FileNotFoundError(f"no {f} in run {rid}")
    return p


def stop(body):
    rid = str(body.get("id") or "")
    with H["lock"]:
        job = H["jobs"].get("reader:" + rid)
    live = bool(job) and jobtable.stop(job, "cancel", "stopping")
    if live and H.get("end"):                            # HERESY 3573: ffmpeg, Whisper, the ear and the worker it started, ended now
        H["end"](job)
    return {"ok": True, "id": rid, "live": live}


# ---------------------------------------------------------------- HERESY 2434: Whisper's check of a take already made
# (Viktor 12.11.2026: «Виспер нужно опцией в Чтеце, если реально у человека треш в его TTS синтезах, или постпроцессингом того же трека»): the
# ear off in the room reads without hearing; a take made so (or any Narrator's take) is heard afterwards. Its audio is never touched: the take
# as it sounds in the Library is cut where each piece of its run sits (p["at"]) and each cut heard against the words the engine was asked to read,
# as the run's own ear does (the letters and the words inserted, dropped or swapped, their times in the take); a take whose run is gone is heard
# whole against its text. The result lies beside the take (whisper-check.json), its line in the take's note, the old line of an earlier check
# replaced. A check that could not hear says so, never a clean take by silence.
CHECK_FILE = "whisper-check.json"
CHECK_HEAD = "🎧 Whisper's check"
CHECK_PAD_S = 0.06                  # the cut reaches this far past each piece's edges (the fades)
CHECK_FLAGS = 24                    # flagged words kept in the file, at most


def _take_of(name):
    """The take's folder in the Library and its request; ValueError for a name that is not a take, or a take that is not the Narrator's."""
    name = str(name or "")
    if not re.fullmatch(r"[\w.\-]{1,200}", name) or name.startswith("."):
        raise ValueError("bad take")
    t = Path(H["outputs"]) / name
    req = _json(t / "request.json", {})
    if not (t / "audio.wav").is_file() or not isinstance(req, dict):
        raise FileNotFoundError(f"no take {name} in the library")
    if not (isinstance(req.get("reader"), dict) or req.get("no_train") and str(req.get("style") or "").startswith("spoken word")):
        raise ValueError("Whisper's check is for a Narrator's take")
    return t, req


def check(body):
    """POST /reader/check {take}: the take heard by Whisper on the processor, its job in the lab's table; its audio untouched."""
    t, req = _take_of(body.get("take"))
    key = "reader:check:" + t.name
    job = {"status": "running", "started": time.time(), "since": time.time(), "label": f"{str(req.get('title') or t.name)[:40]} · Whisper's check",
           "seconds": 0, "gpu": "cpu", "ui": NW.lang_of(body.get("ui"))}   # HERESY 2860: the note's line in the page's language
    with H["lock"]:
        if key in H["jobs"]:
            raise ValueError("this take is being heard now")
        H["jobs"][key] = job
    _go(job, _check_work, (t, req, job), "reader-check")
    _say(f"{t.name} · Whisper hears the take (its audio untouched)")
    return {"take": t.name, "status": "running"}


def check_get(q):
    """GET /reader/check?take=: the check running, or the last one beside the take (none: {"status": "none"})."""
    t, _req = _take_of(q.get("take"))
    with H["lock"]:
        job = H["jobs"].get("reader:check:" + t.name)
        job = dict(job) if job else None
    if job and job.get("status") in ("queued", "running"):   # a job done is read from its file (it is popped a moment after)
        return {"take": t.name, "status": job.get("status"), "label": job.get("label")}
    got = _json(t / CHECK_FILE)
    return dict(got, status="done") if isinstance(got, dict) else {"take": t.name, "status": "none"}


def _check_items(t, req, work):
    """[(wav, words, offset in the take)]: the take cut piece by piece where its run says each sits, or the whole take against its text."""
    import soundfile as sf
    rd = req.get("reader") if isinstance(req.get("reader"), dict) else {}
    run = None
    if RUN_RE.match(str(rd.get("run") or "")):
        run = _json(runs_home() / rd["run"] / "run.json")
    ps = (run or {}).get("pieces") if isinstance(run, dict) else None
    if ps and all(isinstance(p.get("at"), list) and len(p["at"]) == 2 for p in ps):
        x, sr = sf.read(str(t / "audio.wav"), dtype="float32", always_2d=True)
        x = x.mean(1)
        out = []
        for p in ps:
            a = max(0.0, float(p["at"][0]) - CHECK_PAD_S)
            b = min(len(x) / sr, float(p["at"][1]) + CHECK_PAD_S)
            if b - a < 0.2:
                continue
            w = work / f"piece-{p['i']:03d}.wav"
            sf.write(str(w), x[int(a * sr):int(b * sr)], sr, subtype="PCM_16")
            out.append((w, p.get("said") or p.get("text") or "", a, p["i"]))
        return out, run, "pieces"
    return [(t / "audio.wav", str(req.get("lyrics") or ""), 0.0, 0)], run, "whole"


def _check_work(t, req, job):
    import tempfile
    key, hearer, work = "reader:check:" + t.name, None, None
    try:
        work = Path(tempfile.mkdtemp(prefix="check-", dir=str(runs_home())))
        rd = req.get("reader") if isinstance(req.get("reader"), dict) else {}
        items, run, how = _check_items(t, req, work)
        lang = (run or {}).get("lang") or rs.detect(" ".join(i[1] for i in items)) or "en"
        try:
            tag_re = _engine(str(rd.get("engine") or (run or {}).get("engine") or ""))["tag_re"]
        except ValueError:
            tag_re = re.compile(r"\[[^\[\]\n]{1,160}\]")
        secs = sum(float(p.get("seconds") or 0) for p in (run or {}).get("pieces") or []) or 60.0
        hearer = Hearer(lang, tag_re)
        if hearer.error:
            raise RuntimeError(hearer.error)
        for k, (w, words, _a, _i) in enumerate(items):
            hearer.put(k, w, words)
        job["label"] = job["label"].split(" · ")[0] + f" · Whisper's check · {len(items)} piece{'s' if len(items) != 1 else ''}"
        if not hearer.wait(job, timeout=max(HEAR_S * 4, secs * 6)):
            hearer.error = hearer.error or "Whisper did not finish hearing in time"
        tot_e = tot_n = 0
        flags, per = [], []
        for k, (w, words, a, i) in enumerate(items):
            r = hearer.res.get(k) or {}
            row = {"piece": i + 1, "cer": r.get("cer"), "werr": r.get("werr"), "heard": (r.get("heard") or "")[:200]}
            if r.get("error"):
                row["error"] = r["error"]
            if r.get("cer") is not None:
                tot_e, tot_n = tot_e + r["edits"], tot_n + r["letters"]
            for x in r.get("why") or []:
                at = round(a + float(x["t"]), 2) if x.get("t") is not None else None   # the cut starts at a in the take
                flags.append({"piece": i + 1, "kind": x["kind"], "word": x["word"], "heard": x.get("as"), "at": at})
            per.append(row)
        res = {"take": t.name, "checked": int(time.time()), "by": "whisper-large-v3 on the processor", "how": how, "lang": lang,
               "cer": round(tot_e / tot_n, 4) if tot_n else None, "pieces": len(items), "heard": sum(1 for x in per if x["cer"] is not None),
               "flagged": flags[:CHECK_FLAGS], "flagged_n": len(flags), "per_piece": per[:400]}
        if hearer.error:
            res["error"] = hearer.error[:300]
        jobtable.lands()
        _write(t / CHECK_FILE, res)
        _check_note(t, res, job.get("ui"))
        job["status"] = "done"
        _say(f"{t.name} · Whisper's check: " + _check_line(res))
    except Exception as e:                               # noqa: BLE001  said in the file and the log: a check that could not hear is no clean take
        stopped = isinstance(e, H["cancelled"]) or jobtable.gone(job)
        bad = {"take": t.name, "checked": int(time.time()), "cer": None, "error": str(e)[:300]}
        try:
            if not stopped:                              # HERESY 3573: a stopped check leaves the take's note and the check before it as they were
                _write(t / CHECK_FILE, bad)
                _check_note(t, bad, job.get("ui"))
        except OSError:
            pass
        _say(f"{t.name} · Whisper's check " + ("stopped" if stopped else f"failed: {str(e)[:300]}"))
    finally:
        if hearer is not None:
            hearer.close()
        if work is not None:
            shutil.rmtree(work, ignore_errors=True)
        _off_table(key, job)


def _check_line(res, lang="en"):
    """The check in one line, for the log (English) and the take's note (the page's language, HERESY 2860): the letters off, then each word
    flagged with its time in the take."""
    if res.get("cer") is None:
        return NW.w(lang, "checkNot", str(res.get("error") or "nothing scored")[:160])
    s = NW.w(lang, "lettersOff", f"{res['cer'] * 100:.1f}")
    n = res.get("flagged_n") or 0
    if not n:
        return s + ", " + NW.w(lang, "noFlag")
    words = ", ".join(_flag_words(x["kind"], x["word"], x.get("heard"), x.get("at"), lang) for x in res["flagged"][:6])
    return s + ", " + NW.w(lang, "flagged", n, words + (" …" if n > 6 else ""), n=n)


def _check_note(t, res, lang="en"):
    """The check's line at the end of the take's note (an earlier check's line replaced, whatever language wrote it; the note's own words
    kept); in the page's language (HERESY 2860)."""
    cfg = H["config_dir"]()
    try:
        note = str((H["collection"].load(cfg).get("notes") or {}).get(t.name) or "")
        heads = tuple("🎧 " + h for h in NW.check_heads())
        keep = [ln for ln in note.split("\n") if not ln.startswith(heads)]
        line = "🎧 " + NW.w(lang, "check") + " " + time.strftime("%d.%m.%Y %H:%M") + ": " + _check_line(res, lang)
        body = "\n".join(keep).rstrip()
        text = (body + "\n" + line) if body else line
        most = getattr(H["collection"], "TAKE_NOTE_MAX", 6000)   # HERESY 2438
        if len(text) > most:
            text = body[:most - len(line) - 3].rstrip() + " …\n" + line
        H["collection"].collection_post(cfg, Path(H["outputs"]), {"op": "note", "names": [t.name], "text": text})
    except (OSError, ValueError, KeyError) as e:
        _say(f"{t.name} · the check is beside the take, its note not set: {e}")

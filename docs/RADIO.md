# The Broadcaster: a Radio of Your Own

📻 **Hear one:** our own station runs on this very room: [radio.ruachstudio.art](https://radio.ruachstudio.art/).

Your songs, day and night, on an address of your own: up to eight channels, a page for listeners, and a stream any radio player takes. The station needs no other program and no graphics card. It plays the takes you marked or tagged; what plays when, how loud, and how one song passes into the next is done for you.

The Broadcaster is experimental and off as shipped.

## Switch It On

*Engine → Defaults → Radio → Broadcaster*. A room of that name appears in the bar, right of the Librarian, and every take gets headphones. The room opens in a window of its own, at an address of its own: `http://THIS-MACHINE:7780`. In Chrome and Edge the button with the small screen installs it as an app beside the Studio.

The room may be closed. So may the browser, and the laptop may sleep: the station does not live in a window. On Linux it is a third service of the Studio, `ruach-radio`, beside the engine and the lab, so their restarts are not heard:

```
./systemd/install-units.sh
systemctl --user enable --now ruach-radio
```

Without systemd the lab starts it as a process that outlives the lab. On Windows `RuachStudio.exe` keeps it: a Restart spares it, a Stop and a Quit ask first. On a Mac `RuachStudio.command` starts it, and it plays on after the window is closed; `.venv/bin/python lab/radio_keeper.py --stop` takes it off the air.

## Three Questions

The first time, the room asks three things:

1. **What is it called?** The name listeners see.
2. **What is it, and for whom?** A note for yourself, or nothing for now: the songs are not chosen by it yet.
3. **Which songs?** Your gems, fires, stars and likes, as you tick them, with the number of different songs beside it. With no marked song yet, your latest are listed, each with a tick. From the second channel on you can name words of the Style at once, so that each has songs of its own.

Then **Go on the air**. In half a minute the first song sounds, on this computer only, until you open it wider.

## What Goes on the Air

A song may go out when it is tagged with the headphones, or carries one of the marks the channel takes. Some never go out by themselves, and the room says which and why:

- a take sung with a voice adapter that was never published, or with a private name in its recipe or its title; so is one whose recipe cannot be read;
- an imported recording, what is made from one, and a cover: only after you say that you have the right to broadcast it;
- a take whose source was deleted: nobody but you can know whose voice sings in it. *I know who sings here* in the songs' window is asked twice, kept with its day and can be taken back; it never opens a take whose own recipe names a voice that was not published;
- takes you disliked, archived or hid, those in a workspace for blind listening, the Narrator's readings;
- a song that breaks off and stays silent for more than eight seconds, unless you put it on with the headphones. Shorter silences are cut to a pause on the air; the take's file stays as it is;
- a take that sounds for less than twenty seconds: it may be a jingle or an interlude, but no song of the queue.

*Channel → Look through them* lists every song of the channel with its class, and those kept off with the reason. There a song can be heard, go next, become a stand-in, a jingle or an interlude, get a **title for the air** (what listeners read; the take keeps its name), or leave the channel. Type a word, and the rest of the Library answers below: *Play it next* puts such a song on the channel and into the line at one touch.

## The Headphones in the Librarian

On a take's card, under the headphones, stands a dot of each channel's colour: whole where you tagged the take, hollow where a mark of yours brought it. Struck through: it may not go out, and the tip says why. For an imported recording or a cover a click asks for your word about the rights on the spot, and then puts it on.

With one channel a click puts the take on or off. With several it opens the channels, each with a tick. The same is in the take's menu, *Radio ▸*, and for all checked takes at once in the bar above the cards, together with *Next on the air*, *Leave it to its marks* and *Never on the air*. The filter has *On the radio*: all of them, or one channel.

A take you took off a channel stays off, whatever its marks.

## Your Ear Before the Air

Any song in the queue or in the songs' window can be heard first: only you hear it, and the air goes on. A bar appears over the foot with places to jump to (the beginning, the first word, the chorus, the strongest place, the end), ten seconds back or on, and the button with the headphones, *Where it sounds*. There choose another output, and the song plays in your headphones while the air goes on in the speakers. If both share one output, the air falls silent in the room meanwhile, and for nobody else.

Choosing an output works in Chrome, Edge and Firefox on a computer, at `http://127.0.0.1:7780`, on the Studio's own machine. The browser asks for the microphone once, because it names the outputs only then; nothing is recorded. A phone has no such choice: plug in the headphones.

In a song's menu *How it follows …* plays the last seconds of the song before it and the first of this one, joined as the air will join them.

**New songs.** *Channel → New songs* says who waits for your ear: the station's own (as shipped), every new one, or nobody. Those that wait stand under **New songs** above the queue. Enter approves, Backspace puts away, Space plays and stops, the arrows go ten seconds and from song to song. What you put away never goes out and stays in the Library.

## The Room

**At the top** each channel is a tile: what sounds, how many listen, how much is planned ahead, and its switch. Switched off, the song that sounds is played to its end first.

**On the left** what is on the air, how long it has to go and why it was chosen. *Next* passes it over; *I love it* marks it with a like; *Never again* takes it off this channel for good.

**In the middle** the queue: ninety minutes ahead, each song with its reason. Drag a song by its grip, put it next, take it out, or add one of your own. A song marked *ready* is mixed already and stays where it is. The field above the queue seeks a song in it; what is not in the queue answers below, from the channel and from the whole Library, and one touch puts it next. Under the queue lie the **stand-ins**: a dozen songs copied apart, which play when the Studio itself is silent. Forty-five of them carry a night (*More → How often a song returns*).

**On the right** the desk: *Channel*, *Host*, *Sound*, *Page* and *More*, and two needles that show what leaves for the listeners now. Zero stands where the red begins.

**At the foot** the shape of the song and a button to listen here. You hear the air as it leaves the Studio, and nobody counts you among the listeners. Space starts and stops it; 1 to 8 choose a channel.

## How the Songs Take Turns

A **clock**, a list of eight places that repeats, decides how often each class comes:

| class | what it is |
|---|---|
| hit | gems and fires, and what listeners love: back in about three hours |
| regular | likes, tagged songs, new ones that stayed |
| new | your latest: six airings in three days, then the marks and the listeners decide |
| gold | gems and stars older than sixty days |
| jingle | any take you called one |
| interlude | half a minute to a minute with nobody singing, between blocks of songs |

Between them stand gaps: for a title, for other versions of the same song, for a hit. With few songs the gaps shrink by themselves, and under twenty songs there are no classes at all, only a shuffle. A part of the day may have a clock of its own (*More → The clock*).

**Interludes.** *Make an interlude of it*, under a song's three dots, cuts a piece at the bar lines where nobody sings; if the Studio finds none, it asks you from where to where. One comes after every four songs (*More → How often a song returns*; 0 for none), never two short things in a row. The first one you make is set into the queue at once; the songs keep their order.

**Hearts** of listeners move a song a little: never more than twice as often, never less than half. Your own marks outweigh them.

## A Host Between the Songs

*Host → A host speaks between the songs*. Two or three times an hour somebody says a sentence or two: about the song just heard, the one to come, the hour, the station, a line of the song's own words, a greeting to those who are awake. Off as shipped; nothing else has to be set. **Hear him** makes one link now, between two of your songs, for your ear alone.

- **Yours to choose**: his name, his language (as most of the songs, if you say nothing), his voice, his character in a line, how often he speaks, what he may talk about. The character is for the writer: ready phrases stay as they are. Change anything here, and what he has ready is made anew; take back your word for a voice, and nothing read in it stays.
- **A second language, by turns** (2.2.4): *A second language* gives him another of the thirteen, with a name and a voice of its own in it, so that one link is Russian and the next English. A title written in other letters than the second language's he leaves out, and says something else there. *Hear him* gives the other language at every press.
- **His voice** is the Narrator's, so the Narrator must be in the Studio (Engine → Models and LoRAs), with Whisper beside it. The voices that come with the Studio stand in the list. One of your own appears after you say that you may use it on the air. If there is neither a card for him nor the memory to read without one, the switch is grey and says so.
- **His words** are written by the Studio's own writer (Engine → Writer). If it is not there or does not manage, he takes them from phrases written by hand, seventy and more in each of the thirteen languages. A writer in the cloud works only if you set up OpenRouter, choose it here and allow it a sum of dollars a day; the titles and some words of your songs go there then.
- **He invents nothing**: no weather, no news, no sponsors, no names, no stories of how a song was made. A writer's text is refused if it tells the hour, the weather, a number, who wrote the song or how famous it is, and if it is like something said before; the hour is told only by ready phrases, where it is true. No check understands everything: what you do not like, strike. Once an hour he says that the songs are made with AI in Ruach Studio, while the page's line about AI is on. He does not say a title that is only the name of a style or a working name.
- **The music never waits for him.** All is made half an hour ahead, while the Studio does nothing for you: no song, no other work. Whisper hears every reading; if one word is wrong, it is read again, and then thrown away. If the cards are busy, if something breaks, if you change the queue, he is silent there and the next song comes.
- **Where he stands**: between two songs, at their loudness; over the beginning of the next song when nobody sings there for long enough and it is quiet, the music drawn down under him and back.
- *What he said* keeps the last two hundred, and tells why something he had ready was left unsaid. A cross takes one that is still to come out of the queue, and that phrase is never said again. In the queue too he may be taken out like a song.
- **By hours**: a part of the day whose clock has no *host* in its list is without him (*More → The clock*).

The listeners' page says who is at the microphone while he speaks. Over a song's beginning the song keeps its name, its wave and its heart; between two songs there is none of these, for he is no song. The makers of his voice are named under *About this station* where their licence asks for it.

## The Sound

Every song is brought to one loudness, −16 LUFS, and only turned down where its peaks would pass the ceiling. No compressor, no limiter. The next song enters at its full level as the last one rings out.

The **Digital Gateway** gives the way out the colour of tape, a console, a tube, a transformer or vinyl. Its level is matched on your own songs first, so that only the colour changes. The air goes out three seconds late behind it: should the gateway fail or fall behind, the clean sound takes its place before anybody hears it.

## The Page for Listeners

*Page → Open the page*. The channels, a round button, the cover, the title and what kind of song it is in a few words of the listener's own language, a heart, and, where you wish, the words of the song, the style it was sung from and a button for gifts with **your own** address. By night or by day: *How it looks*. *On my phone* shows a QR code: point the phone's camera at it.

- **The wave** under the title is the song's own shape, from its first second to its last. What was heard is lit in the colour of the cover, and where the listener's ear is the wave breathes with the sound: the sound leaves your machine some seconds before it reaches him, and the wave waits for his ear. It cannot be pressed: this is a radio. While the host speaks alone, between songs, and for a song whose shape is not known yet, a line of points stands there and the sound runs along it from the middle; a **ring** round the button then says how far the song is.
- **Style of the track** (*Page → Show the style*, off as shipped): under the words, the Style the song was sung from, as you wrote it, for instrumentals too. The names of adapters, models, files and workspaces are taken out, and a style with a name from the Studio's private list is not shown at all. Switch it off, and it is gone at once, as the words are.
- **Sleep timer**: 15, 30 or 60 minutes, or to the end of the song. The music fades away by itself.
- **Share** gives the page's address, **Another player** the stream's own. In a messenger the address shows a card with your station's name, line and picture.
- **Upcoming**, beside it: the next three songs of the queue, each with what kind of song it is. No hour is named and nothing is promised: a song stands there for certain, bright and with «next» in the channel's colour, once it is mixed, some seconds before it sounds; the others are quieter, for the queue may still change, and one taken off it folds away. Each is asked at the gate as it will be before it airs. While the stand-ins play the list is empty. *Page → Show what comes next* switches it off (on as shipped).
- **Just played**: the last ten songs. For five minutes after a song ended, whoever heard it here for a minute or so may still give it a heart; for who came later the heart is grey and says why. Where you show the words, they open there too. Switch the words off, and they are gone at once from the song on the air, from the last songs and from every open page.
- On a computer Space plays and stops, M turns the sound off, and the volume is remembered. A phone's lock screen shows the song and the cover. Over https the page can be installed as an app under your station's name. Where the browser itself offers AirPlay or Cast, a button for it appears.
- A song without a cover gets a drawn picture that suits its mood; two songs running never share one.
- With JavaScript switched off the page still names the station in the reader's language and gives a plain player.

*Show on the page how many listen*: the number is shown from three listeners up, always, or never. *Never* hides it at every public address. In the state for registers (`status-json.xsl`) the true number stands otherwise.

It asks no other site for anything, sets no cookie and keeps no list of who listens: only how many. The one exception is a counter of visits, if you set one yourself (below). What strangers may read of a song to come is its title for the air, those few words of its style and its cover. What they may read of a song is its title for the air, a few words of its style out of a closed list, its shape, its words and its Style field where you allow them (two switches, both off as shipped), and the model's name if that model is published, which is to say, if the Studio itself can fetch it and its repository is open; any other model is called «YuE2». Beside the model stand its decoder, the sampler and its steps, as in `YuE2-RS-FTW-4.6B-v2 · RS x3 v3.2 · Heun · 64 steps`; a decoder of your own is not named, and what the take does not say is left out.

**The songs' names.** Many a take carries a working name, «Gospel» or «Industrial metal 2». *Page → The songs' names → Look at them* lists those that go out under one, each with what its own chorus or first line would call it. One touch gives the name, one takes it back; nothing is renamed by itself, and the take keeps its own name in the Library.

**For any radio player**: *Copy the address for a player* gives `http://…:8000/CHANNEL/live.mp3`; `.m3u` and `.pls` beside it are for programs that want a file. Titles come with the sound.

**What strangers learn of you**: your picture, a way to reach you and when what plays. All three are yours to fill in or to leave empty; the page shows what is there.

### A Counter of Visits

*Page → A counter of visits* (2.2.4) is for those who want to know how many people open the page, where from and on which channel. Empty, as shipped, the page asks no other site for anything. With Umami, step by step:

1. In Umami: *Websites → Add website*, a name and the address of your station without `https://`, as in `radio.example.org`.
2. *Edit → Tracking code*, and copy the line: `<script defer src="https://umami.example.org/script.js" data-website-id="…"></script>`. A script under another name is just as good.
3. In the Broadcaster: *Page → A counter of visits*, paste it, **Save**. Under the field stands what was understood: whose counter it is, where the script comes from, where the counts go, the website's number. **Clear** takes it away.
4. Open the listeners' page anew: a moment later the visit stands in Umami.

Nobody's sound stops for it; whoever has the page open gets the new counter, or a page without one after **Clear**, when he opens it next; until then his page counts as it did. At the foot of the page the listener then reads «Visits are counted by umami.example.org».

- **What goes there**: what the service's own script sends of any page (its address and title, the site the visitor came from, his language, the size of his screen), and a few words of ours, with the channel's name alone: `radio-play`, `radio-stop`, `radio-channel`, `radio-heart`, `radio-share`, `radio-player`, `radio-gift`, `radio-open-studio`. Umami and Plausible get the word and the channel, GoatCounter and Fathom the word alone, Cloudflare none: it counts the views of the pages and nothing more. The page itself sets no cookie; choose a counter that sets none either, as Umami does.
- **What is kept of the snippet** is the address of its script, the website's number and the settings the service itself knows, never the text you pasted. The page's own rules (Content-Security-Policy) open for that one address and for the one the counts go to, nothing else. If your Umami takes the counts at another address than its script's, say so in the snippet: `data-host-url="https://…"`.
- **Others that will do**: GoatCounter, Fathom, Cloudflare Web Analytics, and Plausible in its older form, `<script defer data-domain="radio.example.org" src="https://plausible.io/js/script.js"></script>`. A snippet with code written into it, such as Google's or Matomo's, is refused: the listeners' page runs no such code, so that nobody can slip any in.
- A counter that is blocked, slow or gone disturbs neither the sound nor the page.
- With a server of your own the counter goes there with the station's other settings; an older `radio_tower.py` there does not know it yet: copy the new one and the folder `public`, as `HOW.txt` says of updates.

A look of your own: put `theme.css`, `logo.svg`, `background.jpg`, `title.woff2` or `text.woff2` into `user/radio/public/`.

## Who May Listen

- **This computer**: as shipped.
- **My network**: every device at home, by this machine's address.
- **Everybody**: whoever reaches the port. Only on Linux 6.7 and later, where the kernel can wall the radio in so that nothing of the Studio is reached through it.

Port 8000 is the usual one for radio, and vLLM's too. If it is taken, the room says who holds it, offers another and saves nothing until you choose. Should another program take it later, the lamp *Page* at the top turns red and says so.

A new port gives the radio new addresses, and a wider or narrower door opens anew: both stop the sound of whoever listens, so the room asks first. *Upload speed of my internet* only counts how many may listen at once; nobody hears you change it.

A firewall on this machine must let in 7780 (the room, for your other devices) and 8000 (the listeners). On Windows and macOS the room opens on that computer alone, so there only 8000.

**Never** put a proxy in front of 7777, 7443, 7780, 7781 or 41870: the Studio trusts its neighbours, and a proxy is one.

### For the World: a Server of Your Own

A small rented server with nginx and Python 3.10 carries the listeners; this machine calls out to it. No door is opened at home, nobody sees your home address, and if the line at home goes, the server plays the stand-ins.

1. Give the server a name in DNS and a certificate for it.
2. *Page → For the world*: type the name, **Make the files**, and take `ruach-radio-edge.tar.gz`. `HOW.txt` in it leads through the server's side.
3. **Make a token**, shown once, and put it on the server.
4. **Send the station there**.
5. **Test the line to it** asks the server; **Look at it from outside** asks the public address, which must answer as the radio and as nothing else.

A hundred listeners are about 13 Mbit/s on the server; from home three channels take 0.4 Mbit/s, however many listen.

### For the World: an nginx You Already Have at Home

If another machine of your house already serves the web, it can stand before the radio by itself; no token and no second tower.

1. Print the nginx file, with the address and the port of the radio on the Studio's machine (*Page* shows the port, 8000 as shipped): `python3 lab/radio_nginx.py radio.example.org elsewhere ADDRESS:8000`. Put it among nginx's sites and point its two certificate lines at yours.
2. *Page*: let the radio be heard at home, not on this machine alone. If the Studio's machine has a firewall, open that one port to that one machine.
3. Tell the station which machine the proxy is, on the Studio's machine: `curl -H 'Content-Type: application/json' -d '{"stream": {"proxy": "ADDRESS-OF-NGINX"}, "sure": true}' http://127.0.0.1:41870/radio/station`. Only that machine's word about who listens is believed then.

Every listener's sound now leaves through your own line, about 0.13 Mbit/s each: set *Upload speed of my internet* to what the line gives, and the station counts its seats by it.

### To Another Station Too

Somebody may carry your station further: a friend's server, or a service that runs Icecast or AzuraCast. *Page → To another station too* sends a channel there as well. He gives you four things: the address, the place on it (mountpoint), a name and a password. *Try the line to it* checks them, the switch is asked twice, and your own radio needs none of it.

There you answer for your songs yourself. Songs made with an adapter (LoRA) or an IRA or IRAE merge stay out of a channel while it is sent elsewhere; the room says how many and which. The other side gets the sound and the titles, and no address of yours but the one this machine calls from.

## Be Found

There are lists where people, apps and kitchen radios look for stations. You write to those you like; the Studio sends nothing by itself. *Page → Be found* shows what is ready, gives every line to copy, and links to each list's own form.

### Step by Step

1. **Open the station to the world** with a name of its own and https (above, *A Server of Your Own*). No list takes a home address.
2. **Fill in** the channel's name, the line under it, what kind of music in a few words of English, a square picture (best 2200 × 2200 or more, with no transparent places), a contact and a schedule. «Music day and night» is a schedule.
3. **Look at the check** in *Be found*: strangers can reach it; the stream answers over https and over plain http, for VLC shows titles only there and old radios know nothing else; nothing is missing.
4. **Let it play for a week.** Most lists look several times; an hour of silence can cost the listing.
5. **Write to them**, one after another, and press *I wrote to it*, so that you know where you stand.
6. **Never change the stream's address afterwards**: apps keep the old one among people's favourites.

Each channel is a station of its own to a list.

### Which Lists

| list | what it is | what it asks |
|---|---|---|
| [radio-browser.info](https://www.radio-browser.info/add) | the open list most free radio apps read: RadioDroid, Transistor, foobar2000, Home Assistant | no account: name, stream, page, country, tags. What stands there is public for good. Add it while the station plays: a stream that never answered is deleted after an hour, one that fell silent after 15 days |
| [Streema](https://streema.com/request/search?type=request) | a site and the app Simple Radio | no account: name, stream, page, city, a picture under 1 MB. One to two days |
| [Radio Garden](https://submit.radio.garden/) | the globe one turns by hand | a page with a schedule and a contact, day and night, songs free for every country |
| [Internet-Radio.com](https://www.internet-radio.com/add/) | an old large list | the *status page* (`…/status.xsl`) and a link back on your page. Its robot expects Icecast: say that yours is the Radio of a Ruach Studio, and ask whether they take it |
| [airable](https://airable.fm/support/content:stations) | the list inside many hi-fi and Wi-Fi radios | a letter: name, page, stream, country and city, slogan, description, genre |
| [vTuner](https://vtuner.com/setupapp/guide/asp/help/suggeststation.asp) | the same for older receivers | a short form |
| [RadioFM](https://appradiofm.com/suggest-station) | an app for phones | nine fields |
| [radio.net](https://radio.zendesk.com/hc/en-us/articles/224884947) | radio.de, .fr, .es | day and night, a page that is no social network, a picture of 2200 × 2200 |
| [Online Radio Box](https://onlineradiobox.com/office/) | a large site | a login first |

Three to think over first:

- [myTuner Radio](https://mytuner-radio.com/broadcasters/new-broadcaster/) wants an account and your signature that you hold every right in every song.
- [TuneIn](https://broadcasters.tunein.com/stations/add) is the way to many speakers and cars, and one choice among others. By its terms it may play its own advertising before and during your music and owes you nothing of it; in the USA it costs money.
- [Amazon Alexa](https://developer.amazon.com/en-US/docs/alexa/rsk/no-code-radio.html) wants a developer account. Then one says: Alexa, play, and your name.

Icecast's own list (dir.xiph.org) takes no form, only a server that reports by itself every few minutes. The Studio does not do that yet. Being in radio-browser puts you into the car as well: Android Auto and CarPlay show the apps of the phone.

### What to Answer

**Is it AI?** Say so first, in every form: «Music day and night, made with AI. No advertising.» None of these lists forbids it as we write (December 2026), but none has promised to take it either, and a station that hides it is the kind that gets thrown out. The tag `ai-generated` is in the genre line for you.

**Whose are the songs?** Yours, when the Studio sang your words. Imported songs and covers play by your word alone: *Be found* counts them, and with one of them in the rotation the promise these forms ask for may not be true. Ask your country's collecting society once whether a station of your own songs needs a licence, and keep the answer.

**Where are you?** Country and city are enough, never your street. The contact will be public: better not your private one.

### How to Keep the Entry Right, and How to Leave

On radio-browser.info anybody may suggest changes. *My stream vouches for its entry* puts a word into the stream itself: the list believes it, and nobody else can change the entry. *Take me off the list* asks the same way to be removed, within some two days. From the others you leave by a letter.

## The Key

Everybody the Studio lets in may look at the room. What reaches the public wants the owner's key. The Studio's own machine has it; another device gets it once, and it opens both the room and the headphones in the Librarian. On the Studio's own machine open the room and press the key at the top (or *More → Devices → Let a device in*): it shows six digits, and the device types them. No channel is needed for that, so the first evening may begin from a laptop. If that machine has no screen, the dialog gives the line to type in a terminal: `ssh HOST curl -s http://127.0.0.1:7780/api/radio/pair`, and the digits stand after `code`.

What changes for strangers, such as who may listen or where gifts go, is asked twice.

## When Something Breaks

| what | what listeners hear |
|---|---|
| the browser is closed, the laptop sleeps | nothing changes |
| the lab or the Studio restarts | nothing changes; the queue goes on, then the stand-ins |
| a file is missing or broken | the next song |
| one channel's air falls | its stand-ins for some seconds, then the air again; the other channels notice nothing |
| the line to your server is cut | the stand-ins there |
| the disk is full | nothing changes; the room says so, and what you change is not saved until there is room |
| the other station you send to falls | nothing changes here; it is called again, within half a minute at first |

Off with no Studio at all: `.venv/bin/python lab/radio_keeper.py --stop`, at once with `--now`.

The logs: `user/radio/run/log/`; with systemd, `journalctl --user -u ruach-radio -f`.

## Open Words

The page says that the music is made with AI, and who sings: `Sung and played by the AI model YuE2 FTW, made with Ruach Studio`; the model's full name stands under the song's, with the decoder, the sampler and the steps, and under *About this station*. Each of these two lines can be switched off; we advise to keep the first. Where a jingle or the host is read by the Narrator, *About this station* says `Built with Fish Audio` in small print, as the licence of his voice asks; this line comes and goes with the voice.

**Rights.** A station of your own songs usually has nothing to report, but that is for the law of your country: ask its collecting society. *More → What sounded* keeps the list of what was played, as CSV. A company needs the licence of the models' authors.

## Not Yet

New songs written and sung for a channel by themselves, your own hardware on the way out, two decks and a microphone, the lists that take a station at one press. Each comes in its own time.

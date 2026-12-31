# WallyOS ↔ wire-pod interface (WallyOS 1.3.4, updated for 1.4.5)

How wire-pod talks to a WallyOS robot for messages and announcements, the back-button option, back-light
packs and the extra sensors. Everything uses what wire-pod already has: its authenticated SDK/gateway
connection to the robot (port 443) and its own HTTP server (port 8080). Nothing here needs Home Assistant
add-ons, JARVIS or a change to the robot's system layer.

Two directions:

| Direction | How | Used for |
|---|---|---|
| wire-pod → robot | gateway `AppIntent` RPC (`/Anki.Vector.external_interface.ExternalInterface/AppIntent`, the SDK's `AppIntentRequest{intent, param}`), with wire-pod's normal SDK token | messages, announcements, spoken replies, settings |
| robot → wire-pod | HTTP `POST http://<wire-pod>:8080/api-sdk/wally_report?serial=<ESN>` (exists) and `POST http://<wire-pod>:8080/api-sdk/wally_event?serial=<ESN>` (new) | settings report, button presses, asleep, battery, CPU and head temperature, notify results |

`<wire-pod>` is the host in the robot's `/data/data/server_config.json` ("chipper"), only when it is a
`.local` name or an IP address. Both POSTs are `Content-Type: text/plain`, body = `key=value` lines (`\n`),
fire and forget (5 s timeout, no retry). wire-pod should answer `200` and ignore keys it does not know.

**Hard limit:** an AppIntent `param` is sent to the engine as a CLAD string with a one-byte length, so it
must be **at most 255 bytes of UTF-8** (and `intent` too). wire-pod must cut longer text itself, at a
character (not byte) boundary, preferably at a word. The robot drops anything it cannot parse.

On a robot without this feature (older WallyOS, other firmware) an unknown intent is ignored and logged
(`UserIntentMap.NoAppIntentMatch`); the RPC still returns `REQUEST_PROCESSING`. Use the `version` and
`features` lines of `wally_report` (below) to decide what to show.

---

## 1. Messages and announcements

### wire-pod → robot

`AppIntent{ intent: "intent_wally_notify", param: "<kind>|<flags>|<text>" }`

| field | values |
|---|---|
| `kind` | `message`: shown on his face screen. `announce`: he says "Announcement from Home Assistant: <text>". `say`: he just says `<text>` (used for button replies such as time and weather; no intro). |
| `flags` | empty, or `urgent` (comma-separated list, unknown flags ignored) |
| `text` | the text, UTF-8, may contain `|`. Control characters are turned into spaces; it is trimmed. Empty text is dropped. |

Examples: `message||Dinner is ready`, `announce|urgent|Front door open`, `say||It's 9:41. 18 degrees and cloudy.`

The whole `param` is ≤ 255 bytes, so text is at most ~240 bytes.

### What the robot does

- **message:** short "hm-hm" sound and a glance up; his two eyes slide together into one letter shape,
  envelope lines are drawn on it, the flap opens and it fills the screen in his eye colour; the text types
  out in black (30 characters a second, blinking cursor) and scrolls up line by line when it is longer than
  4 lines; then it shrinks, splits back into two eyes, blinks and smiles. Drawn by the robot itself (184×96).
  Letters outside plain ASCII are shown without accents (é → e); characters it cannot draw become `?`.
- **announce:** announcement chime, a little hop with a glance left and right and a smile, then his own TTS:
  "Announcement from Home Assistant: <text>", with a gentle eye bob while talking.
- **say:** his own TTS says `<text>`, nothing else.
- No motors are used by any of these (eyes, screen, sound and speech only).

### Rules (robot side)

- Never cuts off a voice command: it waits while the wake word, listening, a voice command or its answer is
  running, and starts afterwards.
- Plays as soon as it arrives, at any hour: if he is asleep, the item wakes him and he wakes gently first.
  `urgent` is accepted but changes nothing. Items wait (in memory only) only while he can't play them: a voice
  command, a physical reaction (cliff, picked up) or low-battery sleep.
- Queue: at most 20 waiting items (the oldest is dropped when a 21st arrives); an item older than 12 hours is
  dropped. Items play one after the other, in order.
- Text is never written to disk (not stored, not logged; the log shows only kind and length).
- A `message` starts with the "hm-hm" sound and him saying "You've got a message. I'll show it on my screen.",
  then the letter. Afterwards he asks "Want me to read it for you?" and listens without the wake word (the
  answer is streamed in GAME mode, `StreamingIntentRequest.mode = RobotMode_GAME`): `intent_imperative_affirmative`
  reads the text out, `intent_imperative_negative` gets "Okay.", silence or anything else and he carries on.
  Not asked while his mics are muted. wire-pod should not send a GAME-mode request that matches
  nothing to its LLM.

### robot → wire-pod (optional to use)

`wally_event` line `notify=<kind>:<result>` with result `done`, `read_aloud` (a message he also read out after
a yes), `dropped` (queue full, too old, or bad request), `interrupted` (a voice command or being picked up cut it
off). Waiting items are not reported until they play.

---

## 2. Back-button single press

Setting `button_press` (double press and long hold stay stock):

| value | single press does |
|---|---|
| `listen` (default) | stock: listens, like the wake word |
| `home_assistant` | robot sends `wally_event` `button=home_assistant`; wire-pod runs the HA script/scene/switch chosen on its page. No feedback on the robot itself (the HA action is the feedback; wire-pod may answer with a `say`). |
| `mute` | toggles microphone mute (same as stock double press off the charger); pressing again unmutes |
| `time_weather` | robot sends `wally_event` `button=time_weather`; wire-pod answers with `intent_wally_notify` `say||<time and weather>` using its own weather setup (time only if no weather is set up). |

While the microphones are muted, `listen`, `home_assistant` and `time_weather` do the stock thing (unmute and
listen); `mute` just unmutes.

---

## 3. Back-light packs

Setting `light_pack`, applied live (within ~2 s, no restart):

| id | name on the page | source / credit |
|---|---|---|
| `wallyos` (default) | WallyOS | WallyOS, on Viccyware patterns |
| `anki` | Anki (original) | Anki Vector original lights (also 1.6/1.7/1.8-rebuild) |
| `wireos` | WireOS | os-vector/wire-os-victor (kercre123, Switch-modder) |
| `viccyware` | Viccyware | The-Viccyware-Group/Viccyware |
| `purplos` | purplOS | purpl-org/purplOS (froggitti) |
| `redos` | redOS | purpl-org/redOS (froggitti) |
| `rainbos` | RainbOS | gamingtimevr/new-victor (RainbOS branch) |
| `claudos` | ClaudOS | Claudix29/claud-os-victor |
| `custom` | Custom | your colour and pattern per state |

Credits for the pages (show under the picker): "Light packs from Anki, WireOS (kercre123, Switch-modder),
Viccyware (The Viccyware Group), purplOS and redOS (froggitti), RainbOS (gamingtimevr) and ClaudOS
(claudix29). GPL-3.0 except the Anki originals." The full table ships on the robot as
`/anki/data/assets/cozmo_resources/config/engine/lights/lightPacks/CREDITS.md`.
Boot colours are not part of the packs (they stay WallyOS's).

### Custom

Setting `light_custom` = a JSON object with any of the states below; each is merged into the stored custom
definition (`persistent/wally/light_custom.json`), so wire-pod can send one or a few states per intent to stay
under 255 bytes. `light_custom=reset` clears it. A state left out uses the WallyOS pack.

```
light_custom={"streaming":{"color":"1FE3C3","pattern":"p040"},"charging":{"color":"A8F03C","pattern":"p017"}}
```

| key | rule |
|---|---|
| `color` | required, `RRGGBB` hex (with or without `#`) |
| `pattern` | required, a pattern id below |
| `color2` | optional `RRGGBB`, used for the "off" half of the pattern; for the colour-swap patterns (marked ⇄) this is the second colour. Without it the off half uses `color`. |

The whole intent is rejected (nothing merged, logged) if any state, key or value is invalid.

| state | when |
|---|---|
| `off` | normal / idle |
| `streaming` | listening |
| `workingOnIt` | thinking |
| `charging` | on the charger |
| `badCharger` | low battery |
| `muted` | microphones muted |
| `offline` | no connection |
| `petting` | being petted |
| `sleeping` | asleep |
| `danceToTheBeat` | dancing to music |
| `meetVictor` | learning a face |

### Pattern ids for Custom (name — credit)

| id | name | | id | name |
|---|---|---|---|---|
| p001 | Off — Anki | | p022 | Soft middle flicker — purplOS |
| p002 | Steady — Anki | | p023 | Reverse chase — purplOS |
| p003 | Shimmer — Anki | | p024 | Ends blink — purplOS |
| p004 | Fill up — Anki | | p025 | Quick chase — purplOS |
| p005 | Top light pulse — Anki | | p026 | Long sweep — redOS |
| p006 | Slow blink — Anki | | p027 | Snappy sweep — redOS |
| p007 | Beat flash — Anki | | p028 | Gentle sweep — redOS |
| p008 | Ripple — Anki | | p029 | Breathe — redOS |
| p009 | Steady, no fade — Anki | | p030 | Colour wave ⇄ — RainbOS |
| p010 | Dim with a flash — Anki | | p031 | Strong middle flicker — RainbOS |
| p011 | Middle flicker — WireOS | | p032 | Fill up, dimmed — RainbOS |
| p012 | Slow alternate — WireOS | | p033 | Colour chase ⇄ — RainbOS |
| p013 | Rare wink — WireOS | | p034 | Very slow breathe — RainbOS |
| p014 | Outer sweep — Viccyware | | p035 | Fade pulse — RainbOS |
| p015 | Soft alternate — Viccyware | | p036 | Half pulse — RainbOS |
| p016 | Chase — Viccyware | | p037 | Slow bounce — ClaudOS |
| p017 | Slow sweep — Viccyware | | p038 | Seesaw — ClaudOS |
| p018 | Fast sweep — Viccyware | | p039 | Slow alternate glow — ClaudOS |
| p019 | Soft steady — Viccyware | | p040 | Running lights — WallyOS |
| p020 | Gentle wave — Viccyware | | p041 | Colour flicker ⇄ — WallyOS |
| p021 | Slow pulse — Viccyware | | p042 | Sleepy pulse — WallyOS |

The same list ships on the robot as `.../lights/lightPacks/patterns/index.json` (`id`, `label`, `credit`,
`twoColours` = true for the ⇄ patterns, where `color2` matters). Each pack ships its `pack.json` (`id`, `name`,
`credit`) in `.../lightPacks/<id>/`. A `light_pack` value is accepted when it is `wallyos`, `custom` or a shipped
pack folder.

---

## 4. Settings: how they are set and reported

**Set** (unchanged mechanism): `AppIntent{ intent: "intent_wally_setting", param: "<key>=<value>" }`.
New keys: `button_press`, `light_pack`, `light_custom` (values above), `habitat` (`on`/`off`, default off:
habitat mode, white lines on the floor are the edge he doesn't drive over; nothing else changes), `styles` and
`sleep_times` (WallyOS 1.3.6, below). Bad values are ignored and logged (`BehaviorWallyScreen.BadSetting`).

**Style switches** (`features` has `styles`): `styles=<groups>`, the groups that are on, comma-separated, any of
`wireos`, `viccyware`, `wallyos` (saved in canonical order). `wireos` (with Vector's own) and `wallyos`
are always on and have no switch: they are added if missing, so only Viccyware can be turned off (WallyOS 1.4.5; before,
WallyOS could be turned off too). Not set = all on (how he always was).
Every clip and sound on the robot belongs to the group it came from (`config/engine/wally_styles.json`, made at build
time by `wallyos/tools/style_map.py`; nothing is shipped twice, so turning a group off brings nothing back):
- an animation group doesn't pick a clip whose group is off, as long as it has another clip (for that mood) whose
  group is on; if it has none, it plays as before, so no behaviour loses its animation. Clips a behaviour plays by
  name (not through a group) play as before;
- a sound moment in a clip with several possible sounds doesn't pick one whose group is off; the others share its
  chance. Only one possible sound, or all of them off: it plays as before. Sounds count as WireOS unless they are
  Viccyware's own or changed by Viccyware, or Wally's own (his sound pack and the extra choices WallyOS added).
Applied within a second, no restart.

**Bedtime** (`features` has `sleep_times`): `sleep_times=HH:MM-HH:MM` (bedtime-wake-up time, 24-hour, in his own time
zone, the two times different) or `sleep_times=off`. Not set = as before (night 21:00-07:00). When set:
- night (for everything that asks "is it night") is from bedtime to wake-up time;
- at bedtime he goes to his charger and sleeps; not while a voice command, an answer or a message is going on, not in
  the first 10 minutes after someone woke him, and only when he is on the ground;
- until the wake-up time he stays in deep sleep: sounds, pokes and the lights coming on don't wake him, and he doesn't
  get up to look for people. "Hey Wally", touching him, picking him up, a timer, the SDK and messages/announcements
  still wake him (then he goes back to sleep 10 minutes later);
- at the wake-up time he gets up (only if he slept during bedtime);
- if he doesn't know the local time, none of this applies.

**Power** (`features` has `power`): `AppIntent{ intent: "intent_wally_power_off" }` and
`AppIntent{ intent: "intent_wally_restart" }` (no param; also the voice commands). He plays his goodbye animation
(power off) or restart animation, writes everything to flash, then powers down (like the back-button power-off) or
reboots. wire-pod should ask before sending them.

**Date and best snake score** (`features` has `show_date` / `snake_best`, WallyOS 1.4.4): `intent_wally_date` and
`intent_wally_snakebest` (voice and app, no param). wire-pod matches their phrases only for robots with the feature.

**Tap game** (`features` has `tap_game`, WallyOS 1.4.7): `intent_wally_tapgame` (voice and app, no param) starts the
cube tap game. wire-pod matches its phrases only for robots with the feature.

**"Okay, I won't"** (`features` has `okay_wont`, WallyOS 1.4.8): `intent_wally_okay` (voice, no param). wire-pod
sends it when a sentence tells him not to do one of his commands ("don't dance", "please never go to sleep"),
instead of nothing or the AI. He nods and says "Okay!".

**Simon says** (`features` has `simon_says`, WallyOS 1.4.8): `intent_wally_simonsays` (voice and app, no param)
starts the game. After each move he listens without the wake word (game mode). In game mode wire-pod answers
`intent_wally_simon_move` with param `move` = `yes:<move>` ("Simon says turn around") or `no:<move>` (just "turn
around"). Moves: `turn`, `spin`, `look_up`, `look_down`, `arms_up`, `arms_down`, `dance`, `sneeze`, `laugh`, `yawn`,
`hello`, `nod`; an unknown move gets a nod.

**Update** (`features` has `update`, WallyOS 1.3.7): `intent_wally_setting` with `update=now` (an action, nothing
is saved). The robot looks for a WallyOS update at once (the hourly check waits a random time up to an hour first),
installs it into the other slot and restarts by himself to finish. Pressed while the hourly check is downloading, that
download carries on and he restarts when it's installed; pressed after the hourly check installed one (it waits for
his next restart), he restarts at once. wire-pod offers it only when `version` is older than the newest release.
Progress comes back in the report as `update=`:
- `idle`: nothing going on (also: up to date, or the last run finished);
- `checking`: started, looking for the update;
- `downloading:<0-100>`: downloading and installing, percent written;
- `restarting`: installed, restarting to finish;
- `blocked:devtools|user|system`: update-engine refuses while `/anki-devtools` (a developer install),
  `/data/data/user-do-not-auto-update` or `/etc/do-not-auto-update` exists; nothing was started;
- `error:<code> <text>`: update-engine's exit code and error (for example 204 = the download failed).

When there is no update file for his version (he already runs the newest release) update-engine logs
"no update available", sets its phase to `up-to-date` and exits 0: not an error.
The robot updates from `https://github.com/bornaradusin/WallyOS/releases/download/diff/<os_version>.ota`; wire-pod
compares `version` with the newest GitHub release (`/repos/bornaradusin/WallyOS/releases/latest`).

**Scan lines** (`features` has `scanlines`, WallyOS 1.3.7): `scanlines=off|faint|light|normal`, how strongly the scan
lines darken every other line of his eyes and of pictures on his face. `normal` = not set = his usual look. Within a
second, no restart.

**Face overlay** (`features` has `face_overlay`, WallyOS 1.3.7): `face_overlay=none|lesbian|gay|bi|trans|pan|frog|all|galaxy|custom`,
a picture shown inside his eyes (the overlays from WireOS: pride flags, a frog, a galaxy); `face_overlay_opacity=10..100`
(percent, default 80). `custom` = `/data/data/customFaceOverlay.jpg`: while it is chosen, the robot fetches
`GET http://<wire-pod>:8080/api-sdk/face_overlay_image?serial=<esn>` every 15 s with If-Modified-Since (a JPEG, at most
256 KB, ideally 184x96; 404 = none) and keeps the newest. Within a second, no restart.

**Wait before startling** (`features` has `startle_wait`, WallyOS 1.3.8): `startle_wait=<seconds>`, 0 to 3 in tenths
(`1.2`), how long he waits after an ordinary sudden sound before he startles and turns to it, in case the sound is the
start of "Hey Wally" (then he doesn't startle at all). `0` = no wait. Not set = 1.2. A loud bang still startles him at
once. Within 5 s, no restart.

**When settings arrive** (WallyOS 1.4.5): the engine takes every `intent_wally_setting` the moment it comes in, not
through his behaviours. So settings also arrive while he is in Deep sleep, rings, or an SDK client has control (OVERRIDE,
DEFAULT or RESERVE), they never wake him, and they don't replace a voice command that is waiting.

**Backup alarm** (`features` has `alarm`, WallyOS 1.4.5): `alarm=none` or `alarm=<unix time>;<volume 1-5>;<max seconds>`
(max seconds 1-7200). One alarm, kept over a restart. wire-pod rings alarms itself and sends the next one (or `none`) as
soon as its own ring has started. If this one is still stored 20 s after its time, he rings by himself: his timer sound
and animation again and again, at that volume, without driving; also without Wi-Fi, in Deep sleep, in Quiet mode (volume
muted, control reserved), in low-battery sleep, and while an SDK client has control. It stops when
- his back is touched or its button pressed, or he hears "Hey Wally" (that works without Wi-Fi, not with his
  microphones off; he doesn't listen for a command after it);
- `alarm=none` or an alarm with another time arrives (Stop and Snooze). The same alarm again changes nothing;
- it has rung for max seconds.

His volume setting isn't changed: it applies again when the ringing ends, and after a restart. An alarm more than max
seconds ago (at least 40 s) is dropped. One he already rang is not rung again when it is sent again. After a restart
without Wi-Fi he can only be on time if his clock kept the time.

**Deep sleep** (`features` has `deep_sleep`, WallyOS 1.4.5): `deep_sleep=off|sleep|on`, kept over a restart. Not set = off.

`sleep`, an add-on to his normal sleep: when, where and how long he sleeps stays as it is, by day and at night, but while he
sleeps, sounds, light and touch (also a poke) don't wake him, also during Bedtime, and he doesn't stir. "Hey Wally", his back
button, a timer, the alarm, the SDK, messages and announcements, being picked up and his wake-up time still wake him, and he
handles a low battery and the charger as always. He still wakes by himself: every hour (every 4 hours when he fell asleep at
night) he looks around quietly, and gets up when he sees someone or has slept enough. As a sound or a touch often ended a
long sleep before that, in this mode he has slept enough after 2 hours, outside the night (21:00-07:00, or Bedtime). So with
no Bedtime set, the morning look-around that wakes him comes at some time between 7:00 and 11:00; Bedtime sets the exact time.

`on`, a permanent switch: he closes his eyes where he is and stays asleep: no "Hey Wally", no reaction to touch, sound,
light or being moved, no stirring, no sounds. After a restart he skips his wake-up animation. Any other value: he wakes up the
normal way. While it is on:
- an SDK client asking for OVERRIDE_BEHAVIORS gets control, and he sleeps again when it lets go; DEFAULT doesn't;
- the backup alarm rings; holding his back button still switches him off;
- with a low battery off the charger he still drives home, and he backs onto the charger again if he loses contact;
- his own timers, messages and announcements wait until he is awake (a message older than 12 hours is dropped), and
  other app intents, such as power off and restart, are not carried out: switch it off first.

**Microphones** (`features` has `mic`, WallyOS 1.4.5): `mic=on|off`, a set, not a toggle: the same as the double press on
his back (sound, back lights, kept over a restart), at once, nothing if they already are. The report shows the real
state, also after a press on his back.

**Listen** (`features` has `listen`, WallyOS 1.4.5): `listen=now` (an action, nothing is saved): he listens as if he had
heard "Hey Wally", whatever `button_press` is; microphones that are off are switched on first. It replaces
`http://<robot>:8889/consolevarset?key=FakeButtonPressType&value=singlePressDetected`: since 1.4.5 the debug web servers
(8887, 8888, 8889) answer only on the robot itself (127.0.0.1).

**Wake word under SDK control** (WallyOS 1.4.5): when he hears "Hey Wally" while an SDK client has control, he listens
(the audio goes to wire-pod as always) and the client gets the `wake_word` event (`wake_word_begin`). A client that
releases control within about 1.5 s frees him to show that he listens and to carry out the command; otherwise he stays
with the client, which gets the command as a `user_intent` event.

**Report** (`wally_report`, existing): sent by the robot when a setting changes (within ~15 s; at once for `alarm`,
`deep_sleep` and `mic`, also when he starts or stops ringing) and every 5 min.
New lines in the body:

```
button_press=listen
light_pack=wallyos
habitat=off
styles=                                                             (empty = all on)
sleep_times=                                                        (empty = not set)
scanlines=                                                          (empty = normal)
face_overlay=                                                       (empty = none)
startle_wait=                                                       (empty = 1.2)
alarm=none                                                          (none, the stored value, or ringing)
deep_sleep=off                                                      (off / sleep / on)
mic=on                                                              (on / off)
face_overlay_opacity=                                               (empty = 80)
update=idle
light_custom={"streaming":{"color":"1FE3C3","pattern":"p040"}}     (compact JSON on one line, {} if none)
version=1.3.7
os_version=3.0.2.125d
features=notify,button_press,light_packs,events,habitat,state_push,styles,sleep_times,power,update,scanlines,face_overlay,startle_wait,show_date,snake_best,tap_game,alarm,deep_sleep,mic,listen,okay_wont,simon_says
```

An empty value means the default (`listen`, `wallyos`).

Versions: show people `WallyOS <version>`, e.g. on the robot page and as the Home Assistant device's software
version. `os_version` is the internal `3.0.2.<N>d` (same as the SDK `os_version`, used by update-engine and the OTA
manifest): for diagnostics only, don't show it as the version.

---

## 5. Sensors for Home Assistant

Already available to wire-pod over the SDK/gateway, no robot change:

| sensor | where |
|---|---|
| battery | `BatteryState` RPC: `battery_level` (1 low, 2 nominal, 3 full), `battery_volts` |
| charging | `BatteryState.is_charging`, or `RobotState.status` & `ROBOT_STATUS_IS_CHARGING` (0x2000) |
| on charger | `BatteryState.is_on_charger_platform`, or `RobotState.status` & `ROBOT_STATUS_IS_ON_CHARGER` (0x1000) |
| touched | `RobotState.touch_data.is_being_touched` (EventStream `robot_state`) |
| picked up | `RobotState.status` & `ROBOT_STATUS_IS_PICKED_UP` (0x8); held: `ROBOT_STATUS_IS_BEING_HELD` (0x10000) |

Note: `robot_state` arrives many times a second on an open `EventStream`; wire-pod should debounce.

New, sent by the robot as `wally_event` lines:

| line | when |
|---|---|
| `asleep=on` / `asleep=off` | the moment he falls asleep / wakes up |
| `temp_c=<int>` | **battery temperature** in °C: the body board's temperature reading (the same as `battTemp_C` and his vitals log line). On Vector 2.0 it is a thermistor at the battery; on the original Vector it is the body-board chip's own sensor, next to the battery. The body board has no other temperature |
| `cpu_temp_c=<int>` | **CPU temperature** in °C, the hottest of the `cpu0-2-lowf` / `cpu1-3-lowf` thermal zones |
| `head_temp_c=<int>` | **head temperature** in °C, from the motion sensor (IMU) chip in his head, updated every 10 s |
| all lines together | at start-up, whenever any temperature moves by 2 °C or more (checked every 15 s), and every 5 min, so wire-pod has values after its own restart. A temperature that can't be read is left out |
| `touched=on/off`, `picked_up=on/off`, `charging=on/off`, `on_charger=on/off` (all four together) | WallyOS 1.3.5+ (`features` has `state_push`): whenever one changes, and every 60 s. Touched stays on 1.5 s after the last touch, picked up 1 s after the last picked-up/held flag (the same debounce wire-pod used on `robot_state`). wire-pod then keeps no `robot_state` stream open for that robot (that stream costs vic-cloud ~15% of a core); it reads the stream again if these stop for 3 min |
| `button=home_assistant` / `button=time_weather` | single press, when that option is set |
| `charger_flicker=1` | the charger contact dropped while he sat still and charging, and came back within the grace minute (WallyChargerGrace). Not sent when he drives off, is picked up or is full. wire-pod counts them on the robot page's Battery card (once a minute at most) |
| `notify=<kind>:<result>` | see section 1 |

Example body: `asleep=off\ntemp_c=31\ncpu_temp_c=61\nhead_temp_c=40`. Name them in Home Assistant as Battery temperature, CPU temperature and Head temperature.

---

## 6. Error cases (summary)

| case | robot behaviour |
|---|---|
| param > 255 bytes | must not be sent (CLAD length is one byte) |
| unknown kind / empty text / bad flags syntax | dropped, logged, `notify=<kind>:dropped` |
| unknown setting key or bad value | ignored, logged |
| bad `light_custom` JSON or unknown state/pattern/colour | whole intent ignored, logged, stored custom unchanged |
| `light_pack=custom` with nothing stored | WallyOS look until states are set |
| wire-pod down or not on the local network | robot's POSTs fail silently; nothing is retried or queued |
| robot without these features | intents ignored; `wally_report` has no `features` line |

## Changing the wire-pod (Bluetooth, WallyOS 1.3.9)

The setup page sends the normal cloud session request with the session token `<session>@<address>`. The address is a
private IPv4 address or `escapepod.local`, with an optional port (443 by default). vic-cloud (`cloud/internal/podswitch`):

1. gets the TLS certificate from that address; it has to be made out to the address and not expired
2. associates with that wire-pod, as a new robot would
3. saves both as `/data/data/server_config.json` and `/data/data/wirepod-cert.crt`, the files wire-pod's SSH setup writes

If a step before the last fails, he keeps the wire-pod he had. No restart is needed. The certificate is trusted because the
owner, paired over Bluetooth, typed the address.

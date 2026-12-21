# WallyOS

WallyOS is custom firmware for the Anki / Digital Dream Labs **Vector** robot. It gives him a warmer, cuter personality:
new behaviours and moods with their own sounds, amber-gold eyes, a solar-charge boot screen, and the wake word "Wally".

It's built on [WireOS](https://github.com/os-vector/wire-os-victor) and brings over the playful features, animations and
sounds of [Viccyware](https://github.com/The-Viccyware-Group/Viccyware), while keeping WireOS's voice, so he can still
answer questions through [wire-pod](https://github.com/kercre123/wire-pod).

## What's new

### Behaviours
Twenty new animations, each with its own sound, mixed in with Vector's own behaviours (none of them replace anything):

| When | What he does |
|---|---|
| **With you** | Peekaboo, gets shy, copies you, tells you you're beautiful (with a giggle), says sweet things ("You make me happy!", "You're my favourite human!"), and sometimes asks for attention: "Pet me!" or "Pick me up, I need some love!" |
| **Exploring** | Sniffs around, gets startled, daydreams, goes on patrol, tidies up, finds treasure, peeks at things curiously |
| **Moods** | A happy wiggle when he's happy, grumbles when he's frustrated, gets lonely when nobody's been around, looks proud when he's confident |
| **Idle** | Hiccups, stretches and yawns |
| **On the charger** | Solar recharge (daytime only) |

Each behaviour has a cooldown, so they stay a nice surprise rather than a routine.

### Sounds
Sixteen new sounds. Six are made new in Vector's style, and ten are remixed from Vector's own sounds (happy tune,
grumble, lonely hello, proud ta-da, sniff, startle squeak, dreamy hum, patrol beep, shy giggle, pick-me chirps).

### Look and feel
- **Amber-gold eyes** by default (you can still pick any colour in the app).
- **Solar charge boot screen** while he starts up.
- **"Wally" wake word** built in, with higher sensitivity. A custom wake word you set yourself still takes priority.
- **Better listening:** saying the wake word again, or pressing his button, while he's answering makes him listen again straight away.

### From Viccyware
Cozmo-style face and eyes, extra reactions, games, singing, performances, behaviour tuning, no snoring at night,
sleeping backpack lights and keepaway fixes. The sound banks are merged so every Viccyware sound plays *and* the
WireOS voice keeps working.

## Requirements

- A Vector with an unlocked (dev) bootloader, running the **WireOS 3.0.2.36d** base.
- A voice server: the standard [wire-pod](https://github.com/kercre123/wire-pod) works as is.
  [My wire-pod build](https://github.com/bornaradusin/wire-pod) adds a local Whisper option and listens until you've
  finished talking.

## Install

Ready-made downloads are coming to [Releases](https://github.com/bornaradusin/WallyOS/releases). Until then, build it yourself:

```sh
git clone --recurse-submodules https://github.com/bornaradusin/WallyOS
cd WallyOS
./build/build-v.sh
```

The first build downloads the toolchain and dependencies and takes 20 to 30 minutes; later builds take a few minutes.

To put it on the robot, put its IP address in `robot_ip.txt` and its SSH key in `robot_sshkey` (both are ignored by
Git, never commit them), run `./build/deploy-v.sh`, then reboot the robot. This replaces only the `/anki` folder;
it doesn't touch the base OS, boot partitions or the robot's identity.

## Source

Everything is on `main`. It starts at WireOS commit `ebf38c28`, the source of the official WireOS `3.0.2.36d`
release, with WallyOS's commits on top. WireOS updates are taken from [WireOS](https://github.com/os-vector/wire-os-victor) directly.

## Credits

- **Anki** and **Digital Dream Labs** created Vector and its original software.
- **[WireOS](https://github.com/os-vector/wire-os-victor)** by Kerigan Creighton (kercre123) and contributors: the base of this project.
- **[Viccyware](https://github.com/The-Viccyware-Group/Viccyware)** by the Viccyware Group (Switch-modder, lrdsnow,
  thommomc and contributors): the features, animations and sounds brought over. Cherry-picked commits keep their original authors.
- **[wire-pod](https://github.com/kercre123/wire-pod)**: the voice server.
- **[wwiser](https://github.com/bnnm/wwiser)** by bnnm: used to inspect Wwise sound banks while merging them.

WallyOS is a hobby project. It is not affiliated with Anki, Digital Dream Labs, the WireOS project or the Viccyware Group.

## License

See [LICENSE](LICENSE) and [LICENSE-README](LICENSE-README), which apply as in WireOS. Third-party components keep their own licenses.

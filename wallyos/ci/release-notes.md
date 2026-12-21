WallyOS @VERSION@ for Anki / Digital Dream Labs Vector: new behaviours, moods and sounds, amber-gold eyes, a solar-charge boot screen and the "Wally" wake word, built on WireOS 3.0.2.36d with Viccyware's personality. See the [README](https://github.com/@REPO@#readme) for everything that's new.

### Before you install
- Your Vector needs an **unlocked (dev) bootloader** and should already run **WireOS**.
- You need a voice server such as [wire-pod](https://github.com/kercre123/wire-pod) (or [this build of it](https://github.com/bornaradusin/wire-pod)).
- Your settings, wake word and robot identity are kept.

### Install
SSH into the robot as root and run:

```sh
update-os https://github.com/@REPO@/releases/download/v@VERSION@/wallyos-@VERSION@.ota
```

It downloads and installs (a few minutes) and restarts by itself. After that, WallyOS keeps itself up to date from this page.

To go back to WireOS, install WireOS's own update the same way.

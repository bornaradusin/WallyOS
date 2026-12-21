### Install

- **Already on WallyOS**: nothing to do. He updates himself from this page.
- **From WireOS**: SSH into the robot as root and run:

  ```sh
  update-os https://github.com/@REPO@/releases/download/v@VERSION@/wallyos-@VERSION@.ota
  ```

  It downloads and installs in a few minutes and restarts by itself.

You need a Vector with an **unlocked (dev) bootloader** that already runs **WireOS**, and a voice server such as [wire-pod](https://github.com/kercre123/wire-pod) (or [this build of it](https://github.com/bornaradusin/wire-pod)). Your settings, wake word and robot identity are kept. To go back to WireOS, install WireOS's own update the same way.

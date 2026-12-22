### Install

- **Any Vector**: open the [WallyOS setup page](https://bornaradusin.github.io/WallyOS/setup/) in Chrome or Edge on a computer or Android phone. It pairs the robot, unlocks it if needed, installs WallyOS and connects it to wire-pod.
- **Already on WallyOS**: nothing to do. He updates himself from this page.
- **From WireOS**: SSH into the robot as root and run:

  ```sh
  update-os https://github.com/@REPO@/releases/download/v@VERSION@/wallyos-@VERSION@.ota
  ```

  It downloads and installs in a few minutes and restarts by itself.

For the SSH install you need an **unlocked (dev)** Vector that already runs **WireOS**. Either way you need a voice server such as [wire-pod](https://github.com/kercre123/wire-pod) (or [this build of it](https://github.com/bornaradusin/wire-pod)). Your settings, wake word and robot identity are kept. To go back to WireOS, install WireOS's own update the same way.

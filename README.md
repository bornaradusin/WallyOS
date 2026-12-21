# WallyOS

WallyOS is a personal custom firmware for an Anki/DDL **Vector** robot named Wally. It builds the `/anki` folder (the robot's personality, behaviours, animations and sounds) on top of [WireOS](https://github.com/os-vector/wire-os-victor), and brings over the playful features, animations and sounds of [Viccyware](https://github.com/The-Viccyware-Group/Viccyware), while keeping WireOS's text-to-speech voice working.

This is a hobby project for one robot. It is not affiliated with Anki, Digital Dream Labs, the WireOS project or the Viccyware Group, and changes are not intended to be sent upstream.

## Goals

- **WireOS as the base:** stable, maintained, and with a working voice, so Wally can still answer questions through [wire-pod](https://github.com/kercre123/wire-pod).
- **Viccyware's personality:** its Cozmo-style face, eyes, reactions, games, singing, performances and behaviour tuning.
- **Both at once:** Viccyware's sound banks dropped the event that plays Vector's voice. WallyOS merges the sound banks so that every Viccyware sound plays *and* the voice keeps working.
- **Wally's own touches:** new original animations and small features of our own.
- **Easy to keep current:** WallyOS's changes sit on top of WireOS as separate commits, so new WireOS releases can be rebased in.

## Status

| Phase | Contents | State |
|---|---|---|
| 1 | Build the WireOS base and deploy it to the robot | Done |
| 2 | Code-only Viccyware features: no snoring at night, keepaway fixes and voice command, sleeping backpack lights, 60 fps support (off by default) | Done, running on Wally |
| 3 | Viccyware eyes, animations, face images and sounds; WireOS fills any gaps; WireOS voice kept on its own sound bus (`wallyos/overlay_assets.sh`) | Done, running on Wally |
| 3b | Wally's own animations and branding | Planned |
| 4 | Viccyware behaviour tuning (sleep, play and idle behaviour) | Planned |

Features that turned out to be in WireOS already (volume mute, CubeDrive, the 24-hour timer) are not duplicated.

## Branches

- **`wall-e`**: the WallyOS branch. It starts at WireOS commit `ebf38c28`, the source of the official WireOS `3.0.2.36d` release, and adds WallyOS's commits on top.
- **`main`**: WireOS's upstream history, kept for rebasing.

## Requirements

- A Vector with an unlocked (dev) bootloader, running the **WireOS 3.0.2.36d** base OTA. The `wall-e` branch targets robot compatibility version **209**; newer WireOS `main` targets 210 and needs a newer base OS first.
- SSH access to the robot as root.
- A Linux machine (x86_64 or arm64) with Docker and Git for building. The build runs as a normal user, not root.

## Building

```sh
git clone --recurse-submodules -b wall-e https://github.com/bornaradusin/WallyOS
cd WallyOS
./build/build-v.sh
```

The first build downloads the toolchain and dependencies into the repository folder and takes 20 to 30 minutes. Later builds take a few minutes.

To start from scratch, delete `_build/` and `generated/`.

## Deploying to the robot

1. Put the robot's IP address in `robot_ip.txt` and its SSH private key in `robot_sshkey` in the repository root. Both files are ignored by Git; never commit them.
2. Run:

```sh
./build/deploy-v.sh
```

This copies the new `/anki` folder to the robot over SSH and restarts its services. It does not touch the robot's base OS, boot partitions or identity partition.

The 60 fps face is built in but disabled. To enable it, create `/data/data/using-60-fps` on the robot and restart its services; delete the file to go back to 30 fps.

## Credits

- **Anki** and **Digital Dream Labs** created Vector and its original software.
- **[WireOS](https://github.com/os-vector/wire-os-victor)** by Kerigan Creighton (kercre123) and contributors: the base of this project.
- **[Viccyware](https://github.com/The-Viccyware-Group/Viccyware)** by the Viccyware Group (Switch-modder, lrdsnow, thommomc and contributors): the features, animations and sounds brought over. Cherry-picked commits keep their original authors.
- **[wire-pod](https://github.com/kercre123/wire-pod)**: the voice server Wally talks to.
- **[wwiser](https://github.com/bnnm/wwiser)** by bnnm: used to inspect Wwise sound banks while merging them.

## License

See [LICENSE](LICENSE) and [LICENSE-README](LICENSE-README), which apply as in WireOS. Third-party components keep their own licenses.

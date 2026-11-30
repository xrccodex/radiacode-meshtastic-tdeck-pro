# Radiacode Field Companion for Meshtastic

I built this on Meshtastic so I could see my Radiacode 110’s readings and share them with a mesh channel from my LILYGO T-Deck Pro. The Radiacode measures radiation and sends readings over Bluetooth LE. The T-Deck displays the dose rate on e-paper, records GPS tracks to microSD and sends readings over LoRa. Meshtastic chats and the node list are still available.

I wanted a fun way to follow the dose rate on a walk, so I added eight characters. Your Boston terrier trots along on screen as you walk and record a GPS track. As the reading climbs, its curious look can turn into a wide-eyed stare.

<p>
  <a href="screenshots/01-home.png"><img src="screenshots/01-home.png" width="210" alt="Home with the Boston terrier and live dose rate"></a>
  <a href="screenshots/05-gps-track.png"><img src="screenshots/05-gps-track.png" width="210" alt="Recording a GPS track with the Boston terrier"></a>
  <a href="screenshots/06-send-to-mesh.png"><img src="screenshots/06-send-to-mesh.png" width="210" alt="Dose rate, position and time ready to send to a mesh channel"></a>
</p>

The r29 screens above show sample readings.

<details>
<summary>More screens and all eight characters</summary>

<p>
  <a href="screenshots/02-character-picker.png"><img src="screenshots/02-character-picker.png" width="165" alt="Character picker"></a>
  <a href="screenshots/03-boston-terrier-portrait.png"><img src="screenshots/03-boston-terrier-portrait.png" width="165" alt="Boston terrier portrait and count rates"></a>
  <a href="screenshots/04-character-stats.png"><img src="screenshots/04-character-stats.png" width="165" alt="Character stats and distance walked"></a>
  <a href="screenshots/07-mesh-queued.png"><img src="screenshots/07-mesh-queued.png" width="165" alt="Mesh report queued"></a>
  <a href="screenshots/08-apps.png"><img src="screenshots/08-apps.png" width="165" alt="Apps"></a>
  <a href="screenshots/09-character-settings.png"><img src="screenshots/09-character-settings.png" width="165" alt="Character settings"></a>
  <a href="screenshots/10-sensitivity.png"><img src="screenshots/10-sensitivity.png" width="165" alt="Sensitivity profiles"></a>
  <a href="screenshots/11-keyboard-light.png"><img src="screenshots/11-keyboard-light.png" width="165" alt="Keyboard light and dose flash settings"></a>
  <a href="screenshots/12-radiacode-settings.png"><img src="screenshots/12-radiacode-settings.png" width="165" alt="Radiacode settings"></a>
</p>

<p>
  <a href="screenshots/characters/shoebill-smile.png"><img src="screenshots/characters/shoebill-smile.png" width="165" alt="Shoebill after a pat"></a>
  <a href="screenshots/characters/boston-terrier-smile.png"><img src="screenshots/characters/boston-terrier-smile.png" width="165" alt="Boston Terrier after a pat"></a>
  <a href="screenshots/characters/raccoon-smile.png"><img src="screenshots/characters/raccoon-smile.png" width="165" alt="Raccoon after a pat"></a>
  <a href="screenshots/characters/scout-robot-smile.png"><img src="screenshots/characters/scout-robot-smile.png" width="165" alt="Scout Robot after a pat"></a>
  <a href="screenshots/characters/doom-guy-smile.png"><img src="screenshots/characters/doom-guy-smile.png" width="165" alt="Doom Guy after a pat"></a>
  <a href="screenshots/characters/alien-smile.png"><img src="screenshots/characters/alien-smile.png" width="165" alt="Alien after a pat"></a>
  <a href="screenshots/characters/gecko-smile.png"><img src="screenshots/characters/gecko-smile.png" width="165" alt="Gecko after a pat"></a>
  <a href="screenshots/characters/bat-smile.png"><img src="screenshots/characters/bat-smile.png" width="165" alt="Bat after a pat"></a>
</p>

</details>

**Hardware disclaimer.** The only hardware I’ve tried this project on is my own **LILYGO T-Deck Pro V1.0** paired with my **Radiacode 110**. Other boards, revisions and detectors are untested, including the 102, 103 and 103G recognized by the code. The picker hides devices it can identify as Zero or RC-410. For **r29** specifically, the release records a successful build and tests on a computer. An on-device test of that exact binary hasn’t been documented.

## How I flashed my T-Deck

As a vibe coder, I found the Meshtastic Web Flasher the easiest way to flash my T-Deck. I connected it over USB, chose the T-Deck Pro as the target, and used the custom firmware upload under **Select Firmware**. I selected my local `.bin` file and clicked **Flash → Update**. [Meshtastic Web Flasher](https://flasher.meshtastic.org/)

The r29 file is [tdeck-pro-v1.0-r29-update.bin](./tdeck-pro-v1.0-r29-update.bin?raw=true). It’s an application update for a T-Deck Pro V1.0 that already has a compatible Meshtastic bootloader and partition layout.

## Readings and GPS tracks

**Devices** lists nearby detectors by ID and shows Bluetooth signal strength in dBm. **Home** shows the current dose rate in **µSv/h**. The companion’s portrait also shows counts per second (CPS) and counts per minute (CPM). The character smiles when you pat it.

**GPS Track** records fresh readings with GPS fixes and saves the walk as a `.rctrk` file in `/tracks/` on a writable FAT32 microSD card. After an interruption, **Recover track** can recover points already written to that card.

## Mesh reports

**Send to mesh** sends the reading on the screen to the selected channel as a regular Meshtastic text message. Each report includes the dose rate, detector model, T-Deck GPS coordinates and the UTC time when the T-Deck received the reading. Here’s an example with illustrative values.

```text
CYLMS | 0.120 µSv/h | Radiacode 110 | 34.68000, 33.04000 | 2026-11-29 12:34:56 UTC
```

`CYLMS` is a fixed prefix in r29. The coordinates change with the GPS fix. Sending requires a fresh reading, a valid position and time, and an available channel. **Queued** means the local node accepted the message. **Mesh relay confirmed** means a relay acknowledged it. Auto-send is off by default and offers intervals of 5, 15 or 30 minutes.

## Characters and keyboard alerts

**Apps → Character** has eight companions. Each keeps its own days together, pats, highest dose rate and distance walked during recorded GPS tracks. The heart on the portrait opens that character’s stats.

**Sensitivity** controls when the character’s expression changes. The keyboard is the only physical dose alert in r29. With **Dose flash** enabled, it flashes twice at the third threshold. Three fresh readings below it rearm the alert. The detector keeps its own alarm settings.

| Profile | Curious (µSv/h) | Alert (µSv/h) | Wide-eyed (µSv/h) |
| --- | ---: | ---: | ---: |
| Low | 1.00 | 10.00 | 30.00 |
| Medium | 0.50 | 5.00 | 20.00 |
| High (default) | 0.15 | 0.30 | 0.60 |
| Very High | 0.10 | 0.20 | 0.40 |

## Credits and source

- **Meshtastic** provides the base firmware, LoRa messaging, channels and routing. The r29 source archive contains a patch against Meshtastic **2.7.26**, pinned to commit `54e0d8d`. [Upstream commit](https://github.com/meshtastic/firmware/commit/54e0d8d0ab2ff56b3a9ce967e53f79e49af560fb)
- Special thanks to **HighWay777** for publishing **RadiaCode-Spectrometer**. Their project pairs a Radiacode 110 with an ESP32-S3 over Bluetooth LE and displays the live gamma spectrum on a touchscreen. [HighWay777/RadiaCode-Spectrometer](https://github.com/HighWay777/RadiaCode-Spectrometer)
- **Markus Geiger** wrote the Arduino Radiacode library that the BLE port is based on. His project credits **cdump’s Python library** as a protocol reference. [Arduino library](https://github.com/mkgeiger/RadiaCode) · [Python protocol reference](https://github.com/cdump/radiacode)
- **LILYGO** publishes the T-Deck Pro board documentation and schematics. [T-Deck Pro hardware reference](https://github.com/Xinyuan-LilyGO/T-Deck-Pro)

I used AI assistance to develop the T-Deck integration and its tests. The patch adds the Radiacode screens, companions, track recorder and mesh reports. Meshtastic and the integration patch are distributed under GPL-3.0. The BLE port retains the MIT notice from Markus Geiger’s library. Both notices are in the source archive as `LICENSE-Meshtastic` and `LICENSE-RadiaCode`.

## Release checks

The host tests exercise BLE packet parsing, GPS track export and recovery, mesh message formatting and queue handling, screen rendering, and keyboard flash timing using simulated inputs and outputs. The source archive, [tdeck-pro-r29-source.zip](./tdeck-pro-r29-source.zip?raw=true), includes `build.log`, `tests.log`, `display-test.log` and `image-verification.txt`. Its `build-info.json` records `hardware_tested: false` for the r29 image.

SHA-256 for the update file is `6a447b3b97f9572bc6ef9b79b8939cfe567e6b058a1e7115dffa8fb753f5b85e`.

<p align="center"><img src="docs/images/listening.jpg" alt="IRIS IMAGE listening: the received audio drawn as an iris" width="860"></p>

# IRIS IMAGE

**Send and receive pictures by amateur radio, in the spirit of SSTV (slow-scan television), with a modern signal, the structure of a real QSO and a simple interface.**

[![Latest version](https://img.shields.io/github/v/release/ax25/iris-image?label=download)](https://github.com/ax25/iris-image/releases/latest) ![Windows 10 and 11](https://img.shields.io/badge/Windows-10%20%7C%2011-blue) [![GPL-3.0](https://img.shields.io/badge/licence-GPL--3.0-green)](LICENSE)

### [⬇ Download the installer for Windows](https://github.com/ax25/iris-image/releases/latest)

Install it once. After that, the program tells you when there is a new version, downloads it and updates itself.

IRIS IMAGE is an experiment by **EA3GNU**. The idea: what would SSTV look like if it were designed today? A 640 x 480 colour picture in 30 or 60 seconds through a normal SSB radio, with callsigns, reports and replies handled by the program, much as WSJT-X does for FT8.

## The same radio signal, two modes

![The same picture through the same simulated HF channel: Martin M1, noisy and torn, and IRIS-60s, clean](docs/images/comparison.jpg)

*Simulation: same peak power, 5 dB SNR in 2.5 kHz, moderate HF fading (two paths 1 ms apart, 0.5 Hz of Doppler spread). Martin M1 is given perfect line sync.*

| | Classic SSTV (Martin M1) | IRIS-30s | IRIS-60s |
|---|---|---|---|
| Picture | 320 x 256 | 640 x 480 | 640 x 480 |
| Time on the air, picture only | 114 s | 30 s | 60 s |
| Bandwidth | about 2.5 kHz | about 2.6 kHz | about 2.6 kHz |
| Weak signal | more and more snow | blurs gently | blurs gently |
| Callsign, locator, report | written on the picture | protected digital data | protected digital data |
| Lowest SNR it decodes reliably, simulated (peak power, 2.5 kHz) | always shows something | about 0 dB | about -3 dB |

It is **not compatible** with SSTV programs such as MMSSTV, QSSTV or EasyPal: both stations need IRIS IMAGE.

## What it does

- **A QSO, not just a picture.** Every picture carries who sends it, who it is for, locator, power, picture number and report. Call CQ, reply, send a report, or ask for a repeat.
- **A log you read at a glance.** Green: calling CQ. Red: for you. Yellow: sent by you. The SNR in big numbers, with distance and bearing.
- **Repeats add up.** If the same picture arrives twice, both receptions are combined into a better one.
- **It fades gracefully.** The picture is sent as analogue values over OFDM: there is no cliff where everything is lost, and you can join late.
- **A picture editor inside.** Crop, 20 text styles, effects, frames, templates, and the other station's picture in a corner.
- **It listens all the time**, and finds pictures in recordings too (WAV, MP3, M4A, OGG, FLAC).
- **It never transmits by itself.** Only the orange button does.

| Reading a reply | Answering it |
|---|---|
| ![A received picture with its data](docs/images/received.jpg) | ![The editor, with the other station's picture in a corner](docs/images/reply.jpg) |

## Getting started

1. Download `IRIS-IMAGE-Setup-x.y.z.exe` from the [latest release](https://github.com/ax25/iris-image/releases/latest) and run it. It does not need administrator rights.
   The installer is not signed with a paid certificate, so Windows may show *Windows protected your PC*: choose **More info**, then **Run anyway**. Every release lists its SHA-256 so you can check the file.
2. In **Settings**, write your callsign and choose the audio from and to the radio, and how to key it: TCI (Thetis, ExpertSDR), Kenwood CAT, Hamlib, a serial RTS/DTR line, or VOX.
3. On the radio: **USB**, a transmit filter from 250 to 2750 Hz, and no compressor or equaliser.
4. Press **Receive** and listen, or choose a photo in **Transmit** and call CQ.

The [user guide](docs/USER_GUIDE.md) explains everything.

There is no agreed calling frequency yet. Follow your band plan, stay within the segments for wide modes (2.7 kHz), listen first, and do not cover SSTV contacts in progress.

## State of the project

It is experimental. It has been received on the air on 20 m, with 5 W, through a remote web receiver, but the figures above come from simulations and there have been few real contacts. **On-air reports are very welcome**: [open an issue](https://github.com/ax25/iris-image/issues) with the band, the distance and, if you can, a recording. The signal format may still change; if it does, the release notes will say so.

## How it works

49 carriers between 300 and 2700 Hz (OFDM, 24 ms symbols). A digital header with strong error correction carries the callsign and how the picture is packed. The picture itself is turned into frequencies, as JPEG does, but the values travel as **analogue amplitudes**: the big shapes get more power and are repeated, so noise turns into a little grain instead of lost blocks. The full description is in [docs/SIGNAL_FORMAT.md](docs/SIGNAL_FORMAT.md), for anyone who wants to write another decoder.

## Updates and privacy

The program asks GitHub, at start and every six hours, for the number of the latest release. It sends no callsign and nothing about your station. A new version is downloaded in the background, checked against the SHA-256 published by GitHub, and installed when you close the program or press **Restart and update**. The version in use is always visible at the top right. You can turn this off in the **About** window. There is no other Internet traffic, telemetry or account.

## Run it from the source code

Windows, with Python 3.12:

```
git clone https://github.com/ax25/iris-image
cd iris-image
pip install -r requirements.txt
python app.pyw
```

Run everything from the root folder. Settings, pictures and designs go to `datos/`, and the program does not update itself. The comments and file names in the code are in Spanish.

| Folder | What is in it |
|---|---|
| `app.pyw`, `web/` | the window: `app.js` log and replies, `editor.js` editor, `efectos.js` styles, effects and frames |
| `iris/` | the program: `modem.py`, `ficha.py`, `aviso.py`, `peticion.py` and `limpieza.py`, the signal; `motor.py`, sound, receiver, transmitter and log; `equipo.py`, radio control; `actualiza.py` and `version.py`, updates |
| `tests/` | `python -m tests.prueba_app` runs the tests with fake radios and never transmits (it needs `requirements-dev.txt`); add `ventana` to open the interface in the browser |
| `simulation/` | simulated HF channels and the comparison with Martin M1: `python -m simulation.compara 60` |
| `installer/` | `python installer/fabrica.py` builds the installer; `publica.py` releases it |
| `docs/` | user guide, signal format and how to release |

## Licence

[GNU GPL 3](LICENSE). It comes with no warranty. You are responsible for transmitting according to your licence and the rules of your country.

---

*Keywords: SSTV, slow-scan television, digital SSTV, ham radio, amateur radio, image transmission over HF, OFDM, Martin M1, Scottie, MMSSTV, QSSTV, EasyPal, HamDRM, weak signal, WSJT-X style QSO, Thetis, TCI, Hermes Lite 2.*

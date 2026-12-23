# paraSynth

A desktop synthesiser with digital oscillators and a true analog path. An XMOS XU316 makes the sound, an RP2350 runs the panel, sequencer and MIDI, and four identical voice cards carry the analog filters and amplifiers.

- 4 analog voices, each with two filters
- 60 knobs, 6 encoders, 16 lit step buttons, a 2.8 inch screen
- MIDI in, out and thru, USB to a computer, a USB socket for a controller
- CV, gate, clock, expression and sustain sockets
- 9 board designs, each under 100 x 100 mm, joined by ribbon cables

**Status: designed and checked in software. Nothing has been built or powered yet, and there is no firmware.** Build one voice card first.

## Where things are

| Path | What it is |
|---|---|
| [hardware/](hardware/README.md) | Boards, cables, pin map and firmware notes |
| `hardware/<board>/fab/` | Files to send to the board factory |
| [hardware/order-list.csv](hardware/order-list.csv) | Every part for one synth, with LCSC codes |
| [hardware/mechanical/](hardware/mechanical/) | Panel drawing and dimensions |
| [docs/](docs/superpowers/) | Design document and voice card plan |

The boards are KiCad 10 projects written by the Python scripts in each `gen` folder and in `hardware/lib`. Tracks were routed with Freerouting.

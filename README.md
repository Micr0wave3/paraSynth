# paraSynth

![The assembled synth, seen from the front](docs/images/synth.png)

A desktop synthesiser with digital oscillators and a true analog path. An XMOS XU316 makes the sound, an RP2350 runs the panel, sequencer and MIDI, and four identical voice cards carry the analog filters and amplifiers.

- 4 analog voices, each with two filters
- 50 knobs, 6 encoders, 16 lit step buttons, a 2.8 inch screen
- MIDI in, out and thru, USB to a computer, a USB socket for a controller
- CV, gate, clock, expression and sustain sockets
- 9 board designs, each under 100 x 100 mm, joined by ribbon cables

**Status: designed and checked in software. Nothing has been built or powered yet. The firmware is part done and makes no sound yet:** see [firmware/](firmware/README.md). Build one voice card first.

## Pictures

Computer renders; no real unit exists yet.

| Panel | Back |
|---|---|
| ![Panel from above](docs/images/panel.png) | ![Rear sockets](docs/images/back.png) |

### Boards

Some 3D models are simplified shapes, made by `hardware/lib/models.py` for parts KiCad has no model for.

| | | |
|---|---|---|
| <a href="hardware/voice-card/"><img src="hardware/voice-card/render-top.png" alt="Voice card (4 needed)" width="260"></a><br>Voice card (4 needed) | <a href="hardware/digital-board/"><img src="hardware/digital-board/render-top.png" alt="Digital board" width="260"></a><br>Digital board | <a href="hardware/audio-board/"><img src="hardware/audio-board/render-top.png" alt="Audio board" width="260"></a><br>Audio board |
| <a href="hardware/power-board/"><img src="hardware/power-board/render-top.png" alt="Power and MIDI board" width="260"></a><br>Power and MIDI board | <a href="hardware/sockets-board/"><img src="hardware/sockets-board/render-top.png" alt="Pedal, clock and CV sockets" width="260"></a><br>Pedal, clock and CV sockets | <a href="hardware/screen-board/"><img src="hardware/screen-board/render-top.png" alt="Screen and encoders" width="260"></a><br>Screen and encoders |
| <a href="hardware/knob-board/"><img src="hardware/knob-board/render-top.png" alt="Knob board (6 needed)" width="260"></a><br>Knob board (6 needed) | <a href="hardware/function-board/"><img src="hardware/function-board/render-top.png" alt="Function buttons" width="260"></a><br>Function buttons | <a href="hardware/step-board/"><img src="hardware/step-board/render-top.png" alt="Step buttons (4 needed)" width="260"></a><br>Step buttons (4 needed) |

## Where things are

| Path | What it is |
|---|---|
| [hardware/](hardware/README.md) | Boards, cables, pin map and firmware notes |
| `hardware/<board>/fab/` | Files to send to the board factory |
| [hardware/order-list.csv](hardware/order-list.csv) | Every part for one synth, with LCSC codes |
| [hardware/mechanical/](hardware/mechanical/) | Panel drawing and dimensions |
| [firmware/](firmware/README.md) | Programs for the two processors, with their tests |
| [docs/](docs/superpowers/) | Design document and voice card plan |

The boards are KiCad 10 projects written by the Python scripts in each `gen` folder and in `hardware/lib`. Tracks were routed with Freerouting.

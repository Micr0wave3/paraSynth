# paraSynth firmware

Written against the board designs and tested on a PC. **None of it has run on real hardware yet.**

| Folder | What it is | State |
|---|---|---|
| `core/` | Shared code with no pins in it: sound engine, envelopes, sequencer, controls, MIDI, the link between the two chips | Tested on a PC |
| `rp2350/` | Program for the RP2350B: panel, screen, lights, MIDI, power-up and muting | Builds; tested on a simulated board, except the screen drawing |
| `xmos/` | Program for the XU316: pins, clocks and threads around `core/chip.c` and `core/engine.c` | Not started. Needs the XMOS XTC tools (`xcc`), not only their VS Code extension |
| `test/` | Tests for `core/`, and the simulated board | |
| `tools/gen_hw_map.py` | Writes `core/hw_map.*` (pins, knobs, buttons) from the board designs | |

**There is no sound until the XMOS program exists.** The RP2350 keeps the outputs muted and shows "Starting sound chip".

## Test

`sh test/run.sh` needs gcc, CMake and Ninja. After changing a board, run `python tools/gen_hw_map.py`; with `--check` it only reports whether the map is out of date.

## Build and load the RP2350

With the Raspberry Pi Pico SDK 2.x and its Arm compiler, from `rp2350/`:

    cmake -B build -G Ninja -DPICO_SDK_PATH=<path to the SDK>
    cmake --build build

Load `build/parasynth.elf` through the 3-pin debug plug. Or hold BOOT at power-up and copy `build/parasynth.uf2` over the USB host socket with an A-to-A cable.

## What works in the code

- 4 voices shared by 4 tracks. MIDI channels 1 to 4 play tracks 1 to 4; other channels play the chosen track.
- Oscillators A and B with sync and FM, two filters per voice, 3 envelopes, 2 LFOs, glide, filter modes and routing.
- Sequencer: 4 tracks of up to 64 steps, with chance, repeats, live recording and knob settings stored per step.
- Clock from MIDI, the clock socket or the tempo encoder. Clock, gate and pitch CV outputs follow the sequencer and track 1.
- Outputs stay muted until power, link, audio clock, volume chip and codec have all reported in. Any of them failing mutes again.

| Control | What it does |
|---|---|
| Step button | Tap: step on or off. Hold and turn a knob: store that knob for the step. Hold and play a key: store the note |
| Encoder 1, 2 | Tempo (with Shift: fine), track length |
| Encoder 3 to 6 while holding a step | Note, velocity, chance, repeats |
| Knob after changing track | Waits until it passes the stored value, then takes over |

## Not there yet

Delay and reverb, arpeggiator, presets and SD card, menu, calibration, MIDI out, expression pedal, and keyboards on the USB host socket. Until filters are calibrated, cutoff and tuning of the analog side are only nominal.

## Knob boards

All six are the same. Bridge one solder jumper on each, by where it sits:

| Jumper | Position | Knobs |
|---|---|---|
| 0 | 1T | Oscillators A and B |
| 1 | 2T | FM, ring, noise, detune, blend, width, feedback |
| 2 | 4T | Effects, glide, input, volume |
| 3 | 1L | Filters 1 and 2, drive |
| 4 | 2L | Envelopes 1 and 2 |
| 5 | 3L | Envelope 3, LFOs |

## Check on the first panel

- Encoders: if one click counts as two or none, change `ENC_STEPS_PER_CLICK` in `core/panel.h`.
- Screen upside down: change `DIRECTION` in `rp2350/src/lcd.c`.

## The link

The RP2350 is SPI master on LNK_*, mode 0, 10 MHz, one 64-byte frame each way about every millisecond. `core/link.*` is used on both sides.

## What the XMOS program has to do

`core/chip.*` holds the parts that need no hardware; the simulated board already runs them.

- Tile 0, link thread: `chip_reply` before each frame, `chip_receive` after it, and `chip_idle` on a timer. Pass the messages on to tile 1.
- Tile 0: call `chip_clocks` when the codec clocks start or stop. The RP2350 keeps the outputs muted until it hears this.
- Tile 1, every 16 samples: `engine_message` for what has arrived, then `engine_prepare`, then `engine_voice` once per voice on four threads.
- `slots_to_sound` and `sound_to_slots` convert to and from the codec's eight 32-bit slots. `cv_words` and `cv_nibbles` make the bits for the voice cards.

Not measured yet: whether one voice fits in one thread. The limit is 333 microseconds per block.

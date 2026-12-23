# paraSynth: hardware design

Date: 2026-12-23. Status: approved 2026-12-23. Amended the same day: boards under 100 x 100 mm joined by cables, and a 3D-printable case added, both at your request.

Tags used below: **[you]** you chose this. **[call]** my decision, change it if you disagree. **[DS]** read from the manufacturer's datasheet. **[est]** my estimate. **[check]** not verified yet, and must be before the part goes on a board.

## 1. Intent

A desktop hybrid synthesizer for your own use. An XMOS xcore.ai generates complex digital sound, and real analog circuitry filters and shapes each voice. It has no keyboard and is played from an external MIDI controller or its own sequencer.

### Goals

- 4 voices, each with its own analog filters and VCAs **[you]**
- Two different analog filters per voice, usable in series, parallel or stereo **[you]**
- Digital oscillators only; no analog oscillators **[you]**
- Feedback between the analog and digital sides, and self-calibration **[you]**
- External audio through the filters and effects **[you]**
- About 45-50 knobs, a few encoders with a screen, 16 lit step buttons **[you]**
- 5-pin MIDI in/out/thru, USB host for keyboards, USB to a computer **[you]**
- Factory-assembled boards, with you soldering knobs, jacks and switches **[you]**
- Every board under 100 × 100 mm, joined by cables **[you]**
- A 3D-printable case that holds everything **[you]**

### Not in this project

- Firmware. The boards make no sound without it. It is a separate project after the boards.
- Built-in keyboard, touch strips, microphones, analog oscillators, individual voice outputs.

### What would make this a failure

- An analog mistake that forces the whole instrument to be remade.
- Digital noise audible in the output.
- Loud pops or full-volume output at power-on.
- A board that cannot be tested in stages.

## 2. Approaches considered

| Approach | Trade-off |
|---|---|
| **A. Panel + main electronics + 4 identical voice cards (chosen) [you]** | An analog fix means redoing only a small card, and one voice can be tested first. Costs more connectors and a taller case. |
| B. Panel + one main board holding all voices | Slimmer, but a voice mistake is repeated four times on an expensive board. |
| C. One large board | Fewest parts, but any mistake means redoing everything, and digital noise sits next to the filters. |

## 3. System overview

```
 MIDI in/out/thru --+                  +-- knobs, buttons, LEDs, screen (panel)
 USB host ----------+--> RP2350 <------+-- microSD (presets, wavetables)
                           |
                     SPI + UART
                           |
 USB to computer ----> xcore.ai <==TDM==> PCM3168A codec
                        |     |            |  8 outs: stereo pair to each voice
                        |     |            |  6 ins: 4 voice returns + stereo ext in
                        |     |            v
                        |     +--SPI--> [voice card] x4 --> analog L/R mix --+
                        |                                                    +--> volume --> outputs
                        +--I2S--> effects DAC ------------------------------ +
```

- The dry sound stays analog from the filters to the output. Digital effects are added in parallel. **[call]**
- The xcore.ai does all audio, envelopes, LFOs and control-voltage updates. The RP2350 does the panel, MIDI, USB host and storage. **[call]**

## 4. Voice card (4 needed, order 5)

### 4.1 Signal path

```
codec A --> receiver --> FILTER 1: SSI2144 ladder ----+--> VCA --> L
                                  |                   +--> VCA --> R
                            series switch
                                  v
codec B --> receiver ----------> (+) --> FILTER 2: SSI2164 multimode --> mode switches
                                                                            |
                                                      L <-- VCA <-----------+
                                                      R <-- VCA <-----------+
L + R --> summed and scaled --> codec input (feedback and calibration)
```

Per card: one SSI2144 and two SSI2164. The second SSI2164 provides the four output VCAs.

- **Parallel:** series switch off, both filters panned to centre.
- **Stereo:** series switch off, filter 1 panned left and filter 2 right.
- **Series:** series switch on, filter 1's direct VCAs closed.
- Blends of these work too, because the four VCAs are independent.

### 4.2 Filter 1: SSI2144 4-pole low-pass

Based on Figure 1 of the datasheet. **[DS]**

| Item | Value |
|---|---|
| Supply | ±4 V to ±16 V; we use ±12 V |
| Cutoff control | -19 mV/octave typical at pin 15; ±90 mV gives a 1000:1 sweep |
| Cutoff limit | Never above +150 mV at pin 15. Near +175 mV the output drops out. |
| Resonance | Current input; self-oscillates at 350-450 µA |
| Signal input | ±20 mV nominal, clips at ±50 mV |

- Resonance full scale is about 500 µA, so every chip can reach self-oscillation. **[call]**
- Input divider is 15 kΩ / 200 Ω rather than 68.1 kΩ / 200 Ω. A full-scale ±4 V signal then reaches about ±53 mV, just into clipping. The Drive knob is therefore digital level, with about 8 dB between nominal and clipping. **[call]**
- Bass drops as resonance rises. This is the chip's known character. It is kept, and firmware may compensate. **[call]**

### 4.3 Filter 2: SSI2164 3-pole multimode

Based on Figure 12 of the datasheet, which uses all four gain cells of one chip. **[DS]**

| Item | Value |
|---|---|
| Cutoff control | 0 V to 2.5 V covers about 24 kHz down to 7 Hz, measured at -3 dB in simulation (higher voltage closes the filter) |
| Timing capacitors | 120 pF, not the datasheet's 220 pF. With 220 pF the fully open filter was already 3 dB down at 14.7 kHz. **[call]** |
| Resonance control | 0 V is minimum; 1.75 V and above is maximum |
| Self-oscillation level | About 5 V peak-to-peak |

The circuit has four outputs: HP, UBP, LBP and LP. Four switches sum any combination, which gives 11 documented responses with no inverted signals: **[DS]**

| Response | Switches on |
|---|---|
| Low-pass, 3-pole / 2-pole | LP / LBP+LP |
| High-pass, 3-pole / 2-pole | HP / HP+UBP |
| Band-pass, 2-pole | UBP+LBP |
| Notch, 2-pole | all four |
| Asymmetric band-pass, two kinds | UBP / LBP |
| All-pass, 1-pole | HP+LP |
| Notch with high-pass / with low-pass | HP+LBP / LP+UBP |

The switches sit at the summing amplifier's virtual ground, where the signal voltage is near zero, so low-voltage switches are suitable. **[call]**

### 4.4 Control voltages

One 8-channel, 16-bit SPI DAC per card. At 12 bits, a 10-octave cutoff sweep would step by about 3 cents, which can be audible at high resonance. **[call]**

| Ch | Controls | Range at the chip |
|---|---|---|
| 1 | Filter 1 cutoff | -90 to +90 mV at pin 15 |
| 2 | Filter 1 resonance | 0 to 500 µA |
| 3 | Filter 2 cutoff | 0 to 2 V |
| 4 | Filter 2 resonance | 0 to 2 V |
| 5-8 | Filter 1 L, R and filter 2 L, R VCAs | 0 V = unity, +3.3 V = -100 dB |

- **Silent at power-on.** An SSI2164 at 0 V control passes full volume, so a DAC that starts at zero would blast the output. The DAC must start at mid-scale or above, and the main board must also hold an output mute until firmware releases it.
- Candidate: DAC80508, mid-scale reset version. **[check]** price, stock, package, reset behaviour.
- All channels update at 3 kHz or faster. The bus should also allow audio-rate cutoff modulation on filter 1. **[call]**
- SPI lines are series-damped, kept in one corner, and only toggle in bursts locked to the audio clock.
- The five mode and series switches are driven by a shift register on the same SPI bus.

### 4.5 Calibration

- No trimmers. Firmware measures each filter through the codec return and corrects tuning in software. **[call]**
- Each card carries a small EEPROM for its calibration data and a temperature sensor near the filters, so cards can be swapped between slots. **[call]**

### 4.6 Connectors, size and power

- 4-layer board, under 100 × 100 mm, screwed to the case on standoffs. **[you]** for size and cabling.
- Two shrouded, keyed ribbon-cable headers of different sizes, so a cable cannot go in backwards or in the wrong socket:
  - Analog, 20-way: codec A±, codec B±, L out, R out, codec return, ±12 V, grounds between signals.
  - Digital, 14-way: SPI clock, data in and out, DAC select, switch select, I2C, 3.3 V, grounds between signals.
- The card makes its own clean 5 V from +12 V, so cable noise does not reach the control voltages. **[call]**
- Digital cables should stay under about 200 mm. **[call]**
- About 65 mA per 12 V rail per card. **[est]**
- Test points on every supply, control voltage and filter output.
- The card must work on a bench with a ±12 V supply, a signal source and a microcontroller, before the main board exists.

## 5. Main electronics (three boards, each under 100 × 100 mm)

- **Digital board:** xcore.ai, RP2350, clocks, USB, microSD.
- **Audio board:** codec, effects DAC, voice mix, volume, mute, audio sockets.
- **Power and MIDI board:** 15 V input, regulators, MIDI, pedal, clock and CV sockets.

The codec clock and audio data cross between boards on a short cable with a ground beside every signal and damping at the source. **[check]** signal quality when that cable is designed.

| Function | Part | Notes |
|---|---|---|
| Audio processor | XU316-1024-TQ128 | 128-pin, 16 threads. I24 grade is listed by JLCPCB (C6938291); C24 is at LCSC and DigiKey. |
| Codec | PCM3168A | 6 in / 8 out. 5 V analog, 3.3 V digital. **[DS]** |
| Effects DAC | PCM5102A or similar stereo DAC | **[check]** |
| Control processor | RP2350B | Panel, MIDI, USB host, microSD |
| Output volume | SSI2162 dual VCA | **[check]** datasheet not read |

- **Clocks:** one low-jitter 24.576 MHz audio clock. It is 512 × 48 kHz and 256 × 96 kHz, and the codec accepts both. The bit clock is 12.288 MHz in either case. **[DS]** Both data lines per direction are wired so firmware can choose 48 or 96 kHz.
- **Feedback delay:** the converters' filters alone take 55 samples (1.15 ms) at 48 kHz, or 45 samples (0.47 ms) at 96 kHz. **[DS]** Firmware buffering adds to that. Feedback is therefore a tuned, resonant effect, not an instant analog loop.
- **Memory:** the TQ128 package has no external memory interface. Live audio capture is limited to a few seconds by on-chip memory **[est]**. Pads for a serial RAM chip are provided for longer buffers. **[call]**
- **Voice returns** are mono, because the codec's other two inputs are the stereo external input.
- **USB host:** the RP2350's own USB port acts as host. The MIDI host library I found is documented as tested only on the RP2040. **[check]** on a development board before the main board is ordered.
- **Sockets:** balanced stereo out, headphones, stereo audio in, MIDI in/out/thru, USB-C to computer, USB-A host, microSD, sustain pedal, expression pedal, clock in, clock out, one pitch CV out, one gate out. The pedal, clock and CV sockets are my additions. **[call]**
- **Power:** external 15 V DC supply, not USB-powered, to keep computer noise out. **[call]** Produces low-noise ±12 V (500 mA per rail **[est]**), 5 V, 3.3 V, 1.8 V and 0.9 V. The xcore.ai needs 0.855-0.945 V on its core.
- Separate analog and digital areas over one continuous ground plane. Switching converters sit away from the codec and voice cards.
- Debug connectors for both processors, plus a hardware output mute.

## 6. Panel boards (each under 100 × 100 mm)

The panel is built from repeated small boards on cables: one knob-board design used several times, one encoder-and-screen board, and one 8-step button board used twice. The split is now fixed in `hardware/mechanical/dimensions.json`, which replaces the counts above:

- 6 identical knob boards (98 × 80 mm), 1 screen and encoder board, 1 function-button board, and 4 identical boards of 4 step buttons.
- Outside size 424 × 214 mm, 66 mm high at the front and 94 mm at the back.
- A fourth small rear board carries the pedal, clock, CV and gate sockets, because they do not fit beside the MIDI sockets on a board under 100 mm. **[call]**

50 knobs, all ordinary potentiometers read by the RP2350 through analog multiplexers:

| Section | Knobs | Count |
|---|---|---|
| Oscillator A | Coarse, fine, wave, shape, level | 5 |
| Oscillator B | Coarse, fine, wave, shape, level | 5 |
| Mix and mod | FM amount, ring/sync, noise/ext level, unison detune | 4 |
| Filter 1 | Cutoff, resonance, envelope, key track, drive | 5 |
| Filter 2 | Cutoff, resonance, envelope, key track | 4 |
| Routing | Filter blend, stereo width, feedback amount, feedback tone | 4 |
| Envelopes 1-3 | Attack, decay, sustain, release each | 12 |
| LFOs 1-2 | Rate and depth each | 4 |
| Effects | Delay time, delay feedback, reverb size, mix | 4 |
| Global | Volume, input gain, glide | 3 |

Plus: **[call]**

- 6 push encoders under one screen.
- 16 step buttons with RGB LEDs.
- 16 smaller buttons: play, stop, record, shift, page, 4 track selects, filter 2 mode, series/parallel/stereo, oscillator engine A and B, arpeggiator, preset, menu.
- Sequencer hardware supports 4 tracks and 64 steps. Knob recording, probability and ratchets are firmware features.
- 424 × 214 mm overall.
- After a preset loads, a knob does nothing until it is turned past the stored value, or jumps, as a firmware option.

## 7. Assembly and parts supply

- Most surface-mount parts are placed by the assembler from its own stock.
- The Sound Semiconductor chips are the exception. JLCPCB has a listing for the SSI2164, but a forum report says buyers had to supply their own stock. I found no JLCPCB listing for the SSI2144. Cabintech lists both.
- Plan: the assembler leaves these chips off and you solder them. The SSI2164 is an easy package; the SSI2144 has 0.635 mm pin spacing and needs flux and a fine tip. That is 3 chips per card. **[call]**
- Prices and stock for every part are checked when the parts list is made.

## 8. Order of work

1. **Voice card:** schematic, simulation of filter 2 and the control scaling, layout, checks, fabrication files.
2. You order the cards, build one and test it on the bench.
3. **Digital, audio and power boards**, including the RP2350 USB host test first.
4. **Panel boards.**
5. Firmware, as its own project.

The case is designed alongside the voice card from a shared set of dimensions, and adjusted when the later boards are finished.

Steps 3 and 4 can be designed before the card is tested, but should not be ordered until it works.

## 9. How each board is judged done

- KiCad electrical rule check and design rule check: no errors, and every warning explained in writing.
- Every pin of every chip checked against its datasheet, not only against the KiCad library.
- Every part has a real order number and was in stock on the day of checking.
- Filter 2 simulation shows the 22 Hz to 22 kHz sweep and the listed responses.
- Fabrication files open correctly and match the board.

None of this proves how it sounds. Only the bench test in step 2 does.

## 10. Left to the builder

Exact op-amps, switch and shift-register parts, connector pin order, passive values not listed above, regulator choices, screen model, and board outlines, within the limits stated here.

## 11. Sources

- SSI2144 datasheet rev 3.0: https://www.soundsemiconductor.com/downloads/ssi2144datasheet.pdf
- SSI2164 datasheet rev 3.4: https://www.soundsemiconductor.com/downloads/ssi2164datasheet.pdf
- PCM3168A datasheet: https://www.ti.com/document-viewer/PCM3168A/datasheet/specifications
- XU316-1024-TQ128 datasheet v2.0.0, seen only through search extracts so far; must be read in full before the main board: https://www.xmos.com/file/xu316-1024-tq128-datasheet?version=latest
- USB MIDI host library: https://github.com/rppicomidi/usb_midi_host

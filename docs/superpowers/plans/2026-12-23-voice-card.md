# Voice Card Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A KiCad 10 voice card, checked and exported for manufacture, plus a 3D-printable case sized around the whole synth.

**Architecture:** One Python file holds every part, value and connection. The schematic, the PCB, the simulation and the parts list are all generated from it, so they cannot disagree. A small Java program places passives and routes the board, because no autorouter is installed.

**Tech Stack:** KiCad 10.0.7 (its Python 3.11 with `pcbnew` and numpy, `kicad-cli`, `ngspice.dll`), Java 25, 3D Builds artifact for the case.

**Spec:** `docs/superpowers/specs/2026-12-23-parasynth-design.md`

**Execution:** native, in this session. You said to build it, so there is no second approval stop. The folder is not a git repository, so there are no commits.

## Global Constraints

- Board outline under 100 × 100 mm; this card is 98 × 80 mm, 4 layers, parts on the top side only.
- Supplies ±12 V, local +5 V from +12 V, +3.3 V from the digital cable.
- SSI2144 pin 15 never above +150 mV. Resonance current full scale about 500 µA.
- Card silent at reset: DAC80508**M** (mid-scale).
- Analog cable 20-way, digital cable 14-way, both shrouded and keyed.
- Track 0.2 mm, clearance 0.15 mm, via 0.6/0.3 mm minimum.

## Review Focus

- Reset state: all eight DAC outputs at 2.5 V must leave every output VCA below -70 dB.
- Op-amp stuck at a supply rail: pin 15 of the SSI2144 must stay within -120 to +150 mV.
- Digital cable unplugged with ±12 V on: chip selects must sit inactive, not float.
- Cable plugged into the wrong header: must be mechanically impossible.
- All four filter mode switches off: filter 2 output must be silent, not floating.

## Files

| File | Responsibility |
|---|---|
| `hardware/voice-card/gen/design.py` | Parts, values, nets, order numbers |
| `hardware/voice-card/gen/build_sch.py` | Writes `voice-card.kicad_sch` and project files |
| `hardware/voice-card/gen/simulate.py` | SPICE checks built from `design.py` |
| `hardware/voice-card/gen/build_pcb.py` | Board, footprints, nets, zones; imports placement and routes |
| `hardware/voice-card/gen/Layout.java` | Passive placement and routing |
| `hardware/voice-card/gen/check.py` | Datasheet pin audit, netlist comparison, reset-state checks |
| `hardware/voice-card/fab/` | Gerbers, drill, positions, parts list |
| `hardware/mechanical/dimensions.json` | Panel, sockets, board and standoff positions shared with the case |

## Task 1: Design data and audit

**Interfaces:** produces `PARTS: dict[ref, Part(sym, fp, value, pins: dict[str, str], lcsc, dnp)]`.

- [ ] `check.py` asserts: every IC pin is present; pin names match tables typed from the datasheets; every net has at least two pins except listed no-connects; each supply pin has a 100 nF capacitor assigned.
- [ ] Write `design.py`. Run `check.py`: passes.

## Task 2: Simulation

- [ ] Filter 2: 3-pole low-pass is -9 to 0 dB at cutoff; cutoff moves from about 20 kHz to about 20 Hz for 0 to 2 V; resonance rises with the control voltage; each listed mode has the right slope within 3 dB per octave.
- [ ] Stability: no peaking above 200 kHz with realistic switch capacitance.
- [ ] Control scaling: pin 15 is +89 / 0 / -89 mV for DAC 0 / 2.5 / 5 V, and inside -120 to +150 mV with the op-amp at either rail.
- [ ] Reset: output below -70 dB with all DAC outputs at 2.5 V. All mode switches off: filter 2 output below -80 dB.

## Task 3: Schematic

- [ ] Generate, then `kicad-cli sch erc`: 0 errors, warnings explained.
- [ ] Export the netlist and compare it to `design.py`: identical.

## Task 4: Board

- [ ] Fixed parts placed by hand: connectors on one edge, digital corner away from the filters. Passives placed by annealing, decoupling capacitors within 4 mm of their pins.
- [ ] Inner layer 1 solid ground; inner layer 2 +12 V; ground pour on both outer layers.
- [ ] Route, then `kicad-cli pcb drc --schematic-parity`: 0 errors, 0 unconnected.
- [ ] Render top and bottom and look at them.

## Task 5: Manufacturing files

- [ ] Gerbers, drill, positions, parts list with order numbers. Sound Semiconductor chips marked for hand soldering.
- [ ] Re-read the exported files and confirm layer count, outline and hole count.

## Task 6: Case

- [ ] Write `dimensions.json`: panel, knob, button, screen, socket and standoff positions.
- [ ] Model the case from it, split to fit a common 220 × 220 mm printer. Check that boards, sockets and cable space do not collide.

# Roland Fantom-G8 Studio Controller

A Python MIDI controller for the Roland Fantom-G8 synthesizer. Allows you to programmatically control the Fantom-G8: load patches, play notes and chords, and adjust sound parameters via MIDI.

## Requirements

- Python 3.7+
- [mido](https://mido.readthedocs.io/) MIDI library

```bash
pip install mido
```

## Usage

### CLI (command-line)

```bash
python fantom_g8_studio.py
```

The script displays available MIDI ports. Enter the port name (e.g. `Fantom-G MIDI IN`) to connect. A demo sequence will play, followed by interactive mode.

### GUI (basic)

```bash
python fantom_g8_studio_gui.py
```

Opens a graphical interface for:

- Selecting the MIDI output port and connecting
- Configuring and loading patches per channel (Studio Mode)
- Playing and stopping MIDI files

### GUI v2.0 (full-featured)

```bash
python fantom_g8_v2.py
```

Extended GUI with all 16 MIDI channels, per-channel volume/pan/reverb sliders, loop playback, tempo control, and save/load configuration to `fantom_config.json`.

## Interactive mode

| Command | Description | Example |
|---|---|---|
| `note <channel> <note> <velocity>` | Play a single note | `note 1 60 110` |
| `chord <channel> <notes> <duration>` | Play a chord | `chord 2 60,64,67 2.0` |
| `cc <channel> <parameter> <value>` | Adjust a parameter | `cc 1 volume 80` |
| `exit` | Quit | |

## Available CC parameters

`modulation`, `volume`, `pan`, `expression`, `sustain`, `portamento`, `resonance`, `release`, `attack`, `cutoff`, `decay`, `reverb`, `chorus`, `delay`

## FantomGStudioController class

You can also use the controller as a library:

```python
from fantom_g8_studio import FantomGStudioController

controller = FantomGStudioController("Fantom-G MIDI IN")

# Load a patch (bank MSB, bank LSB, program number)
controller.select_patch(channel=1, msb=87, lsb=0, program=0)

# Play a note
controller.note_on(channel=1, note=60, velocity=100)
controller.note_off(channel=1, note=60)

# Play a chord
controller.play_chord(channel=1, notes=[60, 64, 67], velocity=100, duration=1.5)

# Adjust parameters
controller.set_control(channel=1, control="cutoff", value=90)
controller.set_control(channel=1, control="reverb", value=40)

# Stop all notes
controller.all_notes_off()
```

### Methods

| Method | Description |
|---|---|
| `select_patch(channel, msb, lsb, pc)` | Load a patch via Bank Select + Program Change |
| `note_on(channel, note, velocity)` | Start a note |
| `note_off(channel, note)` | Stop a note |
| `play_chord(channel, notes, velocity, duration)` | Play a chord for a given duration |
| `pitch_bend(channel, value)` | Pitch bend (0–16383, center at 8192) |
| `aftertouch(channel, value)` | Channel aftertouch |
| `set_control(channel, control, value)` | Set a named CC parameter |
| `all_notes_off(channel=None)` | Stop all notes (optionally per channel) |
| `set_all_parts(volume, pan)` | Set volume and pan for all 16 channels |

## MIDI files to start with
- [Mutiopiaproject](https://www.mutopiaproject.org/index.html)
- [Classical Archives](https://www.classicalarchives.com/)
# Roland Fantom-G8 Studio Controller

Een Python MIDI-controller voor de Roland Fantom-G8 synthesizer. Hiermee kun je de Fantom-G8 programmatisch aansturen: patches laden, noten en akkoorden spelen, en geluidsparameters aanpassen via MIDI.

## Vereisten

- Python 3.7+
- [mido](https://mido.readthedocs.io/) MIDI-bibliotheek

```bash
pip install mido
```

## Gebruik

```bash
python fantom_g8_studio.py
```

Het script toont beschikbare MIDI-poorten. Voer de naam van de poort in (bijv. `Fantom-G MIDI IN`) om verbinding te maken. Daarna speelt een demosequentie af en start de interactieve modus.

## Interactieve modus

| Commando | Beschrijving | Voorbeeld |
|---|---|---|
| `note <kanaal> <noot> <velocity>` | Speel een enkele noot | `note 1 60 110` |
| `chord <kanaal> <noten> <duur>` | Speel een akkoord | `chord 2 60,64,67 2.0` |
| `cc <kanaal> <parameter> <waarde>` | Pas een parameter aan | `cc 1 volume 80` |
| `exit` | Afsluiten | |

## Beschikbare CC-parameters

`modulation`, `volume`, `pan`, `expression`, `sustain`, `portamento`, `resonance`, `release`, `attack`, `cutoff`, `decay`, `reverb`, `chorus`, `delay`

## FantomGStudioController klasse

Je kunt de controller ook als bibliotheek gebruiken:

```python
from fantom_g8_studio import FantomGStudioController

controller = FantomGStudioController("Fantom-G MIDI IN")

# Patch laden (bank MSB, bank LSB, programmanummer)
controller.select_patch(channel=1, msb=87, lsb=0, program=0)

# Noot spelen
controller.note_on(channel=1, note=60, velocity=100)
controller.note_off(channel=1, note=60)

# Akkoord spelen
controller.play_chord(channel=1, notes=[60, 64, 67], velocity=100, duration=1.5)

# Parameters aanpassen
controller.set_control(channel=1, control="cutoff", value=90)
controller.set_control(channel=1, control="reverb", value=40)

# Alle noten stoppen
controller.all_notes_off()
```

### Methoden

| Methode | Beschrijving |
|---|---|
| `select_patch(channel, msb, lsb, program)` | Laad een patch via Bank Select + Program Change |
| `note_on(channel, note, velocity)` | Start een noot |
| `note_off(channel, note)` | Stop een noot |
| `play_chord(channel, notes, velocity, duration)` | Speel een akkoord met opgegeven duur |
| `pitch_bend(channel, value)` | Pitch bend (0–16383, middenpunt 8192) |
| `aftertouch(channel, value)` | Channel aftertouch |
| `set_control(channel, control, value)` | Stel een benoemde CC-parameter in |
| `all_notes_off(channel=None)` | Stop alle noten (optioneel per kanaal) |
| `set_all_parts(volume, pan)` | Stel volume en pan in voor alle 16 kanalen |

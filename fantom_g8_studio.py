import mido
import time
from typing import Dict, Optional, List

class FantomGStudioController:
    def __init__(self, port_name: str):
        """Initialiseer MIDI-uitgang naar de Fantom-G8"""
        self.port = mido.open_output(port_name)
        print(f"✅ Verbonden met: {port_name}")
        
        # Veelgebruikte CC mapping (volledig overzicht)
        self.cc_map: Dict[str, int] = {
            "modulation": 1, "volume": 7, "pan": 10, "expression": 11,
            "sustain": 64, "portamento": 65, "resonance": 71,
            "release": 72, "attack": 73, "cutoff": 74, "decay": 75,
            "reverb": 91, "chorus": 93, "delay": 94
        }

    def close(self):
        """Sluit MIDI-poort"""
        self.port.close()
        print("🔌 MIDI-poort gesloten.")

    def send_cc(self, channel: int, control: int, value: int):
        """Stuur Control Change (0-127)"""
        ch = channel - 1
        msg = mido.Message('control_change', channel=ch, control=control, value=value)
        self.port.send(msg)

    def select_patch(self, channel: int, msb: int, lsb: int, pc: int):
        """Selecteer patch (Bank Select + Program Change)"""
        self.send_cc(channel, 0, msb)   # Bank MSB
        self.send_cc(channel, 32, lsb)  # Bank LSB
        ch = channel - 1
        msg = mido.Message('program_change', channel=ch, program=pc)
        self.port.send(msg)
        print(f"🎹 Patch geselecteerd op kanaal {channel}: MSB={msb} LSB={lsb} PC={pc}")

    def note_on(self, channel: int, note: int, velocity: int = 100):
        """Note On"""
        ch = channel - 1
        msg = mido.Message('note_on', channel=ch, note=note, velocity=velocity)
        self.port.send(msg)

    def note_off(self, channel: int, note: int, velocity: int = 0):
        """Note Off"""
        ch = channel - 1
        msg = mido.Message('note_off', channel=ch, note=note, velocity=velocity)
        self.port.send(msg)

    def play_chord(self, channel: int, notes: List[int], velocity: int = 100, duration: float = 1.0):
        """Speel een akkoord (simultaan)"""
        for note in notes:
            self.note_on(channel, note, velocity)
        time.sleep(duration)
        for note in notes:
            self.note_off(channel, note)

    def pitch_bend(self, channel: int, value: int = 8192):
        """Pitch Bend (0-16383, 8192 = midden)"""
        ch = channel - 1
        msg = mido.Message('pitchwheel', channel=ch, pitch=value)
        self.port.send(msg)

    def aftertouch(self, channel: int, value: int = 64):
        """Channel Aftertouch"""
        ch = channel - 1
        msg = mido.Message('aftertouch', channel=ch, value=value)
        self.port.send(msg)

    def set_control(self, channel: int, name: str, value: int):
        """Handige named CC (bijv. 'volume', 'cutoff')"""
        if name in self.cc_map:
            self.send_cc(channel, self.cc_map[name], value)
            print(f"📊 {name.capitalize()} op kanaal {channel} → {value}")
        else:
            print(f"⚠️ Onbekende CC: {name}")

    def all_notes_off(self, channel: Optional[int] = None):
        """All Notes Off (per kanaal of alle 16)"""
        if channel:
            self.send_cc(channel, 123, 0)
        else:
            for ch in range(1, 17):
                self.send_cc(ch, 123, 0)
        print("🔇 All Notes Off")

    def set_all_parts(self, volume: int = 100, pan: int = 64):
        """Snel alle parts instellen"""
        for ch in range(1, 17):
            self.set_control(ch, "volume", volume)
            self.set_control(ch, "pan", pan)


# ====================== CONFIGURATIE & VOORBEELDEN ======================
if __name__ == "__main__":
    # === 1. MIDI-poort kiezen ===
    print("Beschikbare MIDI-uitgangen:")
    print(mido.get_output_names())
    port_name = input("Voer de exacte poortnaam in (bijv. 'Fantom-G MIDI IN'): ").strip()
    
    fantom = FantomGStudioController(port_name)

    # === 2. Voorbeeld patches (vervang door jouw eigen waarden uit Patch List!) ===
    # Voorbeeldwaarden – kijk op je Fantom-G8 in Patch List!
    patches = {
        1: {"name": "Grand Piano", "msb": 87, "lsb": 64, "pc": 0},      # Kanaal 1
        2: {"name": "Strings Ensemble", "msb": 87, "lsb": 64, "pc": 48}, # Kanaal 2
        3: {"name": "Electric Bass", "msb": 87, "lsb": 64, "pc": 32},    # Kanaal 3
        4: {"name": "Standard Kit", "msb": 86, "lsb": 0, "pc": 0},       # Kanaal 10 (drums)
        5: {"name": "Warm Pad", "msb": 87, "lsb": 65, "pc": 80}          # Kanaal 5
    }

    # === 3. Instrumenten laden in Studio Mode ===
    print("\n🔧 Instrumenten laden...")
    for ch, data in patches.items():
        fantom.select_patch(ch, data["msb"], data["lsb"], data["pc"])
        fantom.set_control(ch, "volume", 110)
        fantom.set_control(ch, "pan", 64 if ch != 4 else 0)  # drums iets links
        time.sleep(0.05)  # kleine pauze voor stabiliteit

    # Extra globale instellingen
    fantom.set_all_parts(volume=100)  # alle parts op 100%

    # === 4. DEMO: simultaan afspelen ===
    print("\n🎵 DEMO starten (piano + strings + bass + drums + pad)...")
    fantom.play_chord(1, [60, 64, 67], velocity=110, duration=2.0)   # Piano C-maj
    fantom.play_chord(2, [55, 59, 62], velocity=90, duration=2.0)    # Strings
    fantom.note_on(3, 36, 100)                                       # Bass low note
    time.sleep(0.5)
    fantom.note_off(3, 36)
    
    # Drums (kick + snare)
    for _ in range(4):
        fantom.note_on(4, 36, 120)  # Kick
        time.sleep(0.2)
        fantom.note_off(4, 36)
        fantom.note_on(4, 38, 110)  # Snare
        time.sleep(0.2)
        fantom.note_off(4, 38)

    fantom.play_chord(5, [72, 76, 79], velocity=80, duration=4.0)    # Pad hoog

    fantom.all_notes_off()

    # === 5. INTERACTIEVE MODUS ===
    print("\n🎹 Interactieve modus gestart!")
    print("Commando's: note <kanaal> <noot> <velocity>   |   chord <kanaal> <noot1,noot2,...> <duur>")
    print("            cc <kanaal> <naam> <waarde>        |   exit")
    print("Voorbeeld: note 1 60 110   of   chord 2 60,64,67 2.0")

    while True:
        try:
            cmd = input("\n>> ").strip().lower()
            if cmd == "exit":
                break
            parts = cmd.split()

            if parts[0] == "note" and len(parts) >= 4:
                ch, note, vel = int(parts[1]), int(parts[2]), int(parts[3])
                fantom.note_on(ch, note, vel)
                time.sleep(0.1)  # korte hold
                fantom.note_off(ch, note)

            elif parts[0] == "chord" and len(parts) >= 4:
                ch = int(parts[1])
                notes = [int(n) for n in parts[2].split(",")]
                duration = float(parts[3])
                fantom.play_chord(ch, notes, velocity=100, duration=duration)

            elif parts[0] == "cc" and len(parts) >= 4:
                ch, name, val = int(parts[1]), parts[2], int(parts[3])
                fantom.set_control(ch, name, val)

            else:
                print("Onbekend commando. Probeer 'note', 'chord' of 'cc'.")

        except Exception as e:
            print(f"Fout: {e}")

    fantom.close()
    print("👋 Script beëindigd.")
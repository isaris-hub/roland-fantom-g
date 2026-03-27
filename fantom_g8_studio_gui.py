import mido
import time
import threading
import tkinter as tk
from tkinter import filedialog, ttk, messagebox
from typing import Dict, Optional

class FantomGStudioController:
    def __init__(self, port_name: str):
        self.port = mido.open_output(port_name)
        self.cc_map = {
            "modulation": 1, "volume": 7, "pan": 10, "expression": 11,
            "sustain": 64, "resonance": 71, "release": 72, "attack": 73,
            "cutoff": 74, "decay": 75, "reverb": 91, "chorus": 93
        }
        self.playing_thread: Optional[threading.Thread] = None
        self.stop_event = threading.Event()

    def close(self):
        self.stop_event.set()
        if self.port:
            self.port.close()

    def send_cc(self, channel: int, control: int, value: int):
        ch = channel - 1
        self.port.send(mido.Message('control_change', channel=ch, control=control, value=value))

    def select_patch(self, channel: int, msb: int, lsb: int, pc: int):
        self.send_cc(channel, 0, msb)      # Bank MSB
        self.send_cc(channel, 32, lsb)     # Bank LSB
        self.port.send(mido.Message('program_change', channel=channel-1, program=pc))
        print(f"🎹 Patch channel {channel}: MSB={msb} LSB={lsb} PC={pc}")

    def set_control(self, channel: int, name: str, value: int):
        if name in self.cc_map:
            self.send_cc(channel, self.cc_map[name], value)

    def all_notes_off(self):
        for ch in range(1, 17):
            self.send_cc(ch, 123, 0)

    # === MIDI FILE PLAYBACK (threaded & stoppable) ===
    def play_midi_file(self, filepath: str):
        if self.playing_thread and self.playing_thread.is_alive():
            return False

        self.stop_event.clear()
        self.playing_thread = threading.Thread(target=self._midi_playback_thread, args=(filepath,), daemon=True)
        self.playing_thread.start()
        return True

    def _midi_playback_thread(self, filepath: str):
        try:
            mid = mido.MidiFile(filepath)
            print(f"▶️ Starting playback: {filepath} ({mid.length:.1f} sec)")
            for msg in mid.play():
                if self.stop_event.is_set():
                    self.all_notes_off()
                    print("⏹️ Playback stopped")
                    return
                if msg.type != 'meta':          # skip meta messages
                    self.port.send(msg)
        except Exception as e:
            print(f"❌ Playback error: {e}")

    def stop_playback(self):
        self.stop_event.set()
        if self.playing_thread:
            self.playing_thread.join(timeout=1.0)
        self.all_notes_off()

# ====================== GUI ======================
class FantomGUI:
    def __init__(self):
        self.controller: Optional[FantomGStudioController] = None
        self.root = tk.Tk()
        self.root.title("🎹 Roland Fantom-G8 Studio Controller + MIDI Player")
        self.root.geometry("920x680")
        self.root.configure(bg="#1e1e1e")

        self.create_widgets()
        self.load_ports()

    def create_widgets(self):
        style = ttk.Style()
        style.theme_use('clam')

        # === Port selection ===
        tk.Label(self.root, text="MIDI Output Port:", bg="#1e1e1e", fg="white", font=("Arial", 12)).pack(pady=5)
        self.port_var = tk.StringVar()
        self.port_combo = ttk.Combobox(self.root, textvariable=self.port_var, width=60)
        self.port_combo.pack(pady=5)

        ttk.Button(self.root, text="Connect to Fantom-G8", command=self.connect).pack(pady=8)

        # === Patch configuration (5 example channels – you can easily add more) ===
        tk.Label(self.root, text="Patches per channel (Studio Mode)", bg="#1e1e1e", fg="#00ffcc", font=("Arial", 14, "bold")).pack(pady=(20,5))

        self.patch_frames = []
        self.patch_entries = {}  # channel -> (msb, lsb, pc, name)

        for ch in [1, 2, 3, 5, 10]:  # typical channels (add more as needed)
            frame = ttk.LabelFrame(self.root, text=f"Channel {ch}")
            frame.pack(fill="x", padx=20, pady=4)

            tk.Label(frame, text="Naam:").grid(row=0, column=0, padx=5)
            name_entry = ttk.Entry(frame, width=25)
            name_entry.grid(row=0, column=1, padx=5)
            name_entry.insert(0, f"Instrument {ch}")

            tk.Label(frame, text="MSB:").grid(row=0, column=2, padx=5)
            msb_entry = ttk.Entry(frame, width=6)
            msb_entry.grid(row=0, column=3, padx=5)
            msb_entry.insert(0, "87")

            tk.Label(frame, text="LSB:").grid(row=0, column=4, padx=5)
            lsb_entry = ttk.Entry(frame, width=6)
            lsb_entry.grid(row=0, column=5, padx=5)
            lsb_entry.insert(0, "64" if ch != 10 else "0")

            tk.Label(frame, text="PC:").grid(row=0, column=6, padx=5)
            pc_entry = ttk.Entry(frame, width=6)
            pc_entry.grid(row=0, column=7, padx=5)
            pc_entry.insert(0, "0" if ch != 10 else "0")

            ttk.Button(frame, text="Load patch", command=lambda c=ch: self.load_single_patch(c)).grid(row=0, column=8, padx=10)

            self.patch_entries[ch] = (msb_entry, lsb_entry, pc_entry, name_entry)
            self.patch_frames.append(frame)

        ttk.Button(self.root, text="Load all patches + set volumes", command=self.load_all_patches).pack(pady=12)

        # === MIDI File section ===
        tk.Label(self.root, text="MIDI File Player", bg="#1e1e1e", fg="#ffaa00", font=("Arial", 14, "bold")).pack(pady=(20,5))

        self.file_label = tk.Label(self.root, text="No file loaded", bg="#1e1e1e", fg="white")
        self.file_label.pack()

        ttk.Button(self.root, text="Choose MIDI file", command=self.choose_midi_file).pack(pady=5)

        btn_frame = ttk.Frame(self.root)
        btn_frame.pack(pady=15)

        self.play_btn = ttk.Button(btn_frame, text="▶️  Play MIDI", command=self.play_midi)
        self.play_btn.grid(row=0, column=0, padx=10)

        self.stop_btn = ttk.Button(btn_frame, text="⏹️  Stop", command=self.stop_midi)
        self.stop_btn.grid(row=0, column=1, padx=10)

        self.status_label = tk.Label(self.root, text="Ready", bg="#1e1e1e", fg="#00ff00", font=("Arial", 12))
        self.status_label.pack(pady=10)

        # Footer
        tk.Label(self.root, text="© Grok + Roland Fantom-G8 • Studio Mode • MIDI + GUI", bg="#1e1e1e", fg="#666").pack(side="bottom", pady=15)

    def load_ports(self):
        ports = mido.get_output_names()
        self.port_combo['values'] = ports
        if ports:
            self.port_combo.current(0)  # select first port

    def connect(self):
        port_name = self.port_var.get()
        if not port_name:
            messagebox.showerror("Error", "Select a MIDI port")
            return
        try:
            if self.controller:
                self.controller.close()
            self.controller = FantomGStudioController(port_name)
            self.status_label.config(text=f"✅ Connected to {port_name}", fg="#00ff00")
            messagebox.showinfo("Success", f"Connected to:\n{port_name}")
        except Exception as e:
            messagebox.showerror("Connection error", str(e))

    def load_single_patch(self, channel: int):
        if not self.controller:
            messagebox.showwarning("Not connected", "Connect to the Fantom-G8 first")
            return
        entries = self.patch_entries[channel]
        msb = int(entries[0].get())
        lsb = int(entries[1].get())
        pc = int(entries[2].get())
        self.controller.select_patch(channel, msb, lsb, pc)
        self.controller.set_control(channel, "volume", 110)
        self.status_label.config(text=f"Patch channel {channel} loaded", fg="#ffff00")

    def load_all_patches(self):
        if not self.controller:
            messagebox.showwarning("Not connected", "Connect first")
            return
        for ch, entries in self.patch_entries.items():
            try:
                msb = int(entries[0].get())
                lsb = int(entries[1].get())
                pc = int(entries[2].get())
                self.controller.select_patch(ch, msb, lsb, pc)
                self.controller.set_control(ch, "volume", 105)
            except:
                pass
        self.controller.set_control(10, "pan", 20)   # drums slightly left
        self.status_label.config(text="All patches loaded in Studio Mode", fg="#00ffcc")

    def choose_midi_file(self):
        file = filedialog.askopenfilename(
            title="Choose MIDI file",
            filetypes=[("MIDI files", "*.mid *.midi"), ("All files", "*.*")]
        )
        if file:
            self.current_midi_file = file
            self.file_label.config(text=f"Loaded: {file.split('/')[-1]}")

    def play_midi(self):
        if not self.controller:
            messagebox.showwarning("Not connected", "Connect to Fantom-G8 first")
            return
        if not hasattr(self, 'current_midi_file'):
            messagebox.showwarning("No file", "Choose a MIDI file first")
            return

        if self.controller.play_midi_file(self.current_midi_file):
            self.status_label.config(text="▶️ Playing MIDI...", fg="#ffaa00")
            self.play_btn.config(state="disabled")

    def stop_midi(self):
        if self.controller:
            self.controller.stop_playback()
            self.status_label.config(text="⏹️ Stopped", fg="#ff0000")
            self.play_btn.config(state="normal")

    def run(self):
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.mainloop()

    def on_close(self):
        if self.controller:
            self.controller.close()
        self.root.destroy()


# ====================== START ======================
if __name__ == "__main__":
    print("🚀 Fantom-G8 Studio Controller + MIDI Player started")
    gui = FantomGUI()
    gui.run()
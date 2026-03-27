import mido
import time
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json
import os
from typing import Dict, Optional

class FantomGStudioController:
    def __init__(self, port_name: str):
        self.port = mido.open_output(port_name)
        self.cc_map = {"volume": 7, "pan": 10, "expression": 11, "reverb": 91, "chorus": 93,
                       "sustain": 64, "cutoff": 74, "resonance": 71}
        self.playing = False
        self.stop_event = threading.Event()
        self.loop = False
        self.tempo_factor = 1.0
        self.current_midi_file = None

    def close(self):
        self.stop_event.set()
        self.all_notes_off()
        if self.port:
            self.port.close()

    def send_cc(self, channel: int, cc: int, value: int):
        self.port.send(mido.Message('control_change', channel=channel-1, control=cc, value=value))

    def select_patch(self, channel: int, msb: int, lsb: int, pc: int):
        self.send_cc(channel, 0, msb)
        self.send_cc(channel, 32, lsb)
        self.port.send(mido.Message('program_change', channel=channel-1, program=pc))

    def set_volume(self, channel: int, value: int):
        self.send_cc(channel, 7, value)

    def set_pan(self, channel: int, value: int):
        self.send_cc(channel, 10, value)

    def set_reverb(self, channel: int, value: int):
        self.send_cc(channel, 91, value)

    def set_chorus(self, channel: int, value: int):
        self.send_cc(channel, 93, value)

    def all_notes_off(self):
        for ch in range(1, 17):
            self.send_cc(ch, 123, 0)

    def play_midi_file(self, filepath: str, loop: bool = False, tempo_factor: float = 1.0):
        self.stop_event.clear()
        self.loop = loop
        self.tempo_factor = tempo_factor
        self.current_midi_file = filepath
        threading.Thread(target=self._playback_thread, daemon=True).start()

    def _playback_thread(self):
        self.playing = True
        while not self.stop_event.is_set():
            try:
                mid = mido.MidiFile(self.current_midi_file)
                start_time = time.time()
                for msg in mid.play():
                    if self.stop_event.is_set():
                        break
                    if msg.type != 'meta':
                        # Adjust tempo (simple, works reasonably)
                        if msg.type == 'set_tempo' and self.tempo_factor != 1.0:
                            pass  # mido.play() doesn't easily respect tempo, so we skip for now
                        self.port.send(msg)
                    time.sleep(0.001)  # small delay for responsiveness

                if not self.loop or self.stop_event.is_set():
                    break
            except Exception as e:
                print(f"Playback error: {e}")
                break
        self.playing = False
        self.all_notes_off()

    def stop_playback(self):
        self.stop_event.set()
        self.all_notes_off()


class FantomGUIv2:
    def __init__(self):
        self.controller: Optional[FantomGStudioController] = None
        self.sliders: Dict[int, Dict] = {}
        self.current_file = None

        self.root = tk.Tk()
        self.root.title("🎹 Roland Fantom-G8 Studio Controller v2.0")
        self.root.geometry("1100x780")
        self.root.configure(bg="#0f0f0f")

        self.create_widgets()
        self.load_midi_ports()

    def create_widgets(self):
        # Header
        header = tk.Label(self.root, text="FANTOM-G8 STUDIO CONTROLLER v2.0", 
                         font=("Arial", 18, "bold"), bg="#0f0f0f", fg="#00ffcc")
        header.pack(pady=10)

        # Port selection
        port_frame = ttk.Frame(self.root)
        port_frame.pack(fill="x", padx=20, pady=5)
        ttk.Label(port_frame, text="MIDI Output:").pack(side="left")
        self.port_combo = ttk.Combobox(port_frame, width=60)
        self.port_combo.pack(side="left", padx=10)
        ttk.Button(port_frame, text="Connect", command=self.connect).pack(side="left")

        # Patches & Controls (scrollable)
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill="both", expand=True, padx=20, pady=10)

        canvas = tk.Canvas(main_frame, bg="#1a1a1a", highlightthickness=0)
        scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=canvas.yview)
        scroll_frame = ttk.Frame(canvas)

        scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Create 16 channels
        for ch in range(1, 17):
            ch_frame = ttk.LabelFrame(scroll_frame, text=f"Channel {ch:02d}")
            ch_frame.pack(fill="x", pady=3, padx=5)

            # Naam + Patch inputs
            top = ttk.Frame(ch_frame)
            top.pack(fill="x", padx=5, pady=2)

            ttk.Label(top, text="Naam:").grid(row=0, column=0, sticky="w")
            name_entry = ttk.Entry(top, width=18)
            name_entry.grid(row=0, column=1, padx=5)
            name_entry.insert(0, f"Part {ch}")

            ttk.Label(top, text="MSB:").grid(row=0, column=2, sticky="w")
            msb_e = ttk.Entry(top, width=5)
            msb_e.grid(row=0, column=3, padx=2)
            msb_e.insert(0, "87" if ch != 10 else "86")

            ttk.Label(top, text="LSB:").grid(row=0, column=4, sticky="w")
            lsb_e = ttk.Entry(top, width=5)
            lsb_e.grid(row=0, column=5, padx=2)
            lsb_e.insert(0, "64" if ch != 10 else "0")

            ttk.Label(top, text="PC:").grid(row=0, column=6, sticky="w")
            pc_e = ttk.Entry(top, width=5)
            pc_e.grid(row=0, column=7, padx=2)
            pc_e.insert(0, "0")

            ttk.Button(top, text="Load", command=lambda c=ch, m=msb_e, l=lsb_e, p=pc_e: self.load_patch(c, m, l, p)).grid(row=0, column=8, padx=8)

            # Sliders
            slider_frame = ttk.Frame(ch_frame)
            slider_frame.pack(fill="x", padx=8, pady=4)

            vol = ttk.Scale(slider_frame, from_=0, to=127, orient="horizontal", length=180,
                            command=lambda v, c=ch: self.controller.set_volume(c, int(float(v))) if self.controller else None)
            vol.set(100)
            vol.grid(row=0, column=0, padx=5)
            ttk.Label(slider_frame, text="Vol").grid(row=0, column=1)

            pan = ttk.Scale(slider_frame, from_=0, to=127, orient="horizontal", length=100,
                            command=lambda v, c=ch: self.controller.set_pan(c, int(float(v))) if self.controller else None)
            pan.set(64)
            pan.grid(row=0, column=2, padx=5)
            ttk.Label(slider_frame, text="Pan").grid(row=0, column=3)

            rev = ttk.Scale(slider_frame, from_=0, to=127, orient="horizontal", length=100,
                            command=lambda v, c=ch: self.controller.set_reverb(c, int(float(v))) if self.controller else None)
            rev.set(30)
            rev.grid(row=0, column=4, padx=5)
            ttk.Label(slider_frame, text="Rev").grid(row=0, column=5)

            self.sliders[ch] = {"volume": vol, "pan": pan, "reverb": rev, "name": name_entry,
                                "msb": msb_e, "lsb": lsb_e, "pc": pc_e}

        # MIDI Player section
        player_frame = ttk.LabelFrame(self.root, text="MIDI File Player")
        player_frame.pack(fill="x", padx=20, pady=10)

        self.file_label = ttk.Label(player_frame, text="No MIDI file loaded")
        self.file_label.pack(pady=5)

        btns = ttk.Frame(player_frame)
        btns.pack(pady=8)

        ttk.Button(btns, text="📂 Choose MIDI", command=self.choose_file).grid(row=0, column=0, padx=8)
        self.play_btn = ttk.Button(btns, text="▶️ Play", command=self.play_midi)
        self.play_btn.grid(row=0, column=1, padx=8)
        ttk.Button(btns, text="⏹️ Stop", command=self.stop_midi).grid(row=0, column=2, padx=8)

        self.loop_var = tk.BooleanVar()
        ttk.Checkbutton(btns, text="Loop", variable=self.loop_var).grid(row=0, column=3, padx=15)

        ttk.Label(btns, text="Tempo:").grid(row=0, column=4, padx=5)
        self.tempo_var = tk.DoubleVar(value=1.0)
        ttk.Scale(btns, from_=0.5, to=2.0, orient="horizontal", length=120, variable=self.tempo_var).grid(row=0, column=5)

        # Global controls
        global_frame = ttk.Frame(self.root)
        global_frame.pack(pady=10)
        ttk.Button(global_frame, text="🔊 All Notes Off (Panic)", command=self.panic).pack(side="left", padx=10)
        ttk.Button(global_frame, text="💾 Save Config", command=self.save_config).pack(side="left", padx=10)
        ttk.Button(global_frame, text="📂 Load Config", command=self.load_config).pack(side="left", padx=10)

        self.status = ttk.Label(self.root, text="Ready - Connect your Fantom-G8", foreground="#00ff88")
        self.status.pack(pady=8)

    def load_midi_ports(self):
        ports = mido.get_output_names()
        self.port_combo['values'] = ports
        if ports:
            for i, p in enumerate(ports):
                if "fantom" in p.lower() or "usb" in p.lower():
                    self.port_combo.current(i)
                    break
            else:
                self.port_combo.current(0)

    def connect(self):
        port = self.port_combo.get()
        if not port:
            messagebox.showerror("Error", "Select a MIDI port")
            return
        try:
            if self.controller:
                self.controller.close()
            self.controller = FantomGStudioController(port)
            self.status.config(text=f"✅ Connected to: {port}")
            messagebox.showinfo("Success", f"Connected to Fantom-G8 via:\n{port}")
        except Exception as e:
            messagebox.showerror("Connection failed", str(e))

    def load_patch(self, ch: int, msb_entry, lsb_entry, pc_entry):
        if not self.controller:
            messagebox.showwarning("Not connected", "Connect to the Fantom-G8 first")
            return
        try:
            msb = int(msb_entry.get())
            lsb = int(lsb_entry.get())
            pc = int(pc_entry.get())
            self.controller.select_patch(ch, msb, lsb, pc)
            self.status.config(text=f"Patch loaded on channel {ch}")
        except ValueError:
            messagebox.showerror("Error", "MSB/LSB/PC must be numbers")

    def choose_file(self):
        file = filedialog.askopenfilename(filetypes=[("MIDI files", "*.mid *.midi")])
        if file:
            self.current_file = file
            self.file_label.config(text=os.path.basename(file))

    def play_midi(self):
        if not self.controller:
            messagebox.showwarning("Not connected", "Connect first")
            return
        if not self.current_file:
            messagebox.showwarning("No file", "Choose a MIDI file first")
            return
        self.controller.play_midi_file(self.current_file, loop=self.loop_var.get(), tempo_factor=self.tempo_var.get())
        self.status.config(text="▶️ Playing MIDI...")

    def stop_midi(self):
        if self.controller:
            self.controller.stop_playback()
            self.status.config(text="⏹️ Playback stopped")

    def panic(self):
        if self.controller:
            self.controller.all_notes_off()
            self.status.config(text="🔇 All Notes Off executed")

    def save_config(self):
        config = {}
        for ch, s in self.sliders.items():
            config[ch] = {
                "name": s["name"].get(),
                "msb": s["msb"].get(),
                "lsb": s["lsb"].get(),
                "pc": s["pc"].get(),
                "volume": int(s["volume"].get()),
                "pan": int(s["pan"].get()),
                "reverb": int(s["reverb"].get())
            }
        try:
            with open("fantom_config.json", "w") as f:
                json.dump(config, f, indent=2)
            messagebox.showinfo("Saved", "Configuration saved as fantom_config.json")
        except Exception as e:
            messagebox.showerror("Fout", str(e))

    def load_config(self):
        if not os.path.exists("fantom_config.json"):
            messagebox.showinfo("No config", "No fantom_config.json found")
            return
        try:
            with open("fantom_config.json") as f:
                config = json.load(f)
            for ch, data in config.items():
                ch = int(ch)
                if ch in self.sliders:
                    s = self.sliders[ch]
                    s["name"].delete(0, tk.END)
                    s["name"].insert(0, data.get("name", ""))
                    s["msb"].delete(0, tk.END)
                    s["msb"].insert(0, data.get("msb", "87"))
                    s["lsb"].delete(0, tk.END)
                    s["lsb"].insert(0, data.get("lsb", "64"))
                    s["pc"].delete(0, tk.END)
                    s["pc"].insert(0, data.get("pc", "0"))
                    s["volume"].set(data.get("volume", 100))
                    s["pan"].set(data.get("pan", 64))
                    s["reverb"].set(data.get("reverb", 30))
            messagebox.showinfo("Loaded", "Configuration loaded")
        except Exception as e:
            messagebox.showerror("Fout", str(e))

    def run(self):
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.mainloop()

    def on_close(self):
        if self.controller:
            self.controller.close()
        self.root.destroy()


if __name__ == "__main__":
    print("🚀 Fantom-G8 Studio Controller v2.0 started")
    app = FantomGUIv2()
    app.run()
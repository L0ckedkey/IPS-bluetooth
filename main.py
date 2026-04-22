import asyncio
import csv
import os
import threading
import tkinter as tk
from tkinter import messagebox, scrolledtext
from datetime import datetime
from bleak import BleakScanner

# ================= CONFIGURATION =================
TARGET_BEACONS = {
    "04:7F:0E:01:E7:96": "BEACON_1",
    "04:7F:0E:00:54:50": "BEACON_10",
    "04:7F:0E:02:0E:5A": "BEACON_31",
    "04:7F:0E:01:E6:71": "BEACON_40",
}
CSV_FILE = "rssi_dataset.csv"
# =================================================

class RSSIApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Bluetooth RSSI Logger v1.0")
        self.root.geometry("500x400")
        
        # State
        self.is_scanning = False
        self.scanner = None
        self.loop = None
        self.thread = None

        # --- UI Elements ---
        # Label & Entry untuk PC Label
        tk.Label(root, text="Nomor / Label PC:", font=("Arial", 10, "bold")).pack(pady=(10, 0))
        self.pc_entry = tk.Entry(root, font=("Arial", 12), justify='center')
        self.pc_entry.pack(pady=5, padx=20, fill='x')
        self.pc_entry.insert(0, "PC_01")

        # Tombol Start/Stop
        self.btn_frame = tk.Frame(root)
        self.btn_frame.pack(pady=10)

        self.start_btn = tk.Button(self.btn_frame, text="START SCANNING", command=self.start_logging, 
                                   bg="#4CAF50", fg="white", font=("Arial", 10, "bold"), width=15, height=2)
        self.start_btn.pack(side="left", padx=5)

        self.stop_btn = tk.Button(self.btn_frame, text="STOP", command=self.stop_logging, 
                                  bg="#f44336", fg="white", font=("Arial", 10, "bold"), width=15, height=2, state="disabled")
        self.stop_btn.pack(side="left", padx=5)

        # Log Window
        tk.Label(root, text="Console Log:").pack(anchor="w", padx=10)
        self.log_area = scrolledtext.ScrolledText(root, height=10, font=("Consolas", 9))
        self.log_area.pack(pady=5, padx=10, fill='both', expand=True)

        self.status_label = tk.Label(root, text="Status: Ready", fg="blue")
        self.status_label.pack(pady=5)

    def log(self, message):
        """Menampilkan pesan di UI log area."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_area.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_area.see(tk.END)

    def save_to_csv(self, data):
        file_exists = os.path.isfile(CSV_FILE)
        with open(CSV_FILE, mode='a', newline='') as f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow(["date", "time", "pc_label", "beacon_name", "mac_address", "rssi"])
            writer.writerow(data)

    def detection_callback(self, device, advertisement_data):
        mac_addr = device.address.upper()
        if mac_addr in TARGET_BEACONS:
            beacon_name = TARGET_BEACONS[mac_addr]
            rssi = advertisement_data.rssi
            pc_label = self.pc_entry.get().strip()
            
            now = datetime.now()
            date_str = now.strftime("%Y-%m-%d")
            time_str = now.strftime("%H:%M:%S")
            
            self.log(f"{beacon_name} detected: {rssi} dBm")
            self.save_to_csv([date_str, time_str, pc_label, beacon_name, mac_addr, rssi])

    async def run_scanner(self):
        """Worker function untuk asyncio."""
        self.scanner = BleakScanner(self.detection_callback)
        await self.scanner.start()
        self.log("Scanner started...")
        while self.is_scanning:
            await asyncio.sleep(0.5)
        await self.scanner.stop()
        self.log("Scanner stopped.")

    def start_thread(self):
        """Menjalankan asyncio loop dalam thread terpisah."""
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        self.loop.run_until_complete(self.run_scanner())

    def start_logging(self):
        if not self.pc_entry.get().strip():
            messagebox.showwarning("Warning", "Masukkan Label PC terlebih dahulu!")
            return

        self.is_scanning = True
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.pc_entry.config(state="disabled")
        self.status_label.config(text="Status: Scanning...", fg="green")
        
        self.thread = threading.Thread(target=self.start_thread, daemon=True)
        self.thread.start()
        self.log(f"Starting collection for {self.pc_entry.get()}...")

    def stop_logging(self):
        self.is_scanning = False
        self.start_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.pc_entry.config(state="normal")
        self.status_label.config(text="Status: Stopped", fg="red")
        self.log("Requesting stop...")

if __name__ == "__main__":
    root = tk.Tk()
    app = RSSIApp(root)
    root.mainloop()

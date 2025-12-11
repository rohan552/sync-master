import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import queue
from sync_core import SyncEngine

class SyncApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("TNAS Folder Copy")
        self.geometry("800x600")
        
        self.engine = SyncEngine()
        self.is_running = False
        self.queue = queue.Queue()
        
        self.create_widgets()
        self.process_queue()

    def create_widgets(self):
        padded_frame = ttk.Frame(self, padding="20")
        padded_frame.pack(fill=tk.BOTH, expand=True)

        # Source
        ttk.Label(padded_frame, text="Source Folder:").grid(row=0, column=0, sticky="w", pady=5)
        self.source_var = tk.StringVar()
        ttk.Entry(padded_frame, textvariable=self.source_var, width=50).grid(row=0, column=1, pady=5)
        ttk.Button(padded_frame, text="Browse", command=self.browse_source).grid(row=0, column=2, padx=5, pady=5)

        # Destination
        ttk.Label(padded_frame, text="Destination Folder:").grid(row=1, column=0, sticky="w", pady=5)
        self.dest_var = tk.StringVar()
        ttk.Entry(padded_frame, textvariable=self.dest_var, width=50).grid(row=1, column=1, pady=5)
        
        # Credentials
        labelframe = ttk.LabelFrame(padded_frame, text="Authentication (Optional)", padding="10")
        labelframe.grid(row=2, column=0, columnspan=3, sticky="ew", pady=10)
        
        ttk.Label(labelframe, text="Username:").grid(row=0, column=0, sticky="w", padx=5)
        self.user_var = tk.StringVar()
        ttk.Entry(labelframe, textvariable=self.user_var, width=20).grid(row=0, column=1, padx=5)
        
        ttk.Label(labelframe, text="Password:").grid(row=0, column=2, sticky="w", padx=5)
        self.pass_var = tk.StringVar()
        ttk.Entry(labelframe, textvariable=self.pass_var, show="*", width=20).grid(row=0, column=3, padx=5)

        # Progress
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(padded_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.grid(row=3, column=0, columnspan=3, sticky="ew", pady=10)
        
        self.status_label = ttk.Label(padded_frame, text="Ready", anchor="w")
        self.status_label.grid(row=4, column=0, columnspan=3, sticky="we", pady=5)

        # Log Area
        log_frame = ttk.Labelframe(padded_frame, text="Detailed Log", padding="5")
        log_frame.grid(row=5, column=0, columnspan=3, sticky="nsew", pady=5)
        padded_frame.rowconfigure(5, weight=1)
        padded_frame.columnconfigure(1, weight=1)
        
        cols = ("Status", "File", "Details")
        self.log_tree = ttk.Treeview(log_frame, columns=cols, show="headings", height=10)
        self.log_tree.heading("Status", text="Status")
        self.log_tree.heading("File", text="File")
        self.log_tree.heading("Details", text="Details")
        
        self.log_tree.column("Status", width=80, stretch=False)
        self.log_tree.column("File", width=400)
        self.log_tree.column("Details", width=100)
        
        self.log_tree.tag_configure("copied", foreground="green")
        self.log_tree.tag_configure("skipped", foreground="#AA5500") # Orange/Brown
        self.log_tree.tag_configure("error", foreground="red")
        
        scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_tree.yview)
        self.log_tree.configure(yscroll=scrollbar.set)
        
        self.log_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Buttons
        button_frame = ttk.Frame(padded_frame)
        button_frame.grid(row=6, column=0, columnspan=3, pady=10)
        
        self.start_btn = ttk.Button(button_frame, text="Start Copy", command=self.start_sync)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        
        self.stop_btn = ttk.Button(button_frame, text="Stop", command=self.stop_sync, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=5)

    def browse_source(self):
        path = filedialog.askdirectory()
        if path:
            self.source_var.set(path)

    def start_sync(self):
        source = self.source_var.get()
        dest = self.dest_var.get()
        user = self.user_var.get()
        password = self.pass_var.get()

        if not source or not dest:
            messagebox.showerror("Error", "Please provide both source and destination paths.")
            return

        self.is_running = True
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        self.progress_var.set(0)
        self.status_label.config(text="Initializing...")
        
        # Clear log
        for item in self.log_tree.get_children():
            self.log_tree.delete(item)
        
        threading.Thread(target=self.run_process, args=(source, dest, user, password), daemon=True).start()

    def stop_sync(self):
        if self.is_running:
            self.engine.stop()
            self.status_label.config(text="Stopping...")

    def run_process(self, source, dest, user, password):
        try:
            self.queue.put(("status", "Authenticating..."))
            if user and password:
                if not self.engine.connect_share(dest, user, password):
                    self.queue.put(("error", "Authentication failed"))
                    return

            self.queue.put(("status", "Scanning files..."))
            total_files, total_bytes = self.engine.scan_source(source)
            self.queue.put(("status", f"Found {total_files} files ({total_bytes / 1024 / 1024:.2f} MB)"))

            if total_files == 0:
                self.queue.put(("done", "No files to copy."))
                return

            def callback(event_type, data):
                if event_type == "progress":
                    bytes_done = data['bytes']
                    pct = (bytes_done / total_bytes) * 100 if total_bytes > 0 else 0
                    self.queue.put(("update_bar", pct))
                    self.queue.put(("event", (event_type, data)))
                else:
                    self.queue.put(("event", (event_type, data)))

            self.engine.copy_files(source, dest, callback)
            self.queue.put(("done", "Copy Completed Successfully!"))

        except Exception as e:
            self.queue.put(("error", str(e)))

    def process_queue(self):
        try:
            while True:
                msg = self.queue.get_nowait()
                msg_type = msg[0]
                
                if msg_type == "status":
                    self.status_label.config(text=msg[1])
                    
                elif msg_type == "update_bar":
                    self.progress_var.set(msg[1])
                    
                elif msg_type == "event":
                    evt, data = msg[1]
                    if evt == "progress":
                        self.status_label.config(text=f"Copying: {data['current']}")
                        
                    elif evt == "success":
                        status = data['status']
                        tag = "copied" if status == "Copied" else "skipped"
                        self.log_tree.insert("", "0", values=(status, data['file'], f"{data['size']:,} bytes"), tags=(tag,))
                        
                    elif evt == "error":
                        self.log_tree.insert("", "0", values=("Error", data['file'], data['error']), tags=("error",))
                        
                elif msg_type == "done":
                    self.status_label.config(text=msg[1])
                    self.reset_ui()
                    messagebox.showinfo("Success", msg[1])
                    
                elif msg_type == "error":
                    self.status_label.config(text=f"Error: {msg[1]}")
                    self.reset_ui()
                    messagebox.showerror("Error", msg[1])
                    
        except queue.Empty:
            pass
        
        self.after(100, self.process_queue)

    def reset_ui(self):
        self.is_running = False
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)

if __name__ == "__main__":
    try:
        print("Starting GUI...")
        app = SyncApp()
        print("Entering mainloop...")
        app.mainloop()
    except Exception as e:
        print(f"GUI Error: {e}")
        input("Press Enter to exit...")

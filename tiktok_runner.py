import importlib.util
import os
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path

selected_file = {"path": None}

def resolve_embedded_script() -> Path | None:
    candidates = []
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        meipass = Path(sys._MEIPASS)
        candidates.append(meipass / "automation" / "tiktok_automation.py")
        candidates.append(meipass / "tiktok_automation.py")
    base = Path(__file__).resolve().parent
    candidates.append(base / "automation" / "tiktok_automation.py")
    candidates.append(base / "tiktok_automation.py")
    for p in candidates:
        if p.exists() and p.is_file():
            return p
    return None

def append_log(text: str):
    log_box.configure(state="normal")
    log_box.insert("end", text + "\n")
    log_box.see("end")
    log_box.configure(state="disabled")

def pick_file():
    path = filedialog.askopenfilename(
        title="Numbers File Select Karein",
        filetypes=[("Text / CSV Files", "*.txt *.csv"), ("All Files", "*.*")],
    )
    if path:
        selected_file["path"] = path
        lbl_file.config(text=f"File: {Path(path).name}")
        status_var.set("File ready. Start Automation dabayein.")
        append_log(f"[FILE] {path}")

def run_embedded_script(script_path: Path, numbers_file: str):
    os.environ["NUMBERS_FILE"] = numbers_file
    os.environ["TIKTOK_NUMBERS_FILE"] = numbers_file
    sys.argv = [str(script_path), numbers_file]

    spec = importlib.util.spec_from_file_location("embedded_tiktok_automation", str(script_path))
    if spec is None or spec.loader is None:
        raise RuntimeError("Embedded script load nahi ho saka.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    if hasattr(module, "run_tiktok") and callable(module.run_tiktok):
        return module.run_tiktok(numbers_file)
    if hasattr(module, "main") and callable(module.main):
        return module.main()
    return "Executed"

def start_automation():
    numbers_file = selected_file["path"]
    if not numbers_file:
        messagebox.showwarning("File Missing", "Pehle numbers file upload karein.")
        return

    script_path = resolve_embedded_script()
    if not script_path:
        messagebox.showerror("Script Missing", "Embedded automation script nahi mili.")
        return

    btn_upload.config(state="disabled")
    btn_start.config(state="disabled")
    status_var.set("Automation chal rahi hai...")
    append_log(f"[START] {script_path.name}")

    def worker():
        try:
            result = run_embedded_script(script_path, numbers_file)
            msg = f"Completed: {result}"
            root.after(0, lambda: append_log(f"[DONE] {result}"))
        except Exception as exc:
            msg = f"Error: {exc}"
            root.after(0, lambda: append_log(f"[ERROR] {exc}"))
        finally:
            def finish():
                status_var.set(msg)
                btn_upload.config(state="normal")
                btn_start.config(state="normal")
            root.after(0, finish)

    threading.Thread(target=worker, daemon=True).start()

root = tk.Tk()
root.title("TikTok Automation App")
root.geometry("520x340")

btn_upload = tk.Button(root, text="1. Upload Numbers File", command=pick_file, width=34, height=2)
btn_upload.pack(pady=(18, 6))

lbl_file = tk.Label(root, text="File: koi file select nahi", fg="#555555")
lbl_file.pack()

btn_start = tk.Button(root, text="2. Start Automation", command=start_automation, width=34, height=2)
btn_start.pack(pady=10)

status_var = tk.StringVar(value="Ready")
tk.Label(root, textvariable=status_var, fg="#1d4ed8", wraplength=480).pack()

log_box = tk.Text(root, height=8, width=62, state="disabled")
log_box.pack(padx=14, pady=(10, 12), fill="both", expand=True)

root.mainloop()

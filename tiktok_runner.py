import importlib.util
import os
import sys
import threading
import tkinter as tk
import traceback
from pathlib import Path
from tkinter import filedialog, messagebox

selected_file = {"path": None}


def resolve_script() -> Path | None:
    candidates = []
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        meipass = Path(sys._MEIPASS)
        candidates += [
            meipass / "automation" / "tiktok_automation.py",
            meipass / "tiktok_automation.py",
        ]
    base = Path(__file__).resolve().parent
    candidates += [
        base / "automation" / "tiktok_automation.py",
        base / "tiktok_automation.py",
    ]
    for p in candidates:
        if p.exists() and p.is_file():
            return p
    return None


def log(msg: str):
    log_box.configure(state="normal")
    log_box.insert("end", msg + "\n")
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
        log(f"[FILE] {path}")


def run_embedded(script_path: Path, numbers_file: str):
    nf = str(Path(numbers_file).resolve())
    for key in ("NUMBERS_FILE", "TIKTOK_NUMBERS_FILE", "NUMBERS_PATH", "NUMBER_FILE", "PHONE_NUMBER"):
        os.environ[key] = nf
    sys.argv = [str(script_path), nf]

    work_dir = Path(nf).parent
    if work_dir.exists():
        os.chdir(work_dir)

    spec = importlib.util.spec_from_file_location("embedded_tiktok_automation", str(script_path))
    if spec is None or spec.loader is None:
        raise RuntimeError("Embedded script load nahi ho saka.")
    mod = importlib.util.module_from_spec(spec)
    mod.NUMBERS_FILE = nf
    mod.phone_number = nf
    spec.loader.exec_module(mod)

    for hook_name in ("run_tiktok", "main"):
        hook = getattr(mod, hook_name, None)
        if callable(hook):
            return hook(nf) if hook_name == "run_tiktok" else hook()
    return "Executed"


def start_automation():
    numbers_file = selected_file["path"]
    if not numbers_file:
        messagebox.showwarning("File Missing", "Pehle numbers file upload karein.")
        return
    script_path = resolve_script()
    if not script_path:
        messagebox.showerror("Script Missing", "Embedded script nahi mili.")
        return

    btn_upload.config(state="disabled")
    btn_start.config(state="disabled")
    status_var.set("Automation chal rahi hai...")
    log(f"[START] {script_path.name}")

    def worker():
        msg = "Error: unknown"
        try:
            res = run_embedded(script_path, numbers_file)
            msg = f"Completed: {res}"
            root.after(0, lambda r=res: log(f"[DONE] {r}"))
        except Exception as exc:
            tb = traceback.format_exc()
            msg = f"Error: {exc}"
            root.after(0, lambda t=tb: log(t))
        finally:
            root.after(
                0,
                lambda m=msg: (
                    status_var.set(m),
                    btn_upload.config(state="normal"),
                    btn_start.config(state="normal"),
                ),
            )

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

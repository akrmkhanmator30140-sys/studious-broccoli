
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import webbrowser
import os
import json
from datetime import datetime

APP = "AKRAM AI COMEDY STUDIO"
FOLDER = r"C:\AKRAM-AI-COMEDY"
os.makedirs(FOLDER, exist_ok=True)

SITES = [
    ("ChatGPT", "https://chatgpt.com/"),
    ("Gemini", "https://gemini.google.com/"),
    ("Copilot", "https://copilot.microsoft.com/"),
    ("DeepSeek", "https://chat.deepseek.com/"),
    ("Perplexity", "https://www.perplexity.ai/"),
    ("Google Flow", "https://labs.google/fx/tools/flow"),
    ("PixVerse", "https://pixverse.ai/"),
    ("Pika", "https://pika.art/"),
    ("Runway", "https://runwayml.com/"),
    ("LTX Studio", "https://ltx.studio/"),
    ("Leonardo AI", "https://leonardo.ai/"),
    ("Ideogram", "https://ideogram.ai/"),
    ("Speechma", "https://speechma.com/"),
    ("ElevenLabs", "https://elevenlabs.io/"),
    ("Fliki", "https://fliki.ai/"),
    ("HeyGen", "https://www.heygen.com/"),
    ("VEED", "https://www.veed.io/"),
    ("Clipchamp", "https://clipchamp.com/"),
    ("Canva", "https://www.canva.com/"),
    ("CapCut", "https://www.capcut.com/")
]

BG = "#08150F"
PANEL = "#10251A"
GREEN = "#174D32"
GOLD = "#D8B45A"
WHITE = "#F1F5F1"
MUTED = "#A7B8AA"

root = tk.Tk()
root.title(APP)
root.geometry("1150x760")
root.minsize(950, 650)
root.configure(bg=BG)

style = ttk.Style()
style.theme_use("clam")
style.configure("TNotebook", background=BG, borderwidth=0)
style.configure("TNotebook.Tab", background=PANEL,
                foreground=WHITE, padding=(18, 10))
style.map("TNotebook.Tab",
          background=[("selected", GREEN)],
          foreground=[("selected", GOLD)])

def make_button(parent, text, command, width=20):
    return tk.Button(
        parent, text=text, command=command,
        bg=GREEN, fg=WHITE, activebackground=GOLD,
        activeforeground=BG, relief="flat",
        font=("Segoe UI", 10, "bold"),
        cursor="hand2", width=width, pady=9
    )

def open_site(url):
    webbrowser.open(url)

def status(text):
    status_label.config(text="STATUS: " + text)

def get_script():
    return script_box.get("1.0", "end-1c")

def copy_prompt():
    topic = topic_entry.get().strip()
    if not topic:
        messagebox.showwarning("Topic", "Comedy ka topic likhiye.")
        return

    prompt = f"""
AKRAM AI COMEDY STUDIO

Mere liye Hindi mein ek original comedy video script banao.

Topic: {topic}

Requirements:
- Mazedaar dialogues
- Scene by scene story
- Har character ka dialogue alag
- Har scene ke liye visual prompt
- Hindi voice instructions
- Short video ke liye engaging ending

Pehle sirf script banao.
Koi video generate mat karo jab tak main approval na doon.
"""

    root.clipboard_clear()
    root.clipboard_append(prompt)
    root.update()
    status("Prompt copied. ChatGPT mein paste karein.")
    messagebox.showinfo(
        "Prompt Ready",
        "Prompt copy ho gaya!\nChatGPT khulega. Wahan Ctrl+V dabayein."
    )
    webbrowser.open("https://chatgpt.com/")

def approve_script():
    if not get_script().strip():
        messagebox.showwarning("Approval", "Pehle script paste karein.")
        return

    if messagebox.askyesno(
        "Approval",
        "Kya aap is script ko approve karte hain?"
    ):
        status("Script Approved")
        messagebox.showinfo(
            "Approved",
            "Script approve ho gayi. Ab next step ke liye taiyar hain."
        )

def save_project():
    data = {
        "topic": topic_entry.get(),
        "script": get_script(),
        "saved": datetime.now().isoformat()
    }
    path = filedialog.asksaveasfilename(
        initialdir=FOLDER,
        defaultextension=".json",
        filetypes=[("Project", "*.json")]
    )
    if path:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        status("Project saved")
        messagebox.showinfo("Saved", "Project save ho gaya.")

def load_project():
    path = filedialog.askopenfilename(
        initialdir=FOLDER,
        filetypes=[("Project", "*.json")]
    )
    if path:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        topic_entry.delete(0, "end")
        topic_entry.insert(0, data.get("topic", ""))
        script_box.delete("1.0", "end")
        script_box.insert("1.0", data.get("script", ""))
        status("Project loaded")

# Header
header = tk.Frame(root, bg=PANEL, pady=18)
header.pack(fill="x")

tk.Label(
    header, text="AKRAM AI COMEDY STUDIO",
    bg=PANEL, fg=GOLD,
    font=("Segoe UI", 23, "bold")
).pack()

tk.Label(
    header, text="FREE EDITION  |  HUMAN APPROVAL MODE",
    bg=PANEL, fg=MUTED,
    font=("Segoe UI", 9)
).pack(pady=5)

# Main tabs
tabs = ttk.Notebook(root)
tabs.pack(fill="both", expand=True, padx=15, pady=15)

home = tk.Frame(tabs, bg=BG)
websites = tk.Frame(tabs, bg=BG)
tabs.add(home, text="DASHBOARD")
tabs.add(websites, text="20 AI WEBSITES")

# Dashboard
tk.Label(
    home, text="COMEDY VIDEO WORKSPACE",
    bg=BG, fg=GOLD,
    font=("Segoe UI", 17, "bold")
).pack(anchor="w", padx=20, pady=15)

tk.Label(
    home, text="Comedy ka topic likhiye:",
    bg=BG, fg=WHITE,
    font=("Segoe UI", 11)
).pack(anchor="w", padx=20)

topic_entry = tk.Entry(
    home, font=("Segoe UI", 12),
    bg=PANEL, fg=WHITE,
    insertbackground=WHITE, relief="flat"
)
topic_entry.pack(fill="x", padx=20, pady=10, ipady=9)

make_button(
    home, "1. CHATGPT SE SCRIPT BANAYEIN",
    copy_prompt, 30
).pack(anchor="w", padx=20, pady=8)

tk.Label(
    home, text="ChatGPT se mili script yahan paste karein:",
    bg=BG, fg=WHITE,
    font=("Segoe UI", 11)
).pack(anchor="w", padx=20, pady=(12, 5))

script_box = tk.Text(
    home, height=13, wrap="word",
    bg=PANEL, fg=WHITE,
    insertbackground=WHITE,
    font=("Segoe UI", 11),
    relief="flat"
)
script_box.pack(fill="both", expand=True, padx=20, pady=5)

buttons = tk.Frame(home, bg=BG)
buttons.pack(fill="x", padx=20, pady=12)

make_button(
    buttons, "APPROVE SCRIPT", approve_script
).pack(side="left", padx=5)

make_button(
    buttons, "SAVE PROJECT", save_project
).pack(side="left", padx=5)

make_button(
    buttons, "LOAD PROJECT", load_project
).pack(side="left", padx=5)

# Websites panel
tk.Label(
    websites, text="AI WEBSITE CONTROL CENTER",
    bg=BG, fg=GOLD,
    font=("Segoe UI", 17, "bold")
).pack(pady=18)

tk.Label(
    websites,
    text="Website kholne ke liye button dabayein.",
    bg=BG, fg=MUTED
).pack(pady=5)

site_frame = tk.Frame(websites, bg=BG)
site_frame.pack(fill="both", expand=True, padx=20, pady=15)

for i, (name, url) in enumerate(SITES):
    btn = make_button(
        site_frame, name,
        lambda link=url: open_site(link), 20
    )
    btn.grid(row=i // 4, column=i % 4,
             padx=8, pady=8, sticky="ew")

for col in range(4):
    site_frame.grid_columnconfigure(col, weight=1)

# Footer
status_label = tk.Label(
    root, text="STATUS: READY",
    bg=PANEL, fg=GOLD,
    font=("Segoe UI", 10, "bold"),
    anchor="w", padx=15, pady=10
)
status_label.pack(fill="x", side="bottom")

root.mainloop()

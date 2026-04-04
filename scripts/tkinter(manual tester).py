"""
Dataset Cleaner - Tkinter App
Usage: python dataset_cleaner.py
- Opens a file dialog to load your CSV
- Progress is auto-saved to <your_file>_progress.json
- On reopen, automatically resumes from where you left off
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pandas as pd
import json
import os


# ─── Constants ────────────────────────────────────────────────────────────────
FONT_MAIN   = ("Segoe UI", 11)
FONT_LABEL  = ("Segoe UI", 9, "bold")
FONT_MONO   = ("Consolas", 11)
FONT_BIG    = ("Segoe UI", 13, "bold")
FONT_SMALL  = ("Segoe UI", 9)

BG          = "#0f1117"
BG_CARD     = "#1a1d2e"
BG_INPUT    = "#12141f"
BG_BTN      = "#2a2d3e"
ACCENT      = "#6c63ff"
ACCENT2     = "#a78bfa"
RED         = "#ff6b6b"
YELLOW      = "#ffd700"
FG          = "#e0e0e0"
FG_DIM      = "#888888"
BORDER      = "#2a2d3e"


# ─── State Manager ────────────────────────────────────────────────────────────
class StateManager:
    def __init__(self, csv_path):
        self.csv_path = csv_path
        self.state_path = os.path.splitext(csv_path)[0] + "_progress.json"
        self.state = {
            "current_index": 0,
            "deleted_indices": [],
            "edits": {}  # { "row_index": {"text": ..., "category": ...} }
        }

    def load(self):
        if os.path.exists(self.state_path):
            with open(self.state_path, "r", encoding="utf-8") as f:
                self.state = json.load(f)
            return True
        return False

    def save(self):
        with open(self.state_path, "w", encoding="utf-8") as f:
            json.dump(self.state, f, ensure_ascii=False, indent=2)

    def get_index(self):
        return self.state["current_index"]

    def set_index(self, i):
        self.state["current_index"] = i
        self.save()

    def delete_row(self, i):
        if i not in self.state["deleted_indices"]:
            self.state["deleted_indices"].append(i)
        self.save()

    def undelete_row(self, i):
        if i in self.state["deleted_indices"]:
            self.state["deleted_indices"].remove(i)
        self.save()

    def save_edit(self, i, text, category):
        self.state["edits"][str(i)] = {"text": text, "category": category}
        self.save()

    def is_deleted(self, i):
        return i in self.state["deleted_indices"]

    def get_edit(self, i):
        return self.state["edits"].get(str(i))

    def get_deleted(self):
        return set(self.state["deleted_indices"])

    def stats(self):
        return len(self.state["deleted_indices"]), len(self.state["edits"])


# ─── Main App ─────────────────────────────────────────────────────────────────
class DatasetCleaner(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Dataset Cleaner")
        self.configure(bg=BG)
        self.geometry("780x640")
        self.minsize(640, 520)

        self.df = None
        self.state = None
        self.categories = []
        self.total_rows = 0

        self._build_welcome_screen()
        self.bind_all("<Control-s>", lambda e: self._save_and_next())
        self.bind_all("<Control-d>", lambda e: self._delete_row())
        self.bind_all("<Control-Left>", lambda e: self._go_back())
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ── Welcome Screen ────────────────────────────────────────────────────────
    def _build_welcome_screen(self):
        self._clear()
        frame = tk.Frame(self, bg=BG)
        frame.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(frame, text="🧹", font=("Segoe UI", 48), bg=BG, fg=FG).pack()
        tk.Label(frame, text="Dataset Cleaner", font=("Segoe UI", 20, "bold"), bg=BG, fg=FG).pack(pady=(4, 2))
        tk.Label(frame, text="Load a CSV to start or resume cleaning", font=FONT_MAIN, bg=BG, fg=FG_DIM).pack(pady=(0, 28))

        btn = tk.Button(frame, text="  Open CSV File  ", font=FONT_BIG,
                        bg=ACCENT, fg="white", relief="flat", cursor="hand2",
                        padx=20, pady=10, command=self._load_file)
        btn.pack()

        tk.Label(frame, text="Progress is auto-saved alongside your CSV",
                 font=FONT_SMALL, bg=BG, fg=FG_DIM).pack(pady=(16, 0))

    # ── File Loading ──────────────────────────────────────────────────────────
    def _load_file(self):
        path = filedialog.askopenfilename(filetypes=[("CSV files", "*.csv"), ("All files", "*.*")])
        if not path:
            return

        try:
            self.df = pd.read_csv(path, encoding="utf-8")
        except UnicodeDecodeError:
            self.df = pd.read_csv(path, encoding="latin1")

        # Detect text and category columns
        cols = list(self.df.columns)
        if len(cols) < 2:
            messagebox.showerror("Error", "CSV must have at least 2 columns.")
            return

        # Auto-detect: high cardinality = text, low = category
        self.text_col = None
        self.cat_col = None
        for col in cols:
            if self.df[col].dtype == object:
                ratio = self.df[col].nunique() / len(self.df)
                if ratio > 0.3 and self.text_col is None:
                    self.text_col = col
                elif self.cat_col is None:
                    self.cat_col = col

        # Fallback: just use first two columns
        if not self.text_col:
            self.text_col = cols[0]
        if not self.cat_col:
            self.cat_col = cols[1] if len(cols) > 1 else cols[0]

        self.total_rows = len(self.df)
        self.categories = sorted(self.df[self.cat_col].dropna().unique().tolist())

        self.state = StateManager(path)
        resumed = self.state.load()

        if resumed and self.state.get_index() > 0:
            d, m = self.state.stats()
            ans = messagebox.askyesno(
                "Resume Session",
                f"Found saved progress!\n\n"
                f"  Row: {self.state.get_index()} / {self.total_rows}\n"
                f"  Deleted: {d}  |  Modified: {m}\n\n"
                f"Resume from where you left off?"
            )
            if not ans:
                self.state.state = {"current_index": 0, "deleted_indices": [], "edits": {}}
                self.state.save()

        self._build_cleaner_screen()
        self._load_row(self.state.get_index())

    # ── Cleaner Screen ────────────────────────────────────────────────────────
    def _build_cleaner_screen(self):
        self._clear()

        # ── Top bar ──
        top = tk.Frame(self, bg=BG_CARD, pady=10, padx=16)
        top.pack(fill="x")

        left_top = tk.Frame(top, bg=BG_CARD)
        left_top.pack(side="left", fill="x", expand=True)

        self.lbl_counter = tk.Label(left_top, text="", font=FONT_BIG, bg=BG_CARD, fg=FG)
        self.lbl_counter.pack(side="left")

        self.lbl_stats = tk.Label(left_top, text="", font=FONT_SMALL, bg=BG_CARD, fg=FG_DIM)
        self.lbl_stats.pack(side="left", padx=(14, 0))

        # Jump to row
        right_top = tk.Frame(top, bg=BG_CARD)
        right_top.pack(side="right")

        tk.Label(right_top, text="Jump to:", font=FONT_SMALL, bg=BG_CARD, fg=FG_DIM).pack(side="left", padx=(0, 4))
        self.jump_var = tk.StringVar()
        jump_entry = tk.Entry(right_top, textvariable=self.jump_var, width=7,
                              bg=BG_INPUT, fg=FG, insertbackground=FG,
                              relief="flat", font=FONT_MAIN, bd=4)
        jump_entry.pack(side="left")
        jump_entry.bind("<Return>", lambda e: self._jump_to())
        tk.Button(right_top, text="Go", font=FONT_SMALL, bg=BG_BTN, fg=FG,
                  relief="flat", cursor="hand2", padx=8, command=self._jump_to).pack(side="left", padx=(4, 0))

        # ── Progress bar ──
        prog_frame = tk.Frame(self, bg=BG, pady=6, padx=16)
        prog_frame.pack(fill="x")

        self.progress_var = tk.DoubleVar()
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Accent.Horizontal.TProgressbar",
                        troughcolor=BG_CARD, background=ACCENT,
                        borderwidth=0, thickness=6)
        pb = ttk.Progressbar(prog_frame, variable=self.progress_var,
                             maximum=100, style="Accent.Horizontal.TProgressbar")
        pb.pack(fill="x")

        # ── Status badges ──
        self.badge_frame = tk.Frame(self, bg=BG, padx=16, pady=4)
        self.badge_frame.pack(fill="x")

        # ── Card ──
        card = tk.Frame(self, bg=BG_CARD, bd=0, padx=24, pady=20)
        card.pack(fill="both", expand=True, padx=16, pady=(0, 8))

        # Text field
        tk.Label(card, text="TEXT", font=FONT_LABEL, bg=BG_CARD, fg=ACCENT).pack(anchor="w")
        self.text_box = tk.Text(card, font=FONT_MONO, bg=BG_INPUT, fg=FG,
                                insertbackground=FG, relief="flat",
                                wrap="word", height=7, bd=8,
                                selectbackground=ACCENT)
        self.text_box.pack(fill="x", pady=(4, 16))

        # Category field
        tk.Label(card, text="CATEGORY", font=FONT_LABEL, bg=BG_CARD, fg=ACCENT).pack(anchor="w")

        cat_row = tk.Frame(card, bg=BG_CARD)
        cat_row.pack(fill="x", pady=(4, 0))

        self.cat_var = tk.StringVar()
        self.cat_entry = tk.Entry(cat_row, textvariable=self.cat_var,
                                  font=FONT_MAIN, bg=BG_INPUT, fg=FG,
                                  insertbackground=FG, relief="flat", bd=8,
                                  selectbackground=ACCENT)
        self.cat_entry.pack(side="left", fill="x", expand=True)

        # Dropdown arrow
        self.cat_dropdown_btn = tk.Button(cat_row, text="▾", font=FONT_MAIN,
                                          bg=BG_BTN, fg=FG_DIM, relief="flat",
                                          cursor="hand2", padx=8,
                                          command=self._show_cat_dropdown)
        self.cat_dropdown_btn.pack(side="left", padx=(4, 0))

        # Category suggestion pills frame
        self.pills_frame = tk.Frame(card, bg=BG_CARD)
        self.pills_frame.pack(fill="x", pady=(8, 0))

        self._build_category_pills()

        # ── Action buttons ──
        btn_frame = tk.Frame(self, bg=BG, padx=16, pady=10)
        btn_frame.pack(fill="x")

        btn_configs = [
            ("← Back  (Ctrl+←)", self._go_back, BG_BTN, FG_DIM),
            ("🗑  Delete Row  (Ctrl+D)", self._delete_row, "#1a0a0a", RED),
            ("Save & Next →  (Ctrl+S)", self._save_and_next, ACCENT, "white"),
        ]
        for text, cmd, bg, fg in btn_configs:
            tk.Button(btn_frame, text=text, font=FONT_MAIN,
                      bg=bg, fg=fg, relief="flat", cursor="hand2",
                      padx=16, pady=10, command=cmd).pack(side="left", expand=True, fill="x", padx=4)

        # ── Keyboard hints ──
        hint = tk.Label(self,
                        text="Ctrl+S  Save & Next    Ctrl+D  Delete    Ctrl+←  Back",
                        font=FONT_SMALL, bg=BG, fg="#444")
        hint.pack(pady=(0, 8))

        # ── Export button ──
        export_frame = tk.Frame(self, bg=BG, padx=16, pady=4)
        export_frame.pack(fill="x")
        tk.Button(export_frame, text="⬇  Export Cleaned CSV", font=FONT_MAIN,
                  bg=BG_BTN, fg=FG_DIM, relief="flat", cursor="hand2",
                  padx=16, pady=8, command=self._export).pack(fill="x")

    def _build_category_pills(self):
        for w in self.pills_frame.winfo_children():
            w.destroy()

        top_cats = self.categories[:12]
        for cat in top_cats:
            pill = tk.Label(self.pills_frame, text=cat, font=FONT_SMALL,
                            bg=BG_BTN, fg=FG_DIM, cursor="hand2",
                            padx=8, pady=3, relief="flat")
            pill.pack(side="left", padx=(0, 4), pady=2)
            pill.bind("<Button-1>", lambda e, c=cat: self._set_category(c))
            pill.bind("<Enter>", lambda e, w=pill: w.config(bg=ACCENT, fg="white"))
            pill.bind("<Leave>", lambda e, w=pill: w.config(bg=BG_BTN, fg=FG_DIM))

    # ── Row Loading ───────────────────────────────────────────────────────────
    def _load_row(self, index):
        if index >= self.total_rows:
            self._show_done_screen()
            return

        self.current_index = index
        self.state.set_index(index)

        row = self.df.iloc[index]
        edit = self.state.get_edit(index)

        text_val = edit["text"] if edit else str(row[self.text_col]) if pd.notna(row[self.text_col]) else ""
        cat_val  = edit["category"] if edit else str(row[self.cat_col]) if pd.notna(row[self.cat_col]) else ""

        # Update text box
        self.text_box.config(state="normal")
        self.text_box.delete("1.0", "end")
        self.text_box.insert("1.0", text_val)

        # Update category
        self.cat_var.set(cat_val)

        # Update progress
        pct = (index / self.total_rows) * 100
        self.progress_var.set(pct)
        self.lbl_counter.config(text=f"Row {index + 1} / {self.total_rows}")

        d, m = self.state.stats()
        self.lbl_stats.config(text=f"  Deleted: {d}  |  Modified: {m}")

        # Badges
        for w in self.badge_frame.winfo_children():
            w.destroy()
        if self.state.is_deleted(index):
            tk.Label(self.badge_frame, text=" DELETED ", font=FONT_SMALL,
                     bg="#2a0a0a", fg=RED, padx=6, pady=2).pack(side="left", padx=(0, 6))
        if edit:
            tk.Label(self.badge_frame, text=" MODIFIED ", font=FONT_SMALL,
                     bg="#2a2000", fg=YELLOW, padx=6, pady=2).pack(side="left")

        # Color text box border if deleted
        if self.state.is_deleted(index):
            self.text_box.config(bg="#1a0808")
        else:
            self.text_box.config(bg=BG_INPUT)

        self.text_box.focus_set()

    # ── Actions ───────────────────────────────────────────────────────────────
    def _save_and_next(self, event=None):
        i = self.current_index
        text = self.text_box.get("1.0", "end-1c").strip()
        cat  = self.cat_var.get().strip()

        orig_text = str(self.df.iloc[i][self.text_col])
        orig_cat  = str(self.df.iloc[i][self.cat_col])

        if text != orig_text or cat != orig_cat:
            self.state.save_edit(i, text, cat)
            # Update categories list if new category added
            if cat and cat not in self.categories:
                self.categories = sorted(self.categories + [cat])
                self._build_category_pills()

        # Undelete if they saved (intentional keep)
        if self.state.is_deleted(i):
            self.state.undelete_row(i)

        self._load_row(i + 1)

    def _delete_row(self, event=None):
        i = self.current_index
        if self.state.is_deleted(i):
            self.state.undelete_row(i)
            self._show_toast("↩ Row restored")
        else:
            self.state.delete_row(i)
            self._show_toast("🗑 Row marked for deletion")
        self._load_row(i + 1)

    def _go_back(self, event=None):
        if self.current_index > 0:
            self._load_row(self.current_index - 1)

    def _jump_to(self):
        try:
            n = int(self.jump_var.get()) - 1
            if 0 <= n < self.total_rows:
                self._load_row(n)
                self.jump_var.set("")
            else:
                self._show_toast(f"Row must be between 1 and {self.total_rows}")
        except ValueError:
            pass

    def _set_category(self, cat):
        self.cat_var.set(cat)

    def _show_cat_dropdown(self):
        menu = tk.Menu(self, tearoff=0, bg=BG_CARD, fg=FG,
                       activebackground=ACCENT, activeforeground="white",
                       relief="flat", bd=0, font=FONT_MAIN)
        for cat in self.categories:
            menu.add_command(label=cat, command=lambda c=cat: self._set_category(c))
        try:
            menu.tk_popup(self.cat_dropdown_btn.winfo_rootx(),
                          self.cat_dropdown_btn.winfo_rooty() + self.cat_dropdown_btn.winfo_height())
        finally:
            menu.grab_release()

    # ── Export ────────────────────────────────────────────────────────────────
    def _export(self):
        out_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            title="Save Cleaned CSV"
        )
        if not out_path:
            return

        cleaned = self.df.copy()

        # Apply edits
        for idx_str, edit in self.state.state["edits"].items():
            idx = int(idx_str)
            cleaned.at[idx, self.text_col] = edit["text"]
            cleaned.at[idx, self.cat_col]  = edit["category"]

        # Remove deleted rows
        deleted = self.state.get_deleted()
        cleaned = cleaned.drop(index=list(deleted)).reset_index(drop=True)

        cleaned.to_csv(out_path, index=False, encoding="utf-8")
        d, m = self.state.stats()
        messagebox.showinfo("Export Complete",
                            f"✅ Saved to:\n{out_path}\n\n"
                            f"Rows removed: {d}\n"
                            f"Rows modified: {m}\n"
                            f"Final row count: {len(cleaned)}")

    # ── Done Screen ───────────────────────────────────────────────────────────
    def _show_done_screen(self):
        self._clear()
        frame = tk.Frame(self, bg=BG)
        frame.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(frame, text="🎉", font=("Segoe UI", 48), bg=BG, fg=FG).pack()
        tk.Label(frame, text="All rows reviewed!", font=("Segoe UI", 20, "bold"), bg=BG, fg=FG).pack(pady=(4, 2))

        d, m = self.state.stats()
        tk.Label(frame, text=f"Deleted: {d}   Modified: {m}   Total: {self.total_rows}",
                 font=FONT_MAIN, bg=BG, fg=FG_DIM).pack(pady=(0, 24))

        tk.Button(frame, text="  ⬇  Export Cleaned CSV  ", font=FONT_BIG,
                  bg=ACCENT, fg="white", relief="flat", cursor="hand2",
                  padx=20, pady=10, command=self._export).pack(pady=(0, 10))

        tk.Button(frame, text="Start Over", font=FONT_MAIN,
                  bg=BG_BTN, fg=FG_DIM, relief="flat", cursor="hand2",
                  padx=16, pady=8, command=lambda: self._load_row(0)).pack()

    # ── Toast ─────────────────────────────────────────────────────────────────
    def _show_toast(self, msg):
        toast = tk.Label(self, text=msg, font=FONT_SMALL,
                         bg=BG_BTN, fg=FG, padx=14, pady=7, relief="flat")
        toast.place(relx=0.5, rely=0.95, anchor="center")
        self.after(1800, toast.destroy)

    # ── Helpers ───────────────────────────────────────────────────────────────
    def _clear(self):
        for w in self.winfo_children():
            w.destroy()

    def _on_close(self):
        if self.state:
            self.state.save()
        self.destroy()


# ─── Entry Point ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = DatasetCleaner()
    app.mainloop()


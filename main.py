import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import hashlib
import secrets
import string
import os

# ── colours ─────────────────────────────────────────────────────────────────
BG_DARK   = "#1e1e2e"   # sidebar
BG_PANEL  = "#313244"   # sidebar item hover / active
BG_LIGHT  = "#cdd6f4"   # main content background text colour
BG_MAIN   = "#181825"   # main content area
ACCENT    = "#89b4fa"   # buttons / highlights
ACCENT2   = "#a6e3a1"   # success green
DANGER    = "#f38ba8"   # red
TEXT      = "#cdd6f4"   # primary text
TEXT_DIM  = "#6c7086"   # muted text
ENTRY_BG  = "#313244"
ENTRY_FG  = "#cdd6f4"
BORDER    = "#45475a"

FONT_TITLE = ("Segoe UI", 18, "bold")
FONT_HEAD  = ("Segoe UI", 11, "bold")
FONT_BODY  = ("Segoe UI", 10)
FONT_SMALL = ("Segoe UI", 9)


# ── helpers ──────────────────────────────────────────────────────────────────
def hash_password(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()


def generate_password(length: int = 16) -> str:
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
    return "".join(secrets.choice(alphabet) for _ in range(length))


def styled_button(parent, text, command, color=ACCENT, **kw):
    btn = tk.Button(
        parent, text=text, command=command,
        bg=color, fg=BG_DARK, activebackground=color,
        font=FONT_BODY, relief="flat", cursor="hand2",
        padx=14, pady=6, bd=0, **kw
    )
    return btn


def styled_entry(parent, show=None, **kw):
    e = tk.Entry(
        parent, bg=ENTRY_BG, fg=ENTRY_FG,
        insertbackground=ACCENT, relief="flat",
        font=FONT_BODY, show=show, **kw
    )
    return e


def styled_label(parent, text, **kw):
    return tk.Label(parent, text=text, bg=kw.pop("bg", BG_MAIN),
                    fg=kw.pop("fg", TEXT), font=kw.pop("font", FONT_BODY), **kw)


# ── Database ─────────────────────────────────────────────────────────────────
class Database:
    def __init__(self):
        db_dir = os.path.join(os.path.expanduser("~"), ".password_vault")
        os.makedirs(db_dir, exist_ok=True)
        self.path = os.path.join(db_dir, "vault.db")
        self._init_schema()

    def _conn(self):
        return sqlite3.connect(self.path)

    def _init_schema(self):
        with self._conn() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS users (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                name     TEXT NOT NULL,
                email    TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL
            )""")
            c.execute("""CREATE TABLE IF NOT EXISTS passwords (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id  INTEGER NOT NULL,
                webname  TEXT NOT NULL,
                username TEXT NOT NULL,
                password TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )""")

    # ── auth ─────────────────────────────────────────────────────────────────
    def register(self, name, email, password):
        try:
            with self._conn() as c:
                c.execute(
                    "INSERT INTO users (name, email, password) VALUES (?,?,?)",
                    (name, email, hash_password(password))
                )
            return True, "Account created successfully."
        except sqlite3.IntegrityError:
            return False, "An account with that email already exists."

    def login(self, email, password):
        with self._conn() as c:
            row = c.execute(
                "SELECT id, name FROM users WHERE email=? AND password=?",
                (email, hash_password(password))
            ).fetchone()
        return row  # (id, name) or None

    # ── vault ────────────────────────────────────────────────────────────────
    def add_entry(self, user_id, webname, username, password):
        with self._conn() as c:
            c.execute(
                "INSERT INTO passwords (user_id, webname, username, password) VALUES (?,?,?,?)",
                (user_id, webname, username, password)
            )

    def get_entries(self, user_id, search=""):
        with self._conn() as c:
            if search:
                rows = c.execute(
                    "SELECT id, webname, username, password FROM passwords "
                    "WHERE user_id=? AND (webname LIKE ? OR username LIKE ?)",
                    (user_id, f"%{search}%", f"%{search}%")
                ).fetchall()
            else:
                rows = c.execute(
                    "SELECT id, webname, username, password FROM passwords WHERE user_id=?",
                    (user_id,)
                ).fetchall()
        return rows

    def update_entry(self, entry_id, webname, username, password):
        with self._conn() as c:
            c.execute(
                "UPDATE passwords SET webname=?, username=?, password=? WHERE id=?",
                (webname, username, password, entry_id)
            )

    def delete_entry(self, entry_id):
        with self._conn() as c:
            c.execute("DELETE FROM passwords WHERE id=?", (entry_id,))


# ── Login / Register Window ──────────────────────────────────────────────────
class AuthWindow(tk.Tk):
    def __init__(self, db: Database):
        super().__init__()
        self.db = db
        self.title("Password Vault")
        self.geometry("420x520")
        self.resizable(False, False)
        self.configure(bg=BG_DARK)
        self._build_login()

    # ── shared ───────────────────────────────────────────────────────────────
    def _clear(self):
        for w in self.winfo_children():
            w.destroy()

    def _label_field(self, parent, row, label_text, show=None):
        tk.Label(parent, text=label_text, bg=BG_DARK, fg=TEXT_DIM,
                 font=FONT_SMALL).grid(row=row, column=0, sticky="w", pady=(8, 0))
        e = styled_entry(parent, show=show, width=30)
        e.grid(row=row + 1, column=0, sticky="ew", ipady=6, pady=(2, 0))
        return e

    # ── login form ───────────────────────────────────────────────────────────
    def _build_login(self):
        self._clear()
        outer = tk.Frame(self, bg=BG_DARK, padx=40, pady=40)
        outer.pack(fill="both", expand=True)
        outer.columnconfigure(0, weight=1)

        tk.Label(outer, text="Password Vault", bg=BG_DARK, fg=ACCENT,
                 font=FONT_TITLE).grid(row=0, column=0, pady=(0, 4))
        tk.Label(outer, text="Sign in to continue", bg=BG_DARK, fg=TEXT_DIM,
                 font=FONT_SMALL).grid(row=1, column=0, pady=(0, 20))

        self._email_e = self._label_field(outer, 2, "Email address")
        self._pass_e  = self._label_field(outer, 4, "Password", show="•")

        self._err_lbl = tk.Label(outer, text="", bg=BG_DARK, fg=DANGER, font=FONT_SMALL)
        self._err_lbl.grid(row=6, column=0, pady=(6, 0))

        btn = styled_button(outer, "Sign In", self._do_login)
        btn.grid(row=7, column=0, sticky="ew", pady=(16, 0), ipady=2)

        sep = tk.Frame(outer, bg=BORDER, height=1)
        sep.grid(row=8, column=0, sticky="ew", pady=20)

        tk.Label(outer, text="Don't have an account?", bg=BG_DARK,
                 fg=TEXT_DIM, font=FONT_SMALL).grid(row=9, column=0)
        reg = tk.Button(outer, text="Create account →", bg=BG_DARK, fg=ACCENT,
                        font=FONT_SMALL, relief="flat", cursor="hand2",
                        activebackground=BG_DARK, activeforeground=ACCENT,
                        command=self._build_register)
        reg.grid(row=10, column=0, pady=(4, 0))

    def _do_login(self):
        email = self._email_e.get().strip()
        pw    = self._pass_e.get()
        if not email or not pw:
            self._err_lbl.config(text="Please fill in all fields.")
            return
        result = self.db.login(email, pw)
        if result:
            user_id, name = result
            self.destroy()
            PasswordVault(self.db, user_id, name).mainloop()
        else:
            self._err_lbl.config(text="Incorrect email or password.")

    # ── register form ─────────────────────────────────────────────────────────
    def _build_register(self):
        self._clear()
        outer = tk.Frame(self, bg=BG_DARK, padx=40, pady=30)
        outer.pack(fill="both", expand=True)
        outer.columnconfigure(0, weight=1)

        tk.Label(outer, text="Create Account", bg=BG_DARK, fg=ACCENT,
                 font=FONT_TITLE).grid(row=0, column=0, pady=(0, 4))
        tk.Label(outer, text="Fill in the details below", bg=BG_DARK, fg=TEXT_DIM,
                 font=FONT_SMALL).grid(row=1, column=0, pady=(0, 10))

        self._reg_name  = self._label_field(outer, 2, "Full name")
        self._reg_email = self._label_field(outer, 4, "Email address")
        self._reg_pass  = self._label_field(outer, 6, "Password", show="•")
        self._reg_conf  = self._label_field(outer, 8, "Confirm password", show="•")

        self._reg_err = tk.Label(outer, text="", bg=BG_DARK, fg=DANGER, font=FONT_SMALL)
        self._reg_err.grid(row=10, column=0, pady=(6, 0))

        styled_button(outer, "Create Account", self._do_register).grid(
            row=11, column=0, sticky="ew", pady=(12, 0), ipady=2)
        tk.Button(outer, text="← Back to sign in", bg=BG_DARK, fg=ACCENT,
                  font=FONT_SMALL, relief="flat", cursor="hand2",
                  activebackground=BG_DARK, activeforeground=ACCENT,
                  command=self._build_login).grid(row=12, column=0, pady=(10, 0))

    def _do_register(self):
        name    = self._reg_name.get().strip()
        email   = self._reg_email.get().strip()
        pw      = self._reg_pass.get()
        confirm = self._reg_conf.get()
        if not all([name, email, pw, confirm]):
            self._reg_err.config(text="Please fill in all fields.")
            return
        if pw != confirm:
            self._reg_err.config(text="Passwords do not match.")
            return
        if len(pw) < 6:
            self._reg_err.config(text="Password must be at least 6 characters.")
            return
        ok, msg = self.db.register(name, email, pw)
        if ok:
            messagebox.showinfo("Success", msg, parent=self)
            self._build_login()
        else:
            self._reg_err.config(text=msg)


# ── Main Vault Window ────────────────────────────────────────────────────────
class PasswordVault(tk.Tk):
    def __init__(self, db: Database, user_id: int, username: str):
        super().__init__()
        self.db       = db
        self.user_id  = user_id
        self.username = username

        self.title("Password Vault")
        self.geometry("900x600")
        self.minsize(700, 480)
        self.configure(bg=BG_MAIN)

        self._build_layout()
        self._show_list()

    # ── layout ────────────────────────────────────────────────────────────────
    def _build_layout(self):
        # sidebar
        self.sidebar = tk.Frame(self, bg=BG_DARK, width=200)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # logo / title
        tk.Label(self.sidebar, text="🔐", bg=BG_DARK, fg=ACCENT,
                 font=("Segoe UI", 24)).pack(pady=(30, 4))
        tk.Label(self.sidebar, text="Vault", bg=BG_DARK, fg=TEXT,
                 font=FONT_TITLE).pack()
        tk.Label(self.sidebar, text=f"Hi, {self.username}", bg=BG_DARK,
                 fg=TEXT_DIM, font=FONT_SMALL).pack(pady=(4, 24))

        # nav items
        self._nav_btns = {}
        nav_items = [
            ("list",     "  All Passwords"),
            ("add",      "  Add Password"),
            ("generate", "  Generate"),
        ]
        for key, label in nav_items:
            b = tk.Button(
                self.sidebar, text=label, anchor="w",
                bg=BG_DARK, fg=TEXT, activebackground=BG_PANEL,
                activeforeground=ACCENT, font=FONT_BODY,
                relief="flat", cursor="hand2", padx=20, pady=10,
                command=lambda k=key: self._nav(k)
            )
            b.pack(fill="x")
            self._nav_btns[key] = b

        # logout at bottom
        tk.Frame(self.sidebar, bg=BORDER, height=1).pack(fill="x", side="bottom", pady=0)
        tk.Button(
            self.sidebar, text="  Log Out", anchor="w",
            bg=BG_DARK, fg=DANGER, activebackground=BG_PANEL,
            activeforeground=DANGER, font=FONT_BODY,
            relief="flat", cursor="hand2", padx=20, pady=10,
            command=self._logout
        ).pack(fill="x", side="bottom")

        # main content area
        self.content = tk.Frame(self, bg=BG_MAIN)
        self.content.pack(side="left", fill="both", expand=True)

    def _nav(self, key):
        for k, b in self._nav_btns.items():
            b.config(bg=BG_PANEL if k == key else BG_DARK,
                     fg=ACCENT if k == key else TEXT)
        {"list": self._show_list,
         "add":  self._show_add,
         "generate": self._show_generate}[key]()

    def _clear_content(self):
        for w in self.content.winfo_children():
            w.destroy()

    def _logout(self):
        self.destroy()
        AuthWindow(self.db).mainloop()

    # ── view: list ────────────────────────────────────────────────────────────
    def _show_list(self):
        self._nav("list")
        self._clear_content()

        # header row
        header = tk.Frame(self.content, bg=BG_MAIN)
        header.pack(fill="x", padx=24, pady=(24, 12))

        tk.Label(header, text="All Passwords", bg=BG_MAIN, fg=TEXT,
                 font=FONT_TITLE).pack(side="left")

        search_frame = tk.Frame(header, bg=ENTRY_BG)
        search_frame.pack(side="right")
        self._search_var = tk.StringVar()
        self._search_var.trace_add("write", lambda *_: self._refresh_tree())
        se = tk.Entry(search_frame, textvariable=self._search_var,
                      bg=ENTRY_BG, fg=ENTRY_FG, insertbackground=ACCENT,
                      font=FONT_BODY, relief="flat", width=22)
        se.pack(side="left", ipady=6, padx=(10, 4))
        tk.Label(search_frame, text="🔍", bg=ENTRY_BG, fg=TEXT_DIM,
                 font=FONT_BODY).pack(side="right", padx=(0, 8))

        # treeview
        tree_frame = tk.Frame(self.content, bg=BG_MAIN)
        tree_frame.pack(fill="both", expand=True, padx=24, pady=(0, 12))

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Vault.Treeview",
                        background=ENTRY_BG, foreground=TEXT,
                        fieldbackground=ENTRY_BG, font=FONT_BODY,
                        rowheight=32, borderwidth=0)
        style.configure("Vault.Treeview.Heading",
                        background=BG_DARK, foreground=ACCENT,
                        font=FONT_HEAD, relief="flat", borderwidth=0)
        style.map("Vault.Treeview", background=[("selected", BG_PANEL)])

        cols = ("Website", "Username", "Password")
        self.tree = ttk.Treeview(tree_frame, columns=cols, show="headings",
                                 style="Vault.Treeview", selectmode="browse")
        for col in cols:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=200, anchor="w")
        self.tree.column("Password", width=220)

        sb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        self.tree.bind("<Double-1>", lambda e: self._open_edit_dialog())
        self.tree.bind("<Button-3>", self._context_menu)

        # action bar
        bar = tk.Frame(self.content, bg=BG_MAIN)
        bar.pack(fill="x", padx=24, pady=(0, 20))
        styled_button(bar, "Edit", self._open_edit_dialog).pack(side="left", padx=(0, 8))
        styled_button(bar, "Delete", self._delete_selected, color=DANGER).pack(side="left")
        self._copy_msg = tk.Label(bar, text="", bg=BG_MAIN, fg=ACCENT2, font=FONT_SMALL)
        self._copy_msg.pack(side="left", padx=12)

        self._refresh_tree()

    def _refresh_tree(self):
        self.tree.delete(*self.tree.get_children())
        search = self._search_var.get().strip() if hasattr(self, "_search_var") else ""
        for row in self.db.get_entries(self.user_id, search):
            entry_id, webname, username, password = row
            self.tree.insert("", "end", iid=str(entry_id),
                             values=(webname, username, "•" * len(password)))

    def _context_menu(self, event):
        item = self.tree.identify_row(event.y)
        if not item:
            return
        self.tree.selection_set(item)
        menu = tk.Menu(self, tearoff=0, bg=BG_DARK, fg=TEXT,
                       activebackground=BG_PANEL, activeforeground=ACCENT,
                       font=FONT_SMALL, relief="flat")
        menu.add_command(label="Copy username", command=self._copy_username)
        menu.add_command(label="Copy password", command=self._copy_password)
        menu.add_separator()
        menu.add_command(label="Edit",   command=self._open_edit_dialog)
        menu.add_command(label="Delete", command=self._delete_selected)
        menu.tk_popup(event.x_root, event.y_root)

    def _copy_username(self):
        sel = self.tree.selection()
        if not sel:
            return
        rows = self.db.get_entries(self.user_id)
        entry = next((r for r in rows if str(r[0]) == sel[0]), None)
        if entry:
            self.clipboard_clear(); self.clipboard_append(entry[2])
            self._flash("Username copied!")

    def _copy_password(self):
        sel = self.tree.selection()
        if not sel:
            return
        rows = self.db.get_entries(self.user_id)
        entry = next((r for r in rows if str(r[0]) == sel[0]), None)
        if entry:
            self.clipboard_clear(); self.clipboard_append(entry[3])
            self._flash("Password copied!")

    def _flash(self, msg):
        self._copy_msg.config(text=msg)
        self.after(2000, lambda: self._copy_msg.config(text=""))

    def _delete_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("No Selection", "Please select an entry first.", parent=self)
            return
        entry_id = int(sel[0])
        if messagebox.askyesno("Confirm Delete",
                               "Delete this entry? This cannot be undone.", parent=self):
            self.db.delete_entry(entry_id)
            self._refresh_tree()

    def _open_edit_dialog(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("No Selection", "Please select an entry first.", parent=self)
            return
        entry_id = int(sel[0])
        rows = self.db.get_entries(self.user_id)
        entry = next((r for r in rows if r[0] == entry_id), None)
        if not entry:
            return
        self._edit_dialog(entry)

    def _edit_dialog(self, entry):
        dlg = tk.Toplevel(self)
        dlg.title("Edit Entry")
        dlg.geometry("400x320")
        dlg.resizable(False, False)
        dlg.configure(bg=BG_DARK)
        dlg.grab_set()

        frame = tk.Frame(dlg, bg=BG_DARK, padx=30, pady=24)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(1, weight=1)

        tk.Label(frame, text="Edit Entry", bg=BG_DARK, fg=ACCENT,
                 font=FONT_HEAD).grid(row=0, column=0, columnspan=2, pady=(0, 16))

        fields = [("Website", entry[1]), ("Username", entry[2]), ("Password", entry[3])]
        entries = []
        for i, (label, value) in enumerate(fields):
            tk.Label(frame, text=label, bg=BG_DARK, fg=TEXT_DIM,
                     font=FONT_SMALL).grid(row=1 + i*2, column=0, columnspan=2,
                                           sticky="w", pady=(6, 0))
            show = "•" if label == "Password" else None
            e = styled_entry(frame, show=show)
            e.insert(0, value)
            e.grid(row=2 + i*2, column=0, columnspan=2, sticky="ew", ipady=6)
            entries.append(e)

        def save():
            self.db.update_entry(entry[0], entries[0].get(),
                                 entries[1].get(), entries[2].get())
            dlg.destroy()
            self._refresh_tree()

        styled_button(frame, "Save Changes", save).grid(
            row=8, column=0, columnspan=2, sticky="ew", pady=(20, 0), ipady=2)

    # ── view: add ─────────────────────────────────────────────────────────────
    def _show_add(self):
        self._nav("add")
        self._clear_content()
        self._entry_form(title="Add Password",
                         btn_text="Save to Vault",
                         on_submit=self._do_add)

    def _entry_form(self, title, btn_text, on_submit,
                    web_val="", user_val="", pass_val=""):
        outer = tk.Frame(self.content, bg=BG_MAIN)
        outer.pack(fill="both", expand=True, padx=40, pady=30)
        outer.columnconfigure(0, weight=1)

        tk.Label(outer, text=title, bg=BG_MAIN, fg=TEXT,
                 font=FONT_TITLE).pack(anchor="w", pady=(0, 20))

        def field(lbl, show=None, init=""):
            tk.Label(outer, text=lbl, bg=BG_MAIN, fg=TEXT_DIM,
                     font=FONT_SMALL).pack(anchor="w", pady=(8, 0))
            e = styled_entry(outer, show=show, width=40)
            e.insert(0, init)
            e.pack(fill="x", ipady=8, pady=(2, 0))
            return e

        self._add_web  = field("Website / App name", init=web_val)
        self._add_user = field("Username / Email", init=user_val)
        self._add_pass = field("Password", show="•", init=pass_val)

        # show / hide toggle
        def toggle_vis():
            cur = self._add_pass.cget("show")
            self._add_pass.config(show="" if cur else "•")
            vis_btn.config(text="Hide" if cur else "Show")

        vis_btn = styled_button(outer, "Show", toggle_vis, color=BG_PANEL)
        vis_btn.config(fg=TEXT)
        vis_btn.pack(anchor="w", pady=(6, 0))

        self._form_err = tk.Label(outer, text="", bg=BG_MAIN, fg=DANGER, font=FONT_SMALL)
        self._form_err.pack(anchor="w", pady=(6, 0))

        styled_button(outer, btn_text, on_submit).pack(anchor="w", pady=(16, 0), ipady=4)

    def _do_add(self):
        web  = self._add_web.get().strip()
        user = self._add_user.get().strip()
        pw   = self._add_pass.get()
        if not all([web, user, pw]):
            self._form_err.config(text="Please fill in all fields.")
            return
        self.db.add_entry(self.user_id, web, user, pw)
        messagebox.showinfo("Saved", f"Entry for '{web}' saved.", parent=self)
        self._show_list()

    # ── view: generate ────────────────────────────────────────────────────────
    def _show_generate(self):
        self._nav("generate")
        self._clear_content()

        outer = tk.Frame(self.content, bg=BG_MAIN)
        outer.pack(fill="both", expand=True, padx=40, pady=30)
        outer.columnconfigure(0, weight=1)

        tk.Label(outer, text="Generate Password", bg=BG_MAIN, fg=TEXT,
                 font=FONT_TITLE).pack(anchor="w", pady=(0, 20))

        # length slider
        tk.Label(outer, text="Password length", bg=BG_MAIN, fg=TEXT_DIM,
                 font=FONT_SMALL).pack(anchor="w", pady=(8, 0))
        len_frame = tk.Frame(outer, bg=BG_MAIN)
        len_frame.pack(fill="x", pady=(4, 0))
        self._len_var = tk.IntVar(value=16)
        self._len_lbl = tk.Label(len_frame, textvariable=self._len_var,
                                 bg=BG_MAIN, fg=ACCENT, font=FONT_HEAD, width=4)
        self._len_lbl.pack(side="right")
        tk.Scale(len_frame, from_=8, to=32, orient="horizontal",
                 variable=self._len_var, bg=BG_MAIN, fg=TEXT,
                 troughcolor=ENTRY_BG, highlightthickness=0,
                 showvalue=False, command=lambda _: self._regen()).pack(
            side="left", fill="x", expand=True)

        # generated password display
        tk.Label(outer, text="Generated password", bg=BG_MAIN, fg=TEXT_DIM,
                 font=FONT_SMALL).pack(anchor="w", pady=(20, 0))
        pw_frame = tk.Frame(outer, bg=ENTRY_BG)
        pw_frame.pack(fill="x", pady=(4, 0))
        self._gen_var = tk.StringVar()
        tk.Entry(pw_frame, textvariable=self._gen_var,
                 bg=ENTRY_BG, fg=ACCENT2, insertbackground=ACCENT,
                 font=("Courier New", 12), relief="flat",
                 state="readonly", readonlybackground=ENTRY_BG).pack(
            side="left", fill="x", expand=True, ipady=10, padx=10)

        btn_row = tk.Frame(outer, bg=BG_MAIN)
        btn_row.pack(fill="x", pady=(10, 0))
        styled_button(btn_row, "Regenerate", self._regen).pack(side="left", padx=(0, 8))
        styled_button(btn_row, "Copy", self._copy_gen, color=ACCENT2).pack(side="left")

        # optional: save to vault
        tk.Frame(outer, bg=BORDER, height=1).pack(fill="x", pady=20)
        tk.Label(outer, text="Save to vault (optional)", bg=BG_MAIN, fg=TEXT_DIM,
                 font=FONT_SMALL).pack(anchor="w")

        def lf(lbl):
            tk.Label(outer, text=lbl, bg=BG_MAIN, fg=TEXT_DIM,
                     font=FONT_SMALL).pack(anchor="w", pady=(8, 0))
            e = styled_entry(outer, width=40)
            e.pack(fill="x", ipady=8, pady=(2, 0))
            return e

        self._gen_web  = lf("Website / App name")
        self._gen_user = lf("Username / Email")

        self._gen_err = tk.Label(outer, text="", bg=BG_MAIN, fg=DANGER, font=FONT_SMALL)
        self._gen_err.pack(anchor="w", pady=(6, 0))

        styled_button(outer, "Save to Vault", self._save_gen).pack(
            anchor="w", pady=(12, 0), ipady=4)

        self._regen()

    def _regen(self):
        self._gen_var.set(generate_password(self._len_var.get()))

    def _copy_gen(self):
        self.clipboard_clear()
        self.clipboard_append(self._gen_var.get())

    def _save_gen(self):
        web  = self._gen_web.get().strip()
        user = self._gen_user.get().strip()
        pw   = self._gen_var.get()
        if not all([web, user, pw]):
            self._gen_err.config(text="Please fill in website and username.")
            return
        self.db.add_entry(self.user_id, web, user, pw)
        messagebox.showinfo("Saved", f"Entry for '{web}' saved.", parent=self)
        self._show_list()


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    db = Database()
    AuthWindow(db).mainloop()

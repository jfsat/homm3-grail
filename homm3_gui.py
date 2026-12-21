# homm3_gui.py - Grail: GUI trainer for Heroes of Might and Magic III
import os
import sys
import json
import subprocess
import threading
import webbrowser
import tkinter as tk
from tkinter import ttk, messagebox

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

from homm3_memory import HoMM3Memory, IS_WINDOWS
import game_data
import app_paths
import updater
from version import __version__, APP_NAME, APP_TAGLINE

# Load presets: bundled defaults overlaid with the user's settings (see app_paths.py)
PRESETS = app_paths.load_presets({
        "skills": [
            "Pathfinding", "Archery", "Logistics", "Scouting", "Diplomacy",
            "Navigation", "Leadership", "Wisdom", "Mysticism", "Luck",
            "Ballistics", "Eagle Eye", "Necromancy", "Estates", "Fire Magic",
            "Air Magic", "Water Magic", "Earth Magic", "Scholar", "Tactics",
            "Artillery", "Learning", "Offense", "Armorer", "Intelligence",
            "Sorcery", "Resistance", "First Aid"
        ],
        "favorite_skills": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 14, 15, 16, 17, 18, 20, 21, 22, 23, 24, 25, 26, 27],
        "spells": [],
        "unlearned_favorite_spell_indices": [10, 11, 12, 13, 30, 31, 32, 33, 36, 47, 49, 50, 51, 52, 57, 64],
        "resources": {"Wood": 200, "Mercury": 100, "Ore": 200, "Sulfur": 100, "Crystal": 100, "Gems": 100, "Gold": 100000}
})

ALL_SKILLS = list(game_data.SKILLS_HOTA)  # Superset; SoD mode only shows the first 28
ALL_SPELLS = PRESETS.get("spells", [])

DEFAULT_FAVORITE_SKILLS = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 14, 15, 16, 17, 18, 20, 21, 22, 23, 24, 25, 26, 27]
DEFAULT_UNLEARNED_SPELLS = [10, 11, 12, 13, 30, 31, 32, 33, 36, 47, 49, 50, 51, 52, 57, 64]
DEFAULT_FAVORITE_SPELLS = [i for i in range(len(ALL_SPELLS)) if i not in DEFAULT_UNLEARNED_SPELLS]


class SearchableCombobox(ttk.Combobox):
    """Combobox supporting type-to-filter suggestions (prefix matches first, then substrings)."""

    _IGNORED_KEYS = {
        "Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R",
        "Super_L", "Super_R", "Caps_Lock", "Num_Lock", "Scroll_Lock",
        "Up", "Down", "Left", "Right", "Home", "End", "Prior", "Next",
        "Return", "KP_Enter", "Escape", "Tab", "ISO_Left_Tab",
    }

    def __init__(self, master=None, values=(), theme_getter=None, color_func=None, **kw):
        kw["state"] = "normal"
        kw.setdefault("postcommand", self._on_native_post)
        super().__init__(master, values=values, **kw)
        self._all_values = list(values)
        self._theme_getter = theme_getter
        self._color_func = color_func  # value -> foreground color (or None) for list entries
        self._popup = None
        self._listbox = None
        self._close_after_id = None
        self._filtered_matches = []
        self._last_valid = self.get()
        tvar = kw.get("textvariable")
        if tvar is not None:
            tvar.trace_add("write", lambda *_: self._sync_last_valid_from_var(tvar))

        self.bind("<FocusIn>", self._on_focus_in, add="+")
        self.bind("<Button-1>", self._on_button_click, add="+")
        self.bind("<KeyRelease>", self._on_key_release, add="+")
        self.bind("<Down>", self._on_arrow_down)
        self.bind("<Up>", self._on_arrow_up)
        self.bind("<Return>", self._on_return)
        self.bind("<KP_Enter>", self._on_return)
        self.bind("<Escape>", self._on_escape)
        self.bind("<FocusOut>", self._on_focus_out, add="+")
        self.bind("<<ComboboxSelected>>", self._on_native_selected, add="+")
        self.bind("<Destroy>", lambda e: self._close_popup(), add="+")

    def __setitem__(self, key, value):
        super().__setitem__(key, value)
        if key == "values":
            self._all_values = list(value)

    def set(self, value):
        super().set(value)
        if value in self._all_values:
            self._last_valid = value

    def _sync_last_valid_from_var(self, tvar):
        try:
            val = tvar.get()
            if val in self._all_values:
                self._last_valid = val
        except Exception:
            pass

    def _color_listbox(self, listbox, items):
        """Color entries of a listbox, given as a widget or as a Tk path name."""
        if not callable(self._color_func):
            return
        path = str(listbox)
        for i, item in enumerate(items):
            try:
                color = self._color_func(item)
            except Exception:
                color = None
            if color:
                self.tk.call(path, "itemconfigure", i, "-foreground", color)

    def _on_native_post(self):
        # The arrow-button dropdown is ttk's own popdown; Tk refills its listbox right after
        # postcommand runs, so color the entries once that has happened.
        if callable(self._color_func):
            self.after_idle(self._color_native_popdown)

    def _color_native_popdown(self):
        try:
            popdown = self.tk.call("ttk::combobox::PopdownWindow", self)
            self._color_listbox(f"{popdown}.f.l", list(self["values"]))
        except Exception:
            pass

    def _on_native_selected(self, _event=None):
        val = self.get()
        if val in self._all_values:
            self._last_valid = val
        self._close_popup()

    def _on_focus_in(self, _event=None):
        cur = self.get()
        if cur in self._all_values:
            self._last_valid = cur
        self.after_idle(lambda: self._safe_select_all())

    def _safe_select_all(self):
        try:
            if self.winfo_exists():
                self.select_range(0, tk.END)
                self.icursor(tk.END)
        except Exception:
            pass

    def _on_button_click(self, event):
        elem = ""
        try:
            elem = self.identify(event.x, event.y) or ""
        except Exception:
            pass
        if "downarrow" in elem.lower():
            self._close_popup()
            return
        if self.get() in self._all_values:
            self._last_valid = self.get()
        if self.focus_get() != self:
            self.focus_set()
            self.after_idle(self._safe_select_all)
            return "break"

    def filter_values(self, query):
        q = (query or "").strip().lower()
        if not q:
            return list(self._all_values)
        prefix = [v for v in self._all_values if v.lower().startswith(q)]
        substr = [v for v in self._all_values if q in v.lower() and not v.lower().startswith(q)]
        return prefix + substr

    def _on_key_release(self, event):
        if event.keysym in self._IGNORED_KEYS:
            return
        matches = self.filter_values(self.get())
        self._show_popup(matches)

    def _show_popup(self, matches):
        self._cancel_close_timer()
        self._filtered_matches = list(matches)
        if self._popup is None or not self._popup.winfo_exists():
            self._popup = tk.Toplevel(self)
            self._popup.overrideredirect(True)
            try:
                self._popup.attributes("-topmost", True)
            except Exception:
                pass
            bg, fg, sel_bg, sel_fg, border = self._get_palette()
            container = tk.Frame(self._popup, bg=border, bd=1)
            container.pack(fill="both", expand=True)
            sb = ttk.Scrollbar(container, orient="vertical")
            self._listbox = tk.Listbox(
                container,
                bg=bg, fg=fg,
                selectbackground=sel_bg, selectforeground=sel_fg,
                activestyle="none", borderwidth=0, highlightthickness=0,
                exportselection=False, font=("Segoe UI", 9),
                yscrollcommand=sb.set,
            )
            sb.configure(command=self._listbox.yview)
            sb.pack(side="right", fill="y")
            self._listbox.pack(side="left", fill="both", expand=True)
            self._listbox.bind("<ButtonPress-1>", lambda e: self._cancel_close_timer())
            self._listbox.bind("<ButtonRelease-1>", self._on_listbox_click)
        else:
            bg, fg, sel_bg, sel_fg, border = self._get_palette()
            self._listbox.configure(bg=bg, fg=fg, selectbackground=sel_bg, selectforeground=sel_fg)

        self._listbox.delete(0, tk.END)
        if self._filtered_matches:
            for item in self._filtered_matches:
                self._listbox.insert(tk.END, item)
            self._color_listbox(self._listbox, self._filtered_matches)
            self._listbox.selection_clear(0, tk.END)
            self._listbox.selection_set(0)
            self._listbox.activate(0)
        else:
            self._listbox.insert(tk.END, "(No matches)")

        self.update_idletasks()
        if self._popup is None:  # closed by an event handled during update_idletasks
            return
        x = self.winfo_rootx()
        y_below = self.winfo_rooty() + self.winfo_height()
        w = max(self.winfo_width(), 240)
        vis_rows = min(10, max(1, len(self._filtered_matches)))
        est_h = vis_rows * 20 + 6
        sh = self.winfo_screenheight()
        if y_below + est_h > sh - 30:
            y = max(0, self.winfo_rooty() - est_h)
        else:
            y = y_below
        self._popup.geometry(f"{w}x{est_h}+{x}+{y}")
        self._popup.deiconify()

    def _get_palette(self):
        if callable(self._theme_getter):
            return self._theme_getter()
        return ("#2b2b36", "#f0f0f5", "#3a86ff", "#ffffff", "#4e546d")

    def _on_listbox_click(self, event):
        self._cancel_close_timer()
        if not self._filtered_matches or not self._listbox:
            self._close_popup()
            return
        idx = self._listbox.nearest(event.y)
        if 0 <= idx < len(self._filtered_matches):
            self._commit_value(self._filtered_matches[idx])

    def _on_arrow_down(self, _event=None):
        if self._popup is None or not self._popup.winfo_exists():
            self._show_popup(self.filter_values(self.get()))
            return "break"
        if self._filtered_matches and self._listbox:
            sel = self._listbox.curselection()
            nxt = min(len(self._filtered_matches) - 1, (sel[0] + 1) if sel else 0)
            self._listbox.selection_clear(0, tk.END)
            self._listbox.selection_set(nxt)
            self._listbox.activate(nxt)
            self._listbox.see(nxt)
        return "break"

    def _on_arrow_up(self, _event=None):
        if self._popup is not None and self._popup.winfo_exists() and self._filtered_matches and self._listbox:
            sel = self._listbox.curselection()
            prv = max(0, (sel[0] - 1) if sel else 0)
            self._listbox.selection_clear(0, tk.END)
            self._listbox.selection_set(prv)
            self._listbox.activate(prv)
            self._listbox.see(prv)
            return "break"

    def _on_return(self, _event=None):
        if self._popup is not None and self._popup.winfo_exists():
            if self._filtered_matches and self._listbox:
                sel = self._listbox.curselection()
                idx = sel[0] if sel else 0
                if 0 <= idx < len(self._filtered_matches):
                    self._commit_value(self._filtered_matches[idx])
                    return "break"
            self._restore_last_valid()
            self._close_popup()
            return "break"
        cur = self.get()
        if cur in self._all_values:
            self._last_valid = cur
        else:
            matches = self.filter_values(cur)
            if matches:
                self._commit_value(matches[0])
            else:
                self._restore_last_valid()
        return "break"

    def _on_escape(self, _event=None):
        self._close_popup()
        self._restore_last_valid()
        try:
            self.selection_clear()
        except Exception:
            pass
        return "break"

    def _on_focus_out(self, _event=None):
        self._cancel_close_timer()
        self._close_after_id = self.after(140, self._confirm_focus_out)

    def _cancel_close_timer(self):
        if self._close_after_id is not None:
            try:
                self.after_cancel(self._close_after_id)
            except Exception:
                pass
            self._close_after_id = None

    def _confirm_focus_out(self):
        self._close_after_id = None
        try:
            f = self.focus_get()
            if f is self or (self._popup is not None and self._popup.winfo_exists() and f in (self._popup, self._listbox)):
                return
        except Exception:
            pass
        self._close_popup()
        if self.get() not in self._all_values:
            self._restore_last_valid()

    def _commit_value(self, value):
        self._close_popup()
        self.delete(0, tk.END)
        self.insert(0, value)
        self._last_valid = value
        try:
            self.selection_clear()
            self.icursor(tk.END)
        except Exception:
            pass
        self.event_generate("<<ComboboxSelected>>")

    def _restore_last_valid(self):
        if self._last_valid in self._all_values:
            self.delete(0, tk.END)
            self.insert(0, self._last_valid)
        elif self._all_values:
            self.delete(0, tk.END)
            self.insert(0, self._all_values[0])
            self._last_valid = self._all_values[0]

    def _close_popup(self):
        self._cancel_close_timer()
        if self._popup is not None:
            try:
                if self._popup.winfo_exists():
                    self._popup.destroy()
            except Exception:
                pass
            self._popup = None
            self._listbox = None

class GrailApp:
    def __init__(self, root):
        self.root = root
        self.root.title(f"{APP_NAME} - {APP_TAGLINE}")
        self._set_window_icon()
        self._fit_window_to_screen()

        self.mem = HoMM3Memory()
        self.heroes_list = []
        self.selected_hero = None
        self.inventory_backup = None
        self.profile = game_data.build_profile(False)  # Switched to HotA automatically on connect
        self._active_profile_name = None

        # Favorite skills and spells
        self.favorite_skills = set(PRESETS.get("favorite_skills", DEFAULT_FAVORITE_SKILLS))
        unlearned_spells = set(PRESETS.get("unlearned_favorite_spell_indices", DEFAULT_UNLEARNED_SPELLS))
        if "favorite_spells" in PRESETS:
            self.favorite_spells = set(PRESETS["favorite_spells"])
        else:
            self.favorite_spells = set(i for i in range(len(ALL_SPELLS)) if i not in unlearned_spells)

        self.current_theme = PRESETS.get("theme", "dark")
        self.registered_canvases = []
        self.registered_listboxes = []
        self._searchable_combos = []
        self._setup_styles()
        self._build_ui()
        self._apply_theme()  # second pass styles widgets registered while building (listboxes, canvases)
        self._apply_game_profile()

        # Connect on startup (and keep retrying quietly until the game shows up)
        self._ptrace_prompted = False
        self.try_connect(quiet=True)

        # Periodic background UI update
        self.root.after(1000, self._periodic_poll)

        # Updates: tidy up after a previous update, then check GitHub in the background
        self.update_info = None
        updater.cleanup_previous_update()
        if updater.can_self_update() and PRESETS.get("check_for_updates", True):
            self.root.after(1500, lambda: self.check_for_updates(manual=False))

    # ------------------------------------------------------------ window setup
    def _set_window_icon(self):
        try:
            self._icon_img = tk.PhotoImage(file=app_paths.resource_path("assets", "icon.png"))
            self.root.iconphoto(True, self._icon_img)
        except Exception:
            pass

    def _work_area(self):
        """Usable screen area (excludes the Windows taskbar)."""
        if IS_WINDOWS:
            try:
                import ctypes
                from ctypes import wintypes
                rect = wintypes.RECT()
                if ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0):  # SPI_GETWORKAREA
                    return rect.left, rect.top, rect.right - rect.left, rect.bottom - rect.top
            except Exception:
                pass
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        return 0, 0, sw, sh - 48  # assume a panel / taskbar on Linux

    def _fit_window_to_screen(self):
        # Sized to fit a 1280x720 screen with the taskbar and title bar visible.
        x0, y0, aw, ah = self._work_area()
        chrome_h = 40  # title bar + borders
        w = min(980, aw - 20)
        h = min(740, ah - chrome_h)
        x = x0 + max(0, (aw - w) // 2)
        y = y0 + max(0, (ah - chrome_h - h) // 2)
        self.root.geometry(f"{w}x{h}+{x}+{y}")
        self.root.minsize(min(720, w), min(460, h))

    def _apply_title_bar_theme(self):
        """Dark/light Windows title bar to match the theme (Windows 10 1809+ / 11)."""
        if not IS_WINDOWS:
            return
        try:
            import ctypes
            self.root.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id()) or self.root.winfo_id()
            value = ctypes.c_int(1 if self.current_theme == "dark" else 0)
            for attr in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE (new id, then pre-20H1 id)
                if ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(value), ctypes.sizeof(value)) == 0:
                    break
            # Nudge Windows to repaint the non-client area with the new colour
            self.root.attributes("-alpha", 0.99)
            self.root.after(10, lambda: self.root.attributes("-alpha", 1.0))
        except Exception:
            pass

    def _paint_checkbox_images(self, size=14):
        """(Re)paints the checkbox indicator images for the current theme."""
        first = not hasattr(self, "_cb_off_img")
        if first:
            self._cb_off_img = tk.PhotoImage(width=size, height=size)
            self._cb_on_img = tk.PhotoImage(width=size, height=size)
        off, on = self._cb_off_img, self._cb_on_img
        # Unticked: bordered box
        off.put(self.entry_border, to=(0, 0, size, size))
        off.put(self.entry_bg, to=(1, 1, size - 1, size - 1))
        # Ticked: accent box with a white check mark
        on.put(self.accent, to=(0, 0, size, size))
        tick = [(3, 7), (4, 8), (5, 9), (6, 10), (7, 9), (8, 8), (9, 7), (10, 6), (11, 5), (12, 4)]
        for x, y in tick:
            on.put("#ffffff", to=(x, y - 1, x + 1, y + 1))
        if first:
            self.style.element_create("Tick.indicator", "image", off, ("selected", on),
                                      ("disabled", off), border=0, sticky="w", width=size + 6)
            self.style.layout("TCheckbutton", [
                ("Checkbutton.padding", {"sticky": "nswe", "children": [
                    ("Tick.indicator", {"side": "left", "sticky": ""}),
                    ("Checkbutton.focus", {"side": "left", "sticky": "w", "children": [
                        ("Checkbutton.label", {"sticky": "nswe"})]})]})])
            self.style.configure("TCheckbutton", padding=(0, 1))
        self.style.configure("TCheckbutton", focuscolor=self.card_bg, indicatormargin=(0, 0, 6, 0))

    def _theme_btn_text(self):
        return "☀ Light" if self.current_theme == "dark" else "☾ Dark"

    def _set_status(self, state, text):
        """state: 'ok' | 'warn' | 'error'"""
        self._status_state, self._status_text = state, text
        color = {"ok": self.success_color, "warn": self.warn_color, "error": self.danger_color}[state]
        self.status_dot.configure(fg=color, bg=self.card_bg)
        self.status_lbl.configure(text=text)

    # ----------------------------------------------------------------- updates
    def check_for_updates(self, manual=False):
        if not updater.is_configured():
            if manual:
                messagebox.showinfo("Updates", "This copy was built without an update source.")
            return
        if manual:
            self.set_log("Checking for updates...")

        def worker():
            try:
                info, err = updater.check_for_update(), None
            except updater.UpdateError as e:
                info, err = None, str(e)
            self.root.after(0, lambda: self._on_update_checked(info, err, manual))

        threading.Thread(target=worker, daemon=True).start()

    def _on_update_checked(self, info, err, manual):
        if err:
            if manual:
                self.set_log("Update check failed.")
                messagebox.showwarning("Updates", err)
            return
        if info is None:
            if manual:
                self.set_log(f"You're on the latest version (v{__version__}).")
            return
        self.update_info = info
        self.update_banner_lbl.configure(text=f"⬆  Version {info.version} is available (you have {__version__}).")
        if not updater.can_self_update():
            self.update_banner_btn.configure(text="Open Download Page")
        self.update_banner.pack(fill="x", after=self.header_frame, before=self.selector_card, padx=10, pady=(0, 6))
        self.set_log(f"Update available: v{info.version}")

    def _show_release_notes(self):
        info = self.update_info
        if info:
            notes = info.notes or "No release notes."
            messagebox.showinfo(f"What's new in {info.version}", notes[:2500])

    def action_install_update(self):
        info = self.update_info
        if not info:
            return
        if not updater.can_self_update():
            webbrowser.open(info.page_url)
            return
        if not messagebox.askyesno("Install Update",
                                   f"Download version {info.version} and restart the trainer now?\n\n"
                                   "Your favourites and settings are kept."):
            return
        self.update_banner_btn.state(["disabled"])

        def progress(frac):
            self.root.after(0, lambda: self.set_log(f"Downloading update... {int(frac * 100)}%"))

        def worker():
            try:
                updater.install_update(info, progress)
                self.root.after(0, self._exit_for_update)
            except updater.UpdateError as e:
                msg = str(e)
                self.root.after(0, lambda: self._on_update_failed(msg))

        threading.Thread(target=worker, daemon=True).start()

    def _on_update_failed(self, msg):
        self.update_banner_btn.state(["!disabled"])
        self.set_log("Update failed.")
        if messagebox.askyesno("Update Failed", f"{msg}\n\nOpen the download page instead?"):
            webbrowser.open(self.update_info.page_url if self.update_info else updater.RELEASES_PAGE)

    def _exit_for_update(self):
        try:
            self.mem.disconnect()
        finally:
            self.root.destroy()

    def _setup_styles(self):
        self.style = ttk.Style()
        self.style.theme_use("clam")
        self._apply_theme()

        # Prevent mouse wheel scrolling over closed comboboxes from accidentally altering skill levels or choices
        self.root.unbind_class("TCombobox", "<MouseWheel>")
        self.root.unbind_class("TCombobox", "<Button-4>")
        self.root.unbind_class("TCombobox", "<Button-5>")

        # Enhanced Entry Focus UX:
        # 1. Clicking an unfocused entry auto-selects all text for immediate overwriting
        # 2. Cursor placed at end, user can type right away or click again to position cursor
        def _on_entry_first_click(event):
            w = event.widget
            if w != self.root.focus_get():
                w.focus_set()
                w.after_idle(lambda: (w.select_range(0, tk.END), w.icursor(tk.END)))
                return "break"

        self.root.bind_class("TEntry", "<Button-1>", _on_entry_first_click, add="+")
        self.root.bind_class("TEntry", "<FocusIn>", lambda e: e.widget.after_idle(lambda: (e.widget.select_range(0, tk.END), e.widget.icursor(tk.END))))

    def register_canvas(self, canvas, kind="card"):
        self.registered_canvases.append((canvas, kind))

    def register_listbox(self, lb):
        self.registered_listboxes.append(lb)

    def _get_popup_palette(self):
        return (self.card_bg, self.fg_text, self.select_bg, self.select_fg, self.entry_border)

    # List colors. Each pair is (dark theme, light theme), picked to read on that theme's card color.
    TOWN_COLORS = {
        "Castle":     ("#7fb2ff", "#1d4ed8"),
        "Rampart":    ("#6fd37a", "#15803d"),
        "Tower":      ("#9fe3f5", "#0e7490"),
        "Inferno":    ("#ff7a59", "#c2410c"),
        "Necropolis": ("#c3a6ff", "#6d28d9"),
        "Dungeon":    ("#e879f9", "#a21caf"),
        "Stronghold": ("#f2b35b", "#a16207"),
        "Fortress":   ("#a3c94f", "#4d7c0f"),
        "Conflux":    ("#ffd84d", "#a16207"),
        "Cove":       ("#40d9c4", "#0f766e"),
        "Factory":    ("#e0a080", "#9a3412"),
        "Bulwark":    ("#b8c7d9", "#475569"),
        "Neutral":    ("#9a9aac", "#6b7280"),
    }
    PLAYER_COLOR_HEX = [  # Red, Blue, Tan, Green, Orange, Purple, Teal, Pink
        ("#ff6b6b", "#dc2626"), ("#6ea8ff", "#2563eb"), ("#d9b98a", "#92703f"), ("#5fd068", "#15803d"),
        ("#ffa94d", "#ea580c"), ("#c58cf0", "#7e22ce"), ("#3fd0c9", "#0f766e"), ("#ff8cc6", "#db2777"),
    ]

    def _themed(self, pair):
        return pair[0] if self.current_theme == "dark" else pair[1]

    def _creature_label_color(self, label):
        town = self.creature_label_town.get(label)
        return self._themed(self.TOWN_COLORS[town]) if town else None

    def _hero_label_color(self, label):
        owner = self._hero_label_owner.get(label, -1)
        if 0 <= owner < len(self.PLAYER_COLOR_HEX):
            return self._themed(self.PLAYER_COLOR_HEX[owner])
        return self.fg_muted if hasattr(self, "fg_muted") else None

    def _dismiss_search_popups(self, _event=None):
        for cb in getattr(self, "_searchable_combos", []):
            try:
                cb._close_popup()
            except Exception:
                pass

    def _apply_theme(self):
        style = self.style
        if self.current_theme == "light":
            self.bg_dark = "#f0f2f6"
            self.card_bg = "#ffffff"
            self.accent = "#1d4ed8"
            self.accent_hover = "#1e40af"
            self.fg_text = "#0f172a"
            self.fg_muted = "#64748b"
            self.success_color = "#16a34a"
            self.warn_color = "#d97706"
            self.danger_color = "#dc2626"
            self.entry_bg = "#f8fafc"
            self.entry_fg = "#0f172a"
            self.entry_border = "#cbd5e1"
            self.entry_focus_border = "#2563eb"
            self.entry_focus_bg = "#ffffff"
            self.cursor_color = "#0f172a"
            self.select_bg = "#2563eb"
            self.select_fg = "#ffffff"
            self.btn_bg = "#e2e8f0"
            self.btn_fg = "#0f172a"
            self.btn_active = "#cbd5e1"
            self.tab_unsel_bg = "#e2e8f0"
            self.tab_unsel_fg = "#475569"
        else:  # dark
            self.bg_dark = "#181920"
            self.card_bg = "#232530"
            self.accent = "#3a86ff"
            self.accent_hover = "#256cd8"
            self.fg_text = "#f1f5f9"
            self.fg_muted = "#94a3b8"
            self.success_color = "#38b000"
            self.warn_color = "#ffb703"
            self.danger_color = "#e63946"
            self.entry_bg = "#2c2f3e"
            self.entry_fg = "#ffffff"
            self.entry_border = "#4e546d"
            self.entry_focus_border = "#3a86ff"
            self.entry_focus_bg = "#1b1d27"
            self.cursor_color = "#ffffff"
            self.select_bg = "#3a86ff"
            self.select_fg = "#ffffff"
            self.btn_bg = "#2b2b36"
            self.btn_fg = "#f0f0f5"
            self.btn_active = "#3a86ff"
            self.tab_unsel_bg = "#232530"
            self.tab_unsel_fg = "#94a3b8"

        self.root.configure(bg=self.bg_dark)

        # Combobox popdown listbox styling
        self.root.option_add("*TCombobox*Listbox.background", self.card_bg)
        self.root.option_add("*TCombobox*Listbox.foreground", self.fg_text)
        self.root.option_add("*TCombobox*Listbox.selectBackground", self.select_bg)
        self.root.option_add("*TCombobox*Listbox.selectForeground", self.select_fg)
        self.root.option_add("*TCombobox*Listbox.font", ("Segoe UI", 9))
        self.root.option_add("*insertBackground", self.cursor_color)
        self.root.option_add("*insertWidth", 2)
        self.root.option_add("*selectBackground", self.select_bg)
        self.root.option_add("*selectForeground", self.select_fg)

        # Configure TTK styles
        style.configure(".", background=self.bg_dark, foreground=self.fg_text, font=("Segoe UI", 9),
                        selectbackground=self.select_bg, selectforeground=self.select_fg)
        style.configure("TFrame", background=self.bg_dark)
        style.configure("Card.TFrame", background=self.card_bg, relief="flat")
        style.configure("TLabel", background=self.bg_dark, foreground=self.fg_text)
        style.configure("Card.TLabel", background=self.card_bg, foreground=self.fg_text)
        style.configure("Muted.TLabel", background=self.card_bg, foreground=self.fg_muted, font=("Segoe UI", 8))
        # Section headers always sit on cards, so they take the card colour (not the window colour)
        style.configure("Header.TLabel", background=self.card_bg, font=("Segoe UI", 11, "bold"), foreground=self.accent)
        style.configure("Status.TLabel", font=("Segoe UI", 9, "bold"))
        style.configure("Title.TLabel", background=self.bg_dark, foreground=self.fg_text, font=("Segoe UI", 13, "bold"))
        style.configure("Footer.TLabel", background=self.bg_dark, foreground=self.fg_muted, font=("Segoe UI", 8))
        style.configure("Link.TLabel", background=self.bg_dark, foreground=self.accent, font=("Segoe UI", 8, "underline"))
        style.configure("Pill.TFrame", background=self.card_bg)
        style.configure("Pill.TLabel", background=self.card_bg, foreground=self.fg_text, font=("Segoe UI", 9))
        style.configure("Banner.TFrame", background=self.accent)
        style.configure("Banner.TLabel", background=self.accent, foreground="#ffffff", font=("Segoe UI", 9, "bold"))
        style.configure("Banner.TButton", background="#ffffff", foreground=self.accent, padding=(8, 1),
                        relief="flat", font=("Segoe UI", 8, "bold"), borderwidth=0)
        style.map("Banner.TButton", background=[("active", "#e2e8f0"), ("!disabled", "#ffffff")],
                  foreground=[("!disabled", self.accent)])
        style.configure("SpellSection.TLabel", background=self.card_bg, foreground=self.accent, font=("Segoe UI", 9, "bold"))

        if self.current_theme == "dark":
            school_colors = {"Fire": "#f87171", "Air": "#38bdf8", "Water": "#60a5fa", "Earth": "#4ade80"}
        else:
            school_colors = {"Fire": "#dc2626", "Air": "#0284c7", "Water": "#2563eb", "Earth": "#15803d"}
        for sch, col_hex in school_colors.items():
            style.configure(f"{sch}.TLabel", background=self.card_bg, foreground=col_hex, font=("Segoe UI", 9, "bold"))

        style.configure("TButton", padding=5, relief="flat", font=("Segoe UI", 9, "bold"), background=self.btn_bg, foreground=self.btn_fg)
        style.map("TButton",
                  background=[("active", self.btn_active), ("!disabled", self.btn_bg)],
                  foreground=[("active", "#ffffff" if self.current_theme == "dark" else self.btn_fg), ("!disabled", self.btn_fg)])

        style.configure("Accent.TButton", background=self.accent, foreground="#ffffff", padding=5)
        style.map("Accent.TButton", background=[("active", self.accent_hover), ("!disabled", self.accent)], foreground=[("!disabled", "#ffffff")])

        style.configure("Compact.TButton", padding=(5, 2), relief="flat", font=("Segoe UI", 8, "bold"), background=self.btn_bg, foreground=self.btn_fg)
        style.map("Compact.TButton",
                  background=[("active", self.btn_active), ("!disabled", self.btn_bg)],
                  foreground=[("active", "#ffffff" if self.current_theme == "dark" else self.btn_fg), ("!disabled", self.btn_fg)])

        style.configure("CompactAccent.TButton", background=self.accent, foreground="#ffffff", padding=(5, 2), relief="flat", font=("Segoe UI", 8, "bold"))
        style.map("CompactAccent.TButton", background=[("active", self.accent_hover), ("!disabled", self.accent)], foreground=[("!disabled", "#ffffff")])

        style.configure("Green.TButton", background=self.success_color, foreground="#ffffff", padding=5)
        style.map("Green.TButton", background=[("active", "#258000" if self.current_theme == "dark" else "#15803d"), ("!disabled", self.success_color)], foreground=[("!disabled", "#ffffff")])

        style.configure("TCheckbutton", background=self.card_bg, foreground=self.fg_text, font=("Segoe UI", 9))
        style.map("TCheckbutton", background=[("active", self.card_bg)], foreground=[("active", self.fg_text)])

        style.configure("TCombobox", fieldbackground=self.entry_bg, background=self.card_bg, foreground=self.entry_fg,
                        bordercolor=self.entry_border, lightcolor=self.entry_border,
                        insertcolor=self.cursor_color, insertwidth=2,
                        selectbackground=self.select_bg, selectforeground=self.select_fg)
        style.map("TCombobox",
                  fieldbackground=[("readonly", self.entry_bg), ("focus", self.entry_focus_bg)],
                  foreground=[("readonly", self.entry_fg)],
                  bordercolor=[("focus", self.entry_focus_border)],
                  lightcolor=[("focus", self.entry_focus_border)])

        style.configure("TEntry", fieldbackground=self.entry_bg, foreground=self.entry_fg,
                        insertcolor=self.cursor_color, insertwidth=2,
                        bordercolor=self.entry_border, lightcolor=self.entry_border,
                        selectbackground=self.select_bg, selectforeground=self.select_fg,
                        padding=[4, 3])
        style.map("TEntry",
                  bordercolor=[("focus", self.entry_focus_border)],
                  lightcolor=[("focus", self.entry_focus_border)],
                  fieldbackground=[("focus", self.entry_focus_bg)])

        # Notebook: no light 3D bevels around the page or the tabs
        style.configure("TNotebook", background=self.bg_dark, borderwidth=0, tabmargins=(0, 0, 0, 0),
                        bordercolor=self.bg_dark, lightcolor=self.bg_dark, darkcolor=self.bg_dark)
        style.configure("TNotebook.Tab", padding=[12, 5], font=("Segoe UI", 9, "bold"), borderwidth=0,
                        bordercolor=self.bg_dark, lightcolor=self.tab_unsel_bg, darkcolor=self.tab_unsel_bg)
        style.map("TNotebook.Tab",
                  background=[("selected", self.accent), ("active", self.btn_bg), ("!selected", self.tab_unsel_bg)],
                  foreground=[("selected", "#ffffff"), ("!selected", self.tab_unsel_fg)],
                  lightcolor=[("selected", self.accent)], darkcolor=[("selected", self.accent)],
                  expand=[("selected", (0, 0, 0, 0))])

        # Scrollbars: slim, flat, theme-coloured
        for orient in ("Vertical", "Horizontal"):
            style.configure(f"{orient}.TScrollbar", background=self.btn_bg, troughcolor=self.bg_dark,
                            bordercolor=self.bg_dark, lightcolor=self.btn_bg, darkcolor=self.btn_bg,
                            arrowcolor=self.fg_muted, gripcount=0, arrowsize=12, relief="flat")
            style.map(f"{orient}.TScrollbar",
                      background=[("active", self.entry_border), ("!disabled", self.btn_bg)],
                      lightcolor=[("active", self.entry_border)], darkcolor=[("active", self.entry_border)])

        # Checkboxes: drawn tick boxes (clam's built-in indicator draws an "X")
        self._paint_checkbox_images()

        style.configure("TCombobox", arrowcolor=self.fg_text, darkcolor=self.entry_border)
        style.map("TCombobox", background=[("active", self.entry_border), ("!disabled", self.btn_bg)])
        style.configure("TEntry", darkcolor=self.entry_border)
        style.configure("TSeparator", background=self.entry_border)
        for btn_style in ("TButton", "Accent.TButton", "Compact.TButton", "CompactAccent.TButton", "Green.TButton"):
            style.configure(btn_style, borderwidth=0, focuscolor="", bordercolor=self.card_bg,
                            lightcolor=style.lookup(btn_style, "background"), darkcolor=style.lookup(btn_style, "background"))

        self._apply_title_bar_theme()

        # Update all registered canvases
        if hasattr(self, "registered_canvases"):
            valid = []
            for cv, kind in self.registered_canvases:
                try:
                    if cv.winfo_exists():
                        cv.configure(bg=self.card_bg if kind == "card" else self.bg_dark)
                        valid.append((cv, kind))
                except Exception:
                    pass
            self.registered_canvases = valid

        # Update all registered listboxes
        if hasattr(self, "registered_listboxes"):
            valid_lbs = []
            for lb in self.registered_listboxes:
                try:
                    if lb.winfo_exists():
                        lb.configure(
                            bg=self.entry_bg, fg=self.fg_text,
                            selectbackground=self.select_bg, selectforeground=self.select_fg,
                            highlightbackground=self.entry_border, highlightcolor=self.entry_focus_border
                        )
                        valid_lbs.append(lb)
                except Exception:
                    pass
            self.registered_listboxes = valid_lbs

        # Update header widgets if created
        if hasattr(self, "theme_btn"):
            self.theme_btn.configure(text=self._theme_btn_text())
        if hasattr(self, "status_dot"):
            self._set_status(self._status_state, self._status_text)

    def toggle_theme(self):
        self.current_theme = "light" if self.current_theme == "dark" else "dark"
        self._apply_theme()
        self._save_presets(silent=True)
        self.set_log(f"Switched theme to {self.current_theme.capitalize()} Mode.")

    def _build_ui(self):
        # Header: title on the left; connection status pill, theme toggle, reconnect on the right
        header = ttk.Frame(self.root, padding=(10, 6, 10, 4))
        header.pack(fill="x")
        self.header_frame = header

        ttk.Label(header, text=APP_NAME, style="Title.TLabel").pack(side="left")
        ttk.Label(header, text=APP_TAGLINE, style="Footer.TLabel").pack(side="left", padx=(8, 0), pady=(4, 0))

        self.conn_btn = ttk.Button(header, text="Reconnect", style="Compact.TButton", command=self.try_connect)
        self.conn_btn.pack(side="right", padx=(4, 0))

        self.theme_btn = ttk.Button(header, text=self._theme_btn_text(), style="Compact.TButton", command=self.toggle_theme)
        self.theme_btn.pack(side="right", padx=4)

        pill = ttk.Frame(header, style="Pill.TFrame", padding=(8, 2))
        pill.pack(side="right", padx=8)
        self.status_dot = tk.Label(pill, text="●", font=("Segoe UI", 10), bd=0)
        self.status_dot.pack(side="left")
        self.status_lbl = ttk.Label(pill, text="", style="Pill.TLabel")
        self.status_lbl.pack(side="left", padx=(4, 0))
        self._status_state, self._status_text = "warn", "Looking for the game..."
        self._set_status(self._status_state, self._status_text)

        # Update banner (shown only when a newer release is available)
        self.update_banner = ttk.Frame(self.root, style="Banner.TFrame", padding=(10, 4))
        self.update_banner_lbl = ttk.Label(self.update_banner, text="", style="Banner.TLabel")
        self.update_banner_lbl.pack(side="left")
        ttk.Button(self.update_banner, text="Later", style="Banner.TButton",
                   command=lambda: self.update_banner.pack_forget()).pack(side="right", padx=(4, 0))
        self.update_banner_btn = ttk.Button(self.update_banner, text="Install & Restart", style="Banner.TButton",
                                            command=self.action_install_update)
        self.update_banner_btn.pack(side="right", padx=4)
        ttk.Button(self.update_banner, text="What's new", style="Banner.TButton",
                   command=self._show_release_notes).pack(side="right", padx=4)

        # Hero selector card: one row of controls + one line of live stats
        selector_card = ttk.Frame(self.root, style="Card.TFrame", padding=(10, 6))
        selector_card.pack(fill="x", padx=10, pady=(0, 6))
        self.selector_card = selector_card

        sel_top = ttk.Frame(selector_card, style="Card.TFrame")
        sel_top.pack(fill="x")

        ttk.Label(sel_top, text="Hero", style="Header.TLabel").pack(side="left", padx=(0, 8))

        self.hero_combobox_var = tk.StringVar()
        self.hero_combobox = SearchableCombobox(sel_top, textvariable=self.hero_combobox_var, values=[],
                                                theme_getter=self._get_popup_palette,
                                                color_func=self._hero_label_color, width=38)
        self.hero_combobox.pack(side="left")
        self.hero_combobox.bind("<<ComboboxSelected>>", self._on_hero_selected, add="+")
        self._searchable_combos.append(self.hero_combobox)
        self._hero_label_owner = {}  # dropdown label -> owner color index (-1 = none)

        self.show_all_heroes_var = tk.BooleanVar(value=False)
        self.show_all_cb = ttk.Checkbutton(sel_top, text="Show All Heroes", variable=self.show_all_heroes_var, command=self._populate_heroes_dropdown)
        self.show_all_cb.pack(side="left", padx=12)

        refresh_heroes_btn = ttk.Button(sel_top, text="⟳ Refresh", style="Compact.TButton", command=self._populate_heroes_dropdown)
        refresh_heroes_btn.pack(side="right")

        self.hero_info_lbl = ttk.Label(selector_card, text="No hero selected.", style="Muted.TLabel", font=("Consolas", 9))
        self.hero_info_lbl.pack(fill="x", pady=(5, 0))

        # Footer Status Bar (packed before Notebook so shrinking height never hides it)
        footer = ttk.Frame(self.root, padding=(10, 2, 10, 4))
        footer.pack(fill="x", side="bottom")

        self.log_lbl = ttk.Label(footer, text="Ready.", style="Footer.TLabel")
        self.log_lbl.pack(side="left")

        self.update_link = ttk.Label(footer, text="Check for updates", style="Link.TLabel", cursor="hand2")
        self.update_link.pack(side="right")
        self.update_link.bind("<Button-1>", lambda e: self.check_for_updates(manual=True))
        ttk.Label(footer, text=f"v{__version__}  ·", style="Footer.TLabel").pack(side="right", padx=(0, 4))

        # Main Notebook
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=(0, 2))

        self._build_stats_tab()
        self._build_secondary_skills_tab()
        self._build_troops_tab()
        self._build_spells_tab()
        self._build_inventory_tab()
        self._build_forge_tab()
        self._build_resources_tab()

        self.root.bind("<Configure>", self._dismiss_search_popups, add="+")
        self.root.bind("<Unmap>", self._dismiss_search_popups, add="+")
        self.notebook.bind("<<NotebookTabChanged>>", self._dismiss_search_popups, add="+")

    def _bind_mousewheel_scroll(self, canvas):
        def _on_mousewheel(event):
            try:
                if event.widget is not None and isinstance(event.widget, tk.Listbox):
                    return
                if not canvas.winfo_exists() or not canvas.winfo_ismapped():
                    return
                first, last = canvas.yview()
                if first <= 0.0 and last >= 1.0:
                    return
                x, y = event.x_root, event.y_root
                cx, cy = canvas.winfo_rootx(), canvas.winfo_rooty()
                cw, ch = canvas.winfo_width(), canvas.winfo_height()
                if cx <= x <= cx + cw and cy <= y <= cy + ch:
                    if event.num == 4:
                        canvas.yview_scroll(-3, "units")
                    elif event.num == 5:
                        canvas.yview_scroll(3, "units")
                    elif event.delta:
                        canvas.yview_scroll(int(-1 * (event.delta / 40)), "units")
            except Exception:
                pass

        self.root.bind_all("<MouseWheel>", _on_mousewheel, add="+")
        self.root.bind_all("<Button-4>", _on_mousewheel, add="+")
        self.root.bind_all("<Button-5>", _on_mousewheel, add="+")

    def _make_scrollable_tab(self, parent_tab, bg_kind="dark"):
        """Wraps a tab in a scrollable Canvas with vertical and auto-hiding horizontal scrollbars."""
        parent_tab.rowconfigure(0, weight=1)
        parent_tab.columnconfigure(0, weight=1)

        canvas_bg = self.card_bg if bg_kind == "card" else self.bg_dark
        canvas = tk.Canvas(parent_tab, bg=canvas_bg, highlightthickness=0, height=180)
        self.register_canvas(canvas, bg_kind)

        vscroll = ttk.Scrollbar(parent_tab, orient="vertical", command=canvas.yview)
        hscroll = ttk.Scrollbar(parent_tab, orient="horizontal", command=canvas.xview)
        canvas.configure(yscrollcommand=vscroll.set, xscrollcommand=hscroll.set)

        canvas.grid(row=0, column=0, sticky="nsew")
        vscroll.grid(row=0, column=1, sticky="ns")

        frame_style = "Card.TFrame" if bg_kind == "card" else "TFrame"
        scrollable_frame = ttk.Frame(canvas, style=frame_style)
        canvas_window = canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")

        def _sync_scroll(e=None):
            canvas.configure(scrollregion=canvas.bbox("all"))
            cw = canvas.winfo_width()
            req_w = scrollable_frame.winfo_reqwidth()
            if cw > 1:
                canvas.itemconfig(canvas_window, width=max(cw, req_w))
                if req_w > cw:
                    hscroll.grid(row=1, column=0, sticky="ew")
                else:
                    hscroll.grid_remove()

        scrollable_frame.bind("<Configure>", _sync_scroll)
        canvas.bind("<Configure>", _sync_scroll)
        self._bind_mousewheel_scroll(canvas)
        return scrollable_frame

    def _populate_organized_spells_grid(self, parent, spell_vars_by_id, show_fav_star=False):
        """Populates a 4-column (Fire, Air, Water, Earth) grid organized by Combat Level 1-5 then Adventure Map."""
        schools = list(game_data.SPELL_SCHOOLS)  # ("Fire", "Air", "Water", "Earth")
        for col_idx in range(4):
            parent.columnconfigure(col_idx, weight=1, uniform="spell_school")

        # Top school column header row
        for col_idx, sch in enumerate(schools):
            ttk.Label(parent, text=sch, style=f"{sch}.TLabel").grid(
                row=0, column=col_idx, padx=6, pady=(2, 4), sticky="w"
            )

        def _display_name(spell_id, fallback_name):
            return ALL_SPELLS[spell_id] if 0 <= spell_id < len(ALL_SPELLS) else fallback_name

        # Build lookup of spells grouped into Combat Levels 1..5 and Adventure Map
        grid_row = 1
        spell_cbs = []

        sections = [
            (f"Combat Spells — Level {lvl}",
             [meta for meta in game_data.SPELL_METADATA if not meta[4] and meta[2] == lvl],
             lambda m: _display_name(m[0], m[1]))
            for lvl in range(1, 6)
        ]
        sections.append((
            "Adventure Map Spells",
            [meta for meta in game_data.SPELL_METADATA if meta[4]],
            lambda m: (m[2], _display_name(m[0], m[1]))
        ))

        for sec_idx, (sec_title, sec_spells, sort_key) in enumerate(sections):
            if sec_idx > 0:
                ttk.Separator(parent, orient="horizontal").grid(
                    row=grid_row, column=0, columnspan=4, sticky="ew", padx=4, pady=(6, 4)
                )
                grid_row += 1

            ttk.Label(parent, text=sec_title, style="SpellSection.TLabel").grid(
                row=grid_row, column=0, columnspan=4, padx=6, pady=(2, 3), sticky="w"
            )
            grid_row += 1

            by_school = {sch: [] for sch in schools}
            all_school_spells = []
            for meta in sec_spells:
                sid, _name, _lvl, sch, _is_adv = meta
                if sid not in spell_vars_by_id:
                    continue
                if sch in by_school:
                    by_school[sch].append(meta)
                else:
                    all_school_spells.append(meta)

            for sch in schools:
                by_school[sch].sort(key=sort_key)
            all_school_spells.sort(key=sort_key)

            max_rows = max((len(by_school[sch]) for sch in schools), default=0)
            if max_rows == 0 and not all_school_spells:
                continue
            max_rows = max(max_rows, 1)

            # Empty placeholder for Fire column in Adventure Map Spells (or any empty column in a section)
            for col_idx, sch in enumerate(schools):
                col_items = by_school[sch]
                if not col_items:
                    ttk.Label(parent, text="—", style="Muted.TLabel").grid(
                        row=grid_row, column=col_idx, padx=6, pady=1, sticky="w"
                    )
                    continue
                for r_off, meta in enumerate(col_items):
                    sid, fallback_name = meta[0], meta[1]
                    sp_name = _display_name(sid, fallback_name)
                    if show_fav_star:
                        prefix = "★ " if sid in self.favorite_spells else "  "
                    else:
                        prefix = ""
                    cb = ttk.Checkbutton(
                        parent,
                        text=f"{prefix}{sp_name}",
                        variable=spell_vars_by_id[sid]
                    )
                    cb.grid(row=grid_row + r_off, column=col_idx, padx=4, pady=1, sticky="w")
                    spell_cbs.append((cb, sp_name, sid))

            grid_row += max_rows

            if all_school_spells:
                all_row = ttk.Frame(parent, style="Card.TFrame")
                all_row.grid(row=grid_row, column=0, columnspan=4, padx=6, pady=(2, 1), sticky="w")
                ttk.Label(all_row, text="All Schools:", style="Muted.TLabel").pack(side="left", padx=(0, 6))
                for meta in all_school_spells:
                    sid, fallback_name = meta[0], meta[1]
                    sp_name = _display_name(sid, fallback_name)
                    prefix = ("★ " if sid in self.favorite_spells else "  ") if show_fav_star else ""
                    cb = ttk.Checkbutton(
                        all_row,
                        text=f"{prefix}{sp_name}",
                        variable=spell_vars_by_id[sid]
                    )
                    cb.pack(side="left", padx=(0, 12))
                    spell_cbs.append((cb, sp_name, sid))
                grid_row += 1

        spell_cbs.sort(key=lambda item: item[2])
        return spell_cbs

    def _build_stats_tab(self):
        tab = ttk.Frame(self.notebook, padding=5)
        self.notebook.add(tab, text="Hero Stats")
        content = self._make_scrollable_tab(tab, bg_kind="dark")

        mv_card = ttk.Frame(content, style="Card.TFrame", padding=10)
        mv_card.pack(fill="x", padx=5, pady=5)

        ttk.Label(mv_card, text="Movement & Mana Controls", style="Header.TLabel").pack(anchor="w", pady=(0, 8))

        row1 = ttk.Frame(mv_card, style="Card.TFrame")
        row1.pack(fill="x", pady=2)

        ttk.Button(row1, text="⚡ Refill Movement", style="Accent.TButton", command=self.action_refill_movement).pack(side="left", padx=5)

        self.freeze_mv_var = tk.BooleanVar(value=False)
        self.freeze_mv_cb = ttk.Checkbutton(row1, text="Lock / Infinite Movement", variable=self.freeze_mv_var, command=self._toggle_freeze_mv)
        self.freeze_mv_cb.pack(side="left", padx=15)

        ttk.Button(row1, text="🔓 Unlock All Heroes", command=self.action_unlock_all_heroes).pack(side="right", padx=5)

        row2 = ttk.Frame(mv_card, style="Card.TFrame")
        row2.pack(fill="x", pady=6)

        ttk.Button(row2, text="✨ Refill Mana (999)", style="Accent.TButton", command=self.action_refill_mana).pack(side="left", padx=5)

        self.freeze_mana_var = tk.BooleanVar(value=False)
        self.freeze_mana_cb = ttk.Checkbutton(row2, text="Lock / Infinite Mana", variable=self.freeze_mana_var, command=self._toggle_freeze_mana)
        self.freeze_mana_cb.pack(side="left", padx=15)

        ps_card = ttk.Frame(content, style="Card.TFrame", padding=10)
        ps_card.pack(fill="x", padx=5, pady=5)

        ttk.Label(ps_card, text="Primary Skills (Attack / Defense / Spell Power / Knowledge)", style="Header.TLabel").pack(anchor="w", pady=(0, 8))

        ps_grid = ttk.Frame(ps_card, style="Card.TFrame")
        ps_grid.pack(fill="x", pady=2)

        self.atk_var = tk.StringVar(value="0")
        self.dfn_var = tk.StringVar(value="0")
        self.pwr_var = tk.StringVar(value="0")
        self.knw_var = tk.StringVar(value="0")

        ttk.Label(ps_grid, text="Attack:", style="Card.TLabel").grid(row=0, column=0, padx=5, pady=2, sticky="e")
        ttk.Entry(ps_grid, textvariable=self.atk_var, width=6).grid(row=0, column=1, padx=5, pady=2)

        ttk.Label(ps_grid, text="Defense:", style="Card.TLabel").grid(row=0, column=2, padx=5, pady=2, sticky="e")
        ttk.Entry(ps_grid, textvariable=self.dfn_var, width=6).grid(row=0, column=3, padx=5, pady=2)

        ttk.Label(ps_grid, text="Power:", style="Card.TLabel").grid(row=0, column=4, padx=5, pady=2, sticky="e")
        ttk.Entry(ps_grid, textvariable=self.pwr_var, width=6).grid(row=0, column=5, padx=5, pady=2)

        ttk.Label(ps_grid, text="Knowledge:", style="Card.TLabel").grid(row=0, column=6, padx=5, pady=2, sticky="e")
        ttk.Entry(ps_grid, textvariable=self.knw_var, width=6).grid(row=0, column=7, padx=5, pady=2)

        ps_btn_row = ttk.Frame(ps_card, style="Card.TFrame")
        ps_btn_row.pack(fill="x", pady=(8, 2))

        ttk.Button(ps_btn_row, text="Set Primary Skills", style="Accent.TButton", command=self.action_set_primary_skills).pack(side="left", padx=5)
        ttk.Button(ps_btn_row, text="+10 to All", command=self.action_add_10_primary).pack(side="left", padx=5)
        ttk.Button(ps_btn_row, text="+50 to All", command=self.action_add_50_primary).pack(side="left", padx=5)

    def _build_secondary_skills_tab(self):
        tab = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(tab, text="Skills")

        top_bar = ttk.Frame(tab, style="Card.TFrame", padding=10)
        top_bar.pack(fill="x", pady=5)

        ttk.Label(top_bar, text="Secondary Skills Controls", style="Header.TLabel").pack(anchor="w", pady=(0, 3))
        self.skills_desc_lbl = ttk.Label(top_bar, text="Writes exactly 28 bytes to memory. Never spills or touches inventory.", style="Muted.TLabel")
        self.skills_desc_lbl.pack(anchor="w", pady=(0, 8))

        # Row 1: Quick Actions & Presets
        btn_row1 = ttk.Frame(top_bar, style="Card.TFrame")
        btn_row1.pack(fill="x", pady=2)

        self.teach_fav_skills_btn = ttk.Button(
            btn_row1,
            text=f"⭐ Teach Favorite Skills ({len(self.favorite_skills)} Skills)",
            style="Green.TButton",
            command=self.action_teach_favorite_skills
        )
        self.teach_fav_skills_btn.pack(side="left", padx=(0, 5))
        self.teach_all_skills_btn = ttk.Button(btn_row1, text="🔥 Teach ALL 28 Skills (Expert)", style="Accent.TButton", command=self.action_teach_all_skills)
        self.teach_all_skills_btn.pack(side="left", padx=5)
        ttk.Button(btn_row1, text="Clear Skills", command=self.action_clear_skills).pack(side="left", padx=5)
        ttk.Button(btn_row1, text="⚙️ Configure Favorites...", command=self.open_configure_favorite_skills_dialog).pack(side="left", padx=5)

        # Row 2: Per-Hero Lock & Freeze Controls (hidden in HotA mode)
        btn_row2 = ttk.Frame(top_bar, style="Card.TFrame")
        btn_row2.pack(fill="x", pady=(5, 0))
        self.skills_lock_row = btn_row2

        self.freeze_skills_var = tk.BooleanVar(value=False)
        self.freeze_skills_cb = ttk.Checkbutton(btn_row2, text="Lock / Freeze Skills", variable=self.freeze_skills_var, command=self._toggle_freeze_skills)
        self.freeze_skills_cb.pack(side="left", padx=(0, 15))
        ttk.Button(btn_row2, text="🔓 Unlock All Heroes", command=self.action_unlock_all_heroes).pack(side="left", padx=5)

        grid_card = ttk.Frame(tab, style="Card.TFrame", padding=10)
        grid_card.pack(fill="both", expand=True, pady=5)

        self.skills_count_lbl = ttk.Label(grid_card, text="Individual Skill Levels (0 / 8 Standard Slots)", style="Header.TLabel")
        self.skills_count_lbl.pack(anchor="w", pady=(0, 5))

        # Bottom Button Bar packed with side="bottom" BEFORE scroll_frame so shrinking height never clips it
        grid_btn_row = ttk.Frame(grid_card, style="Card.TFrame")
        grid_btn_row.pack(side="bottom", fill="x", pady=(6, 2))

        ttk.Button(grid_btn_row, text="⚡ Apply Skill Levels to Hero", style="Accent.TButton", command=self.action_apply_skill_checklist).pack(side="left", padx=(0, 10))
        ttk.Button(grid_btn_row, text="⭐ Save Active Skills (>0) as Favorites", command=self.action_save_current_skills_as_favorites).pack(side="left", padx=5)

        # Scroll Frame container isolates canvas and scrollbar from other widgets
        scroll_frame = ttk.Frame(grid_card, style="Card.TFrame")
        scroll_frame.pack(fill="both", expand=True, pady=(2, 6))

        canvas = tk.Canvas(scroll_frame, bg=self.card_bg, highlightthickness=0, height=80)
        self.register_canvas(canvas, "card")
        scrollbar = ttk.Scrollbar(scroll_frame, orient="vertical", command=canvas.yview)
        self.skills_scroll_frame = ttk.Frame(canvas, style="Card.TFrame")

        self.skills_scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.skills_scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        self._bind_mousewheel_scroll(canvas)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.skill_combos = []
        self.skill_labels = []
        self.skill_rows = []
        rows_per_col = (len(ALL_SKILLS) + 2) // 3  # 3 columns keeps the grid short enough for 720p screens
        for i, sk_name in enumerate(ALL_SKILLS):
            col = i // rows_per_col
            row = i % rows_per_col

            sub = ttk.Frame(self.skills_scroll_frame, style="Card.TFrame")
            sub.grid(row=row, column=col, padx=10, pady=2, sticky="w")
            self.skill_rows.append(sub)

            fav_marker = "★ " if i in self.favorite_skills else "  "
            lbl = ttk.Label(sub, text=f"{fav_marker}{sk_name}:", width=18, style="Card.TLabel")
            lbl.pack(side="left")
            self.skill_labels.append((lbl, sk_name, i))

            cvar = tk.StringVar(value="None (0)")
            cb = ttk.Combobox(sub, textvariable=cvar, values=["None (0)", "Basic (1)", "Advanced (2)", "Expert (3)"], state="readonly", width=13)
            cb.pack(side="left")
            self.skill_combos.append(cvar)

    def _build_troops_tab(self):
        tab = ttk.Frame(self.notebook, padding=5)
        self.notebook.add(tab, text="Army")
        content = self._make_scrollable_tab(tab, bg_kind="dark")

        card = ttk.Frame(content, style="Card.TFrame", padding=10)
        card.pack(fill="both", expand=True, padx=5, pady=5)

        ttk.Label(card, text="Hero Army Management (7 Slots)", style="Header.TLabel").pack(anchor="w", pady=(0, 5))
        ttk.Label(card, text="Select any creature in the game and specify the stack quantity.", style="Muted.TLabel").pack(anchor="w", pady=(0, 10))

        # Creature options list (rebuilt by _apply_game_profile when HotA is detected)
        self.creature_names = []
        self.creature_id_map = {}
        self._rebuild_creature_lists()

        self.troop_type_vars = []
        self.troop_count_vars = []
        self.troop_combos = []

        grid_frame = ttk.Frame(card, style="Card.TFrame")
        grid_frame.pack(fill="x", pady=5)

        for i in range(7):
            row_frame = ttk.Frame(grid_frame, style="Card.TFrame")
            row_frame.pack(fill="x", pady=3)

            ttk.Label(row_frame, text=f"Slot {i+1}:", width=8, style="Card.TLabel", font=("Segoe UI", 9, "bold")).pack(side="left", padx=5)

            tvar = tk.StringVar(value="[Empty]")
            cb = SearchableCombobox(row_frame, textvariable=tvar, values=self.creature_names,
                                    theme_getter=self._get_popup_palette,
                                    color_func=self._creature_label_color, width=32)
            cb.pack(side="left", padx=5)
            self._searchable_combos.append(cb)
            self.troop_type_vars.append(tvar)
            self.troop_combos.append(cb)

            ttk.Label(row_frame, text="Count:", style="Card.TLabel").pack(side="left", padx=(10, 2))
            cvar = tk.StringVar(value="0")
            e = ttk.Entry(row_frame, textvariable=cvar, width=10)
            e.pack(side="left", padx=5)
            self.troop_count_vars.append(cvar)

            # Quick helper buttons per slot
            ttk.Button(row_frame, text="9999", width=6, command=lambda idx=i: self._set_single_troop_count(idx, 9999)).pack(side="left", padx=2)
            ttk.Button(row_frame, text="Clear", width=6, command=lambda idx=i: self._clear_single_troop(idx)).pack(side="left", padx=2)

        btn_row = ttk.Frame(card, style="Card.TFrame")
        btn_row.pack(fill="x", pady=(15, 5))

        ttk.Button(btn_row, text="⚔️ Apply Troops to Hero", style="Accent.TButton", command=self.action_apply_troops).pack(side="left", padx=5)
        ttk.Button(btn_row, text="⚡ Set All Existing to 9,999", style="Green.TButton", command=self.action_boost_existing_troops).pack(side="left", padx=5)
        ttk.Button(btn_row, text="👑 Load Legendary Power Army", command=self.action_load_power_army).pack(side="left", padx=5)
        ttk.Button(btn_row, text="Clear All Troops", command=self.action_clear_all_troops).pack(side="left", padx=5)

    def _build_spells_tab(self):
        tab = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(tab, text="Spellbook")

        top_bar = ttk.Frame(tab, style="Card.TFrame", padding=10)
        top_bar.pack(fill="x", pady=5)

        ttk.Label(top_bar, text="Spellbook Learning Controls", style="Header.TLabel").pack(anchor="w", pady=(0, 5))
        self.spells_count_lbl = ttk.Label(top_bar, text="Learned Spells: 0 / 70", style="Card.TLabel")
        self.spells_count_lbl.pack(anchor="w", pady=(0, 5))

        btn_row = ttk.Frame(top_bar, style="Card.TFrame")
        btn_row.pack(fill="x", pady=2)

        self.teach_fav_spells_btn = ttk.Button(
            btn_row,
            text=f"⭐ Teach Favorite Spells ({len(self.favorite_spells)} Spells)",
            style="Green.TButton",
            command=self.action_teach_favorite_spells
        )
        self.teach_fav_spells_btn.pack(side="left", padx=(0, 5))
        ttk.Button(btn_row, text="🔥 Teach ALL 70 Spells", style="Accent.TButton", command=self.action_teach_all_spells).pack(side="left", padx=5)
        ttk.Button(btn_row, text="Clear Spellbook", command=self.action_clear_spells).pack(side="left", padx=5)
        ttk.Button(btn_row, text="⚙️ Configure Favorites...", command=self.open_configure_favorite_spells_dialog).pack(side="left", padx=5)

        grid_card = ttk.Frame(tab, style="Card.TFrame", padding=10)
        grid_card.pack(fill="both", expand=True, pady=5)

        ttk.Label(grid_card, text="Spell Checklist (Uncheck to omit, Check to learn):", style="Header.TLabel").pack(anchor="w", pady=(0, 5))

        # Bottom Button Bar packed with side="bottom" BEFORE scroll_frame so shrinking height never clips it
        sp_btn_row = ttk.Frame(grid_card, style="Card.TFrame")
        sp_btn_row.pack(side="bottom", fill="x", pady=(6, 2))

        ttk.Button(sp_btn_row, text="⚡ Apply Checked Spells to Hero", style="Accent.TButton", command=self.action_apply_spell_checklist).pack(side="left", padx=(0, 10))
        ttk.Button(sp_btn_row, text="⭐ Save Checked Spells as Favorites", command=self.action_save_checked_spells_as_favorites).pack(side="left", padx=5)

        # Scroll Frame container isolates canvas and scrollbars from other widgets
        scroll_frame = ttk.Frame(grid_card, style="Card.TFrame")
        scroll_frame.pack(fill="both", expand=True, pady=(2, 6))

        canvas = tk.Canvas(scroll_frame, bg=self.card_bg, highlightthickness=0, height=80)
        self.register_canvas(canvas, "card")
        scrollbar = ttk.Scrollbar(scroll_frame, orient="vertical", command=canvas.yview)
        xscrollbar = ttk.Scrollbar(scroll_frame, orient="horizontal", command=canvas.xview)
        self.spells_scroll_frame = ttk.Frame(canvas, style="Card.TFrame")

        self.spells_scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas_win = canvas.create_window((0, 0), window=self.spells_scroll_frame, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(canvas_win, width=max(e.width, self.spells_scroll_frame.winfo_reqwidth())))
        canvas.configure(yscrollcommand=scrollbar.set, xscrollcommand=xscrollbar.set)
        self._bind_mousewheel_scroll(canvas)

        scrollbar.pack(side="right", fill="y")
        xscrollbar.pack(side="bottom", fill="x")
        canvas.pack(side="left", fill="both", expand=True)

        self.spell_vars = [tk.BooleanVar(value=(i in self.favorite_spells)) for i in range(len(ALL_SPELLS))]
        spell_vars_by_id = {i: v for i, v in enumerate(self.spell_vars)}
        self.spell_cbs = self._populate_organized_spells_grid(
            self.spells_scroll_frame, spell_vars_by_id, show_fav_star=True
        )

    def _build_inventory_tab(self):
        tab = ttk.Frame(self.notebook, padding=5)
        self.notebook.add(tab, text="Artifacts")

        scrollable_frame = self._make_scrollable_tab(tab, bg_kind="dark")

        # Artifact option lists (rebuilt by _apply_game_profile when HotA is detected)
        self._rebuild_artifact_lists()

        # Equipped Artifacts Card
        eq_card = ttk.Frame(scrollable_frame, style="Card.TFrame", padding=10)
        eq_card.pack(fill="x", padx=5, pady=5)

        eq_header = ttk.Frame(eq_card, style="Card.TFrame")
        eq_header.pack(fill="x", pady=(0, 5))

        ttk.Label(eq_header, text="Equipped Artifacts (Paperdoll Slots)", style="Header.TLabel").pack(side="left")

        self.filter_slots_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(eq_header, text="Filter by Valid Equipment Slot", variable=self.filter_slots_var, command=self._on_toggle_slot_filter).pack(side="right", padx=5)

        eq_grid = ttk.Frame(eq_card, style="Card.TFrame")
        eq_grid.pack(fill="x", pady=2)

        self.eq_combos = []
        self.eq_rows = {}
        slot_list = list(game_data.EQUIPPED_SLOT_NAMES) + [(game_data.MISC5_SLOT, "Misc 5")]
        for i, (slot_idx, slot_name) in enumerate(slot_list):
            col = 0 if i < 7 else 1
            row = i if i < 7 else i - 7

            row_frame = ttk.Frame(eq_grid, style="Card.TFrame")
            row_frame.grid(row=row, column=col, padx=8, pady=2, sticky="w")
            self.eq_rows[slot_idx] = row_frame

            ttk.Label(row_frame, text=f"{slot_name}:", width=12, style="Card.TLabel").pack(side="left")
            cvar = tk.StringVar(value="[Empty]")
            vals = self.slot_artifact_names.get(slot_idx, self.artifact_names)
            cb = SearchableCombobox(row_frame, textvariable=cvar, values=vals,
                                    theme_getter=self._get_popup_palette, width=26)
            cb.pack(side="left")
            self._searchable_combos.append(cb)
            self.eq_combos.append((slot_idx, cvar, cb))

        eq_btn_row = ttk.Frame(eq_card, style="Card.TFrame")
        eq_btn_row.pack(fill="x", pady=(8, 2))

        ttk.Button(eq_btn_row, text="Apply Equipped Artifacts", style="Accent.TButton", command=self.action_apply_equipped_artifacts).pack(side="left", padx=5)

        # War Machines & Spell Book Card
        wm_card = ttk.Frame(scrollable_frame, style="Card.TFrame", padding=10)
        wm_card.pack(fill="x", padx=5, pady=5)

        wm_header = ttk.Frame(wm_card, style="Card.TFrame")
        wm_header.pack(fill="x", pady=(0, 4))
        ttk.Label(wm_header, text="War Machines & Spell Book", style="Header.TLabel").pack(side="left")

        wm_row = ttk.Frame(wm_card, style="Card.TFrame")
        wm_row.pack(fill="x", pady=3)

        self.wm_vars = {}
        self.wm_cbs = {}
        wm_info = [
            ("ballista", "🏹 Ballista"),
            ("cannon", "💣 Cannon"),
            ("ammo_cart", "📦 Ammo Cart"),
            ("first_aid", "⛺ First Aid Tent"),
            ("catapult", "🏰 Catapult"),
            ("spell_book", "📖 Spell Book"),
        ]
        for key, label in wm_info:
            var = tk.BooleanVar(value=False)
            cb = ttk.Checkbutton(wm_row, text=label, variable=var, command=lambda k=key: self._on_toggle_war_machine(k))
            cb.pack(side="left", padx=10)
            self.wm_vars[key] = var
            self.wm_cbs[key] = cb

        wm_btn_row = ttk.Frame(wm_card, style="Card.TFrame")
        wm_btn_row.pack(fill="x", pady=(4, 0))
        ttk.Button(wm_btn_row, text="⚡ Equip All War Machines & Spell Book", command=self.action_equip_all_war_machines).pack(side="left", padx=5)
        ttk.Button(wm_btn_row, text="Remove War Machines", command=self.action_clear_war_machines).pack(side="left", padx=5)

        # Backpack Quick Add Card
        bp_card = ttk.Frame(scrollable_frame, style="Card.TFrame", padding=10)
        bp_card.pack(fill="x", padx=5, pady=5)

        ttk.Label(bp_card, text="Backpack Management", style="Header.TLabel").pack(anchor="w", pady=(0, 5))

        add_row = ttk.Frame(bp_card, style="Card.TFrame")
        add_row.pack(fill="x", pady=4)

        ttk.Label(add_row, text="Add to Backpack:", style="Card.TLabel").pack(side="left", padx=5)
        default_bp_item = self.backpack_artifact_names[0] if self.backpack_artifact_names else ""
        self.bp_add_var = tk.StringVar(value=default_bp_item)
        self.bp_cb = SearchableCombobox(add_row, textvariable=self.bp_add_var, values=self.backpack_artifact_names,
                                        theme_getter=self._get_popup_palette, width=32)
        self.bp_cb.pack(side="left", padx=5)
        self._searchable_combos.append(self.bp_cb)
        if self.backpack_artifact_names:
            self.bp_cb.current(0)

        ttk.Button(add_row, text="➕ Add to Backpack", style="Accent.TButton", command=self.action_add_to_backpack).pack(side="left", padx=5)

        preset_row = ttk.Frame(bp_card, style="Card.TFrame")
        preset_row.pack(fill="x", pady=4)

        ttk.Button(preset_row, text="📚 Give 4 Elemental Magic Tomes", command=self.action_give_tomes).pack(side="left", padx=4)
        ttk.Button(preset_row, text="👑 Give Angelic Alliance & Combo Gear", command=self.action_give_combo_artifacts).pack(side="left", padx=4)
        ttk.Button(preset_row, text="👢 Give Movement Gear", command=self.action_give_movement_gear).pack(side="left", padx=4)

        # Safety & Scrub Card
        safety_card = ttk.Frame(scrollable_frame, style="Card.TFrame", padding=10)
        safety_card.pack(fill="x", padx=5, pady=5)

        ttk.Label(safety_card, text="Inventory Safety & Repair", style="Header.TLabel").pack(anchor="w", pady=(0, 3))
        ttk.Label(safety_card, text="Resets corrupted overflow bytes in backpack back to clean empty slots (-1). Genuine items are untouched.", style="Muted.TLabel").pack(anchor="w", pady=(0, 8))

        s_btn_row = ttk.Frame(safety_card, style="Card.TFrame")
        s_btn_row.pack(fill="x", pady=2)

        ttk.Button(s_btn_row, text="🛡️ Scrub Corrupted Inventory Slots", style="Green.TButton", command=self.action_clean_inventory).pack(side="left", padx=5)
        ttk.Button(s_btn_row, text="💾 Snapshot Inventory", command=self.action_backup_inventory).pack(side="left", padx=5)
        ttk.Button(s_btn_row, text="↩️ Restore Snapshot", command=self.action_restore_inventory).pack(side="left", padx=5)

        self.inv_status_lbl = ttk.Label(safety_card, text="Inventory Status: Ready.", style="Card.TLabel")
        self.inv_status_lbl.pack(anchor="w", pady=(8, 2))

    def _build_forge_tab(self):
        tab = ttk.Frame(self.notebook, padding=5)
        self.notebook.add(tab, text="Forge")
        content = self._make_scrollable_tab(tab, bg_kind="dark")

        self.forge_offer_vars = {}
        self.forge_basket = []
        self.forge_catalog_ids = []
        self.forge_tier_var = tk.StringVar(value="All")
        self.forge_affordable_var = tk.BooleanVar(value=False)
        self.forge_search_var = tk.StringVar(value="")
        self._inspected_art_id = None

        # Top Header Card
        head_card = ttk.Frame(content, style="Card.TFrame", padding=8)
        head_card.pack(fill="x", padx=5, pady=(4, 4))

        head_top = ttk.Frame(head_card, style="Card.TFrame")
        head_top.pack(fill="x")
        ttk.Label(head_top, text="Artifact Forge / Trade", style="Header.TLabel").pack(side="left")
        ttk.Button(head_top, text="🔄 Refresh Backpack", command=self._refresh_forge_backpack).pack(side="right", padx=2)
        ttk.Label(
            head_card,
            text="Artifacts: Treasure=1 · Minor=2 · Major=3 · Relic=4  |  Scrolls: Lv1=0.5, Lv2=1, Lv3=2, Lv4=3, Lv5=4  (🧩=Combo)",
            style="Muted.TLabel"
        ).pack(anchor="w", pady=(2, 0))

        # Two-Column Trade Area: Left = Backpack Offer (smaller), Right = Catalog Receive (wider)
        trade_row = ttk.Frame(content, style="TFrame")
        trade_row.pack(fill="x", padx=5, pady=2)
        trade_row.columnconfigure(0, weight=2)
        trade_row.columnconfigure(1, weight=3)

        # Left Card: Your Backpack (Offer)
        offer_card = ttk.Frame(trade_row, style="Card.TFrame", padding=8)
        offer_card.grid(row=0, column=0, sticky="nsew", padx=(0, 4))

        offer_hdr = ttk.Frame(offer_card, style="Card.TFrame")
        offer_hdr.pack(fill="x", pady=(0, 4))
        ttk.Label(offer_hdr, text="Your Backpack (Offer)", style="Header.TLabel").pack(side="left")
        ttk.Button(offer_hdr, text="Clear Offer", style="Compact.TButton", command=self._forge_clear_offer).pack(side="right")

        self.forge_offer_lbl = ttk.Label(offer_card, text="Offered: 0 pts (0 items)", style="Card.TLabel")
        self.forge_offer_lbl.pack(anchor="w", pady=(0, 4))

        bp_scroll_wrap = ttk.Frame(offer_card, style="Card.TFrame")
        bp_scroll_wrap.pack(fill="both", expand=True)
        bp_canvas = tk.Canvas(bp_scroll_wrap, bg=self.card_bg, highlightthickness=0, width=210, height=175)
        self.register_canvas(bp_canvas, "card")
        bp_sb = ttk.Scrollbar(bp_scroll_wrap, orient="vertical", command=bp_canvas.yview)
        self.forge_bp_inner = ttk.Frame(bp_canvas, style="Card.TFrame")
        self.forge_bp_inner.bind("<Configure>", lambda e: bp_canvas.configure(scrollregion=bp_canvas.bbox("all")))
        bp_win = bp_canvas.create_window((0, 0), window=self.forge_bp_inner, anchor="nw")
        bp_canvas.bind("<Configure>", lambda e: bp_canvas.itemconfig(bp_win, width=e.width))
        bp_canvas.configure(yscrollcommand=bp_sb.set)
        self._bind_mousewheel_scroll(bp_canvas)
        bp_sb.pack(side="right", fill="y")
        bp_canvas.pack(side="left", fill="both", expand=True)

        # Right Card: Artifact Catalog (Receive)
        catalog_card = ttk.Frame(trade_row, style="Card.TFrame", padding=8)
        catalog_card.grid(row=0, column=1, sticky="nsew", padx=(4, 0))

        cat_hdr = ttk.Frame(catalog_card, style="Card.TFrame")
        cat_hdr.pack(fill="x", pady=(0, 4))
        ttk.Label(cat_hdr, text="Artifact Catalog (Receive)", style="Header.TLabel").pack(side="left")
        ttk.Checkbutton(
            cat_hdr, text="Affordable Only",
            variable=self.forge_affordable_var, command=self._refresh_forge_catalog
        ).pack(side="right")

        tier_row = ttk.Frame(catalog_card, style="Card.TFrame")
        tier_row.pack(fill="x", pady=(0, 4))
        self.forge_tier_btns = {}
        tier_specs = (
            ("All", "All", 0, 0),
            ("Treasure", "Treasure (1)", 0, 1),
            ("Minor", "Minor (2)", 0, 2),
            ("Major", "Major (3)", 1, 0),
            ("Relic", "Relic (4)", 1, 1),
        )
        for tkey, tlabel, r_idx, c_idx in tier_specs:
            b = ttk.Button(
                tier_row, text=tlabel,
                style="CompactAccent.TButton" if tkey == "All" else "Compact.TButton",
                command=lambda t=tkey: self._set_forge_tier_filter(t)
            )
            b.grid(row=r_idx, column=c_idx, padx=(0, 4), pady=(0, 3), sticky="w")
            self.forge_tier_btns[tkey] = b

        search_row = ttk.Frame(catalog_card, style="Card.TFrame")
        search_row.pack(fill="x", pady=(0, 4))
        ttk.Label(search_row, text="Search:", style="Card.TLabel").pack(side="left", padx=(0, 4))
        search_entry = ttk.Entry(search_row, textvariable=self.forge_search_var)
        search_entry.pack(side="left", fill="x", expand=True)
        self.forge_search_var.trace_add("write", lambda *_: self._refresh_forge_catalog())
        ttk.Button(search_row, text="✕", width=3, command=lambda: self.forge_search_var.set("")).pack(side="left", padx=(4, 0))

        cat_lb_wrap = ttk.Frame(catalog_card, style="Card.TFrame")
        cat_lb_wrap.pack(fill="both", expand=True)
        cat_sb = ttk.Scrollbar(cat_lb_wrap, orient="vertical")
        self.forge_catalog_lb = tk.Listbox(
            cat_lb_wrap, height=8,
            bg=self.entry_bg, fg=self.fg_text,
            selectbackground=self.select_bg, selectforeground=self.select_fg,
            activestyle="none", highlightthickness=1, relief="flat",
            exportselection=False, font=("Segoe UI", 9),
            yscrollcommand=cat_sb.set
        )
        cat_sb.configure(command=self.forge_catalog_lb.yview)
        self.register_listbox(self.forge_catalog_lb)
        cat_sb.pack(side="right", fill="y")
        self.forge_catalog_lb.pack(side="left", fill="both", expand=True)
        self.forge_catalog_lb.bind("<<ListboxSelect>>", self._on_forge_catalog_select)
        self.forge_catalog_lb.bind("<Double-Button-1>", lambda e: self.action_forge_add_selected())

        cat_btn_row = ttk.Frame(catalog_card, style="Card.TFrame")
        cat_btn_row.pack(fill="x", pady=(4, 0))
        ttk.Button(cat_btn_row, text="➕ Add Selected to Basket", style="Accent.TButton", command=self.action_forge_add_selected).pack(side="left")

        # Receive Basket & Trade Action Card
        basket_card = ttk.Frame(content, style="Card.TFrame", padding=8)
        basket_card.pack(fill="x", padx=5, pady=4)

        b_hdr = ttk.Frame(basket_card, style="Card.TFrame")
        b_hdr.pack(fill="x", pady=(0, 4))
        ttk.Label(b_hdr, text="Receive Basket", style="Header.TLabel").pack(side="left")
        self.forge_status_lbl = ttk.Label(b_hdr, text="Select offered item(s) and add desired artifact(s) to the basket.", style="Muted.TLabel")
        self.forge_status_lbl.pack(side="right")

        b_lb_wrap = ttk.Frame(basket_card, style="Card.TFrame")
        b_lb_wrap.pack(fill="x")
        b_sb = ttk.Scrollbar(b_lb_wrap, orient="vertical")
        self.forge_basket_lb = tk.Listbox(
            b_lb_wrap, height=3,
            bg=self.entry_bg, fg=self.fg_text,
            selectbackground=self.select_bg, selectforeground=self.select_fg,
            activestyle="none", highlightthickness=1, relief="flat",
            exportselection=False, font=("Segoe UI", 9),
            yscrollcommand=b_sb.set
        )
        b_sb.configure(command=self.forge_basket_lb.yview)
        self.register_listbox(self.forge_basket_lb)
        b_sb.pack(side="right", fill="y")
        self.forge_basket_lb.pack(side="left", fill="both", expand=True)
        self.forge_basket_lb.bind("<<ListboxSelect>>", self._on_forge_basket_select)

        b_btn_row = ttk.Frame(basket_card, style="Card.TFrame")
        b_btn_row.pack(fill="x", pady=(6, 0))
        ttk.Button(b_btn_row, text="⚖️ Complete Trade", style="Accent.TButton", command=self.action_complete_forge_trade).pack(side="left", padx=(0, 6))
        ttk.Button(b_btn_row, text="Remove Selected", command=self.action_forge_remove_selected).pack(side="left", padx=4)
        ttk.Button(b_btn_row, text="Clear Basket", command=self.action_forge_clear_basket).pack(side="left", padx=4)

        # Combo Artifact Recipe Inspector Card
        combo_card = ttk.Frame(content, style="Card.TFrame", padding=8)
        combo_card.pack(fill="x", padx=5, pady=(2, 6))

        self.forge_combo_title_lbl = ttk.Label(combo_card, text="Combo Artifact Recipe Inspector", style="Header.TLabel")
        self.forge_combo_title_lbl.pack(anchor="w", pady=(0, 3))

        self.forge_combo_body = ttk.Frame(combo_card, style="Card.TFrame")
        self.forge_combo_body.pack(fill="x")
        ttk.Label(
            self.forge_combo_body,
            text="Select any 🧩 artifact in your Backpack, Catalog, or Basket to view its Combo recipe and owned pieces.",
            style="Muted.TLabel"
        ).pack(anchor="w")

        self._refresh_forge_catalog()

    def _build_resources_tab(self):
        tab = ttk.Frame(self.notebook, padding=5)
        self.notebook.add(tab, text="Resources")
        content = self._make_scrollable_tab(tab, bg_kind="dark")

        card = ttk.Frame(content, style="Card.TFrame", padding=15)
        card.pack(fill="x", padx=5, pady=5)

        self.res_header_lbl = ttk.Label(card, text="Player Resources", style="Header.TLabel")
        self.res_header_lbl.pack(anchor="w", pady=(0, 2))
        ttk.Label(card, text="Always edits the player whose turn it currently is (follows hot-seat turns).", style="Muted.TLabel").pack(anchor="w", pady=(0, 10))

        grid = ttk.Frame(card, style="Card.TFrame")
        grid.pack(fill="x", pady=5)

        self.res_entries = {}
        res_names = ["Wood", "Mercury", "Ore", "Sulfur", "Crystal", "Gems", "Gold"]
        for i, name in enumerate(res_names):
            r = i // 2
            c = (i % 2) * 3

            ttk.Label(grid, text=f"{name}:", style="Card.TLabel", width=10).grid(row=r, column=c, padx=5, pady=4, sticky="e")
            e_var = tk.StringVar(value="0")
            e = ttk.Entry(grid, textvariable=e_var, width=12)
            e.grid(row=r, column=c+1, padx=5, pady=4)
            self.res_entries[name] = e_var

        btn_box = ttk.Frame(card, style="Card.TFrame")
        btn_box.pack(fill="x", pady=(15, 5))

        ttk.Button(btn_box, text="⭐ Refill Rich Resources (100k Gold / 200 Wood / 100 Rare)", style="Green.TButton", command=self.action_refill_rich_resources).pack(side="left", padx=5)
        ttk.Button(btn_box, text="Set Custom Amounts", style="Accent.TButton", command=self.action_set_custom_resources).pack(side="left", padx=5)
        ttk.Button(btn_box, text="Refresh Current Resources", command=self._refresh_resources).pack(side="left", padx=5)

    # Connection & Polling
    def try_connect(self, quiet=False):
        ok, msg = self.mem.connect()
        if ok:
            self._set_status("ok", f"Connected · {self.mem.game_name} · {self.mem.hero_count} heroes")
            self.set_log(msg)
            self._apply_game_profile()
            self._populate_heroes_dropdown()
            self._refresh_resources()
            return True
        if "not found" in msg:
            self._set_status("warn", "Waiting for Heroes III to start...")
        elif "map loaded" in msg:
            self._set_status("warn", "Game found · load a map or save")
        else:
            self._set_status("error", "Can't access the game")
        if not quiet or self._status_state == "error":
            self.set_log(msg)
        if not IS_WINDOWS and "ptrace" in msg and not self._ptrace_prompted:
            self._ptrace_prompted = True
            self._offer_ptrace_fix()
        return False

    def _offer_ptrace_fix(self):
        """Linux: Yama ptrace_scope blocks reading Wine's game memory; offer to relax it until reboot."""
        if not messagebox.askyesno(
                "Allow Memory Access",
                "Linux is blocking the trainer from reading the game's memory "
                "(kernel.yama.ptrace_scope).\n\nAllow same-user memory access until the next reboot? "
                "You'll be asked for your password."):
            return
        try:
            subprocess.run(["pkexec", "sysctl", "-w", "kernel.yama.ptrace_scope=0"], check=True, timeout=120)
        except Exception as e:
            messagebox.showerror("Allow Memory Access",
                                 f"Couldn't change the setting ({e}).\n\nRun this in a terminal instead:\n"
                                 "sudo sysctl -w kernel.yama.ptrace_scope=0")
            return
        self.try_connect()

    # Game profile (SoD vs HotA)
    def _rebuild_creature_lists(self):
        creatures = self.profile["creatures"]
        # Exclude unused placeholders (122, 124, 126, 128) and siege weapons/towers (145-150, 152) from dropdown selection
        excluded_ids = {145, 146, 147, 148, 149, 150, 152}
        is_hota = self._active_profile_name == "HotA"
        name_counts = {}
        for _cid, name in creatures:
            name_counts[name] = name_counts.get(name, 0) + 1

        # Labels read "Pikeman (Castle)"; the ID is only shown if two creatures share a name.
        self.creature_id_map = {-1: "[Empty]"}
        self.creature_label_to_id = {"[Empty]": -1}
        self.creature_label_town = {}
        for cid, name in creatures:
            town = game_data.creature_town(cid, is_hota)
            label = f"{name} ({town})" if name_counts[name] == 1 else f"{name} ({town}, ID {cid})"
            self.creature_id_map[cid] = label
            self.creature_label_to_id[label] = cid
            self.creature_label_town[label] = town
        # Grouped by town in game order (Castle ... Bulwark), Neutral last; dwelling order within a town
        town_rank = {town: i for i, town in enumerate(game_data.TOWN_ORDER)}
        selectable = [(cid, name) for cid, name in creatures
                      if cid not in excluded_ids and "NOT USED" not in name.upper()]
        selectable.sort(key=lambda c: (town_rank[self.creature_label_town[self.creature_id_map[c[0]]]],
                                       game_data.creature_sort_pos(c[0])))
        self.creature_names = ["[Empty]"] + [self.creature_id_map[cid] for cid, _name in selectable]

    def _rebuild_artifact_lists(self):
        # Non-paperdoll / non-backpack artifact IDs (handled via dedicated slots / checkboxes)
        # Spell Book, Spell Scroll, Catapult, Ballista, Ammo Cart, First Aid Tent, Cannon (HotA)
        non_paperdoll_ids = {0, 1, 3, 4, 5, 6, game_data.HOTA_CANNON_ID}
        artifacts = self.profile["artifacts"]
        art_dict = self.profile["artifact_dict"]

        # Artifact options list (includes [Empty] for unequipping)
        self.artifact_names = ["[Empty]"] + [f"{name} (ID: {aid})" for aid, name in artifacts if aid not in non_paperdoll_ids]
        self.artifact_id_map = {-1: "[Empty]"}
        for aid, name in art_dict.items():
            self.artifact_id_map[aid] = f"{name} (ID: {aid})"

        # Slot-specific artifact lists (Slots 0-12 Paperdoll + 18 Misc 5)
        self.slot_artifact_names = {}
        for slot_idx, aids in self.profile["slot_artifact_ids"].items():
            allowed = [aid for aid in aids if aid in art_dict and aid not in non_paperdoll_ids]
            self.slot_artifact_names[slot_idx] = ["[Empty]"] + [f"{art_dict[aid]} (ID: {aid})" for aid in allowed]
        if game_data.MISC5_SLOT not in self.slot_artifact_names:
            self.slot_artifact_names[game_data.MISC5_SLOT] = list(self.slot_artifact_names.get(9, ["[Empty]"]))

        # Dedicated Backpack options list (No [Empty], no Spell Book, no War Machines)
        self.backpack_artifact_names = [f"{name} (ID: {aid})" for aid, name in artifacts if aid not in non_paperdoll_ids]

    def _apply_game_profile(self):
        """Switches creature / artifact / skill lists and HotA-only widgets to match the connected game."""
        is_hota = self.mem.is_hota
        name = "HotA" if is_hota else "SoD"
        if name == self._active_profile_name:
            return
        self._active_profile_name = name
        self.profile = game_data.build_profile(is_hota)
        n = self.mem.num_skills

        self.root.title(f"{APP_NAME} - {'Horn of the Abyss' if is_hota else 'Shadow of Death / Complete'}")
        self.show_all_cb.configure(text=f"Show All {self.mem.hero_count or self.profile['max_heroes']} Heroes")

        # Secondary skills: show 28 (SoD) or 30 (HotA) rows
        for i, row in enumerate(self.skill_rows):
            if i < n:
                row.grid()
            else:
                row.grid_remove()
        self.skills_desc_lbl.configure(text=f"Writes exactly {n} skill bytes to memory. Never spills or touches inventory.")
        self.teach_all_skills_btn.configure(text=f"🔥 Teach ALL {n} Skills (Expert)")
        if hasattr(self, "skills_lock_row"):
            if is_hota:
                self.skills_lock_row.pack_forget()
                self.mem.frozen_skills_heroes.clear()
                self.freeze_skills_var.set(False)
            else:
                self.skills_lock_row.pack(fill="x", pady=(5, 0))
        self._update_skill_favorite_markers()

        # Creatures
        self._rebuild_creature_lists()
        for cb in self.troop_combos:
            cb["values"] = self.creature_names

        # Artifacts
        self._rebuild_artifact_lists()
        self._on_toggle_slot_filter()
        self.bp_cb["values"] = self.backpack_artifact_names
        if self.backpack_artifact_names and self.bp_add_var.get() not in self.backpack_artifact_names:
            self.bp_cb.current(0)
        if hasattr(self, "forge_catalog_lb"):
            self._refresh_forge_catalog()
            self._inspect_combo_for_artifact(self._inspected_art_id)

        # HotA-only widgets: Misc 5 slot and Cannon
        misc5_row = self.eq_rows.get(game_data.MISC5_SLOT)
        if misc5_row is not None:
            if is_hota:
                misc5_row.grid()
            else:
                misc5_row.grid_remove()
        cannon_cb = self.wm_cbs.get("cannon")
        if cannon_cb is not None:
            if is_hota:
                cannon_cb.pack(side="left", padx=10, after=self.wm_cbs["ballista"])
            else:
                cannon_cb.pack_forget()

    def set_log(self, text):
        self.log_lbl.configure(text=text)

    def _populate_heroes_dropdown(self):
        if not self.mem.is_connected():
            return
        all_heroes = self.mem.get_all_heroes()
        self.heroes_list = all_heroes

        if not self.show_all_heroes_var.get():
            filtered = [h for h in all_heroes if h["is_active"]]
        else:
            filtered = all_heroes

        dropdown_values = []
        current_name = self.selected_hero["name"] if self.selected_hero else None
        cur_turn_color = self.mem.get_current_player_color()
        matched_idx = None

        self._hero_label_owner = {}
        for idx, h in enumerate(filtered):
            dropdown_values.append(self._hero_label(h))
            if current_name and h["name"] == current_name:
                matched_idx = idx
            elif matched_idx is None and not current_name and cur_turn_color and h.get("owner_name") == cur_turn_color:
                matched_idx = idx

        if matched_idx is None:
            matched_idx = 0

        self.hero_combobox["values"] = dropdown_values
        if dropdown_values:
            self.hero_combobox.current(matched_idx)
            self._on_hero_selected()

    def _hero_label(self, h):
        """Dropdown text for a hero, e.g. "Jeremy (Lv 18) [Red Active]". Also records its owner for coloring."""
        color_lbl = h.get("owner_name") or "Player"
        tag = f" [{color_lbl} Active]" if h["is_active"] else ""
        freeze_tags = self.mem.get_hero_freeze_tags(h["address"])
        freeze_str = f" [🔒 {', '.join(freeze_tags)}]" if freeze_tags else ""
        label = f"{h['name']} (Lv {h['level']}){tag}{freeze_str}"
        self._hero_label_owner[label] = h.get("owner", -1) if h["is_active"] else -1
        return label

    def _update_hero_dropdown_labels(self):
        if not self.mem.is_connected() or not self.heroes_list:
            return
        if not self.show_all_heroes_var.get():
            filtered = [h for h in self.heroes_list if h["is_active"]]
        else:
            filtered = self.heroes_list

        # Don't rewrite the box while someone is typing a search into it
        hc = self.hero_combobox
        if hc._popup is not None or hc.get() not in hc._all_values:
            return

        current_idx = self.hero_combobox.current()
        self._hero_label_owner = {}
        dropdown_values = [self._hero_label(h) for h in filtered]

        self.hero_combobox["values"] = dropdown_values
        if 0 <= current_idx < len(dropdown_values):
            self.hero_combobox.current(current_idx)

    def _on_hero_selected(self, event=None):
        if not self.mem.is_connected():
            return
        sel_idx = self.hero_combobox.current()
        if sel_idx < 0:
            return

        if not self.show_all_heroes_var.get():
            display_list = [h for h in self.heroes_list if h["is_active"]]
        else:
            display_list = self.heroes_list

        if sel_idx < len(display_list):
            new_hero = display_list[sel_idx]
            prev_addr = self.selected_hero["address"] if self.selected_hero else None
            self.selected_hero = new_hero
            if prev_addr != new_hero["address"] and hasattr(self, "forge_basket"):
                self.forge_basket.clear()
                self._refresh_forge_basket_ui()
                self._inspected_art_id = None
            self._refresh_hero_ui()

    def _format_artifact_display(self, art_id, mod=-1):
        if art_id == -1:
            return "[Empty]"
        if art_id == 1:
            spell_name = "Unknown Spell"
            if 0 <= mod < len(ALL_SPELLS):
                spell_name = ALL_SPELLS[mod]
            elif mod != -1:
                spell_name = f"Spell #{mod}"
            return f"Spell Scroll ({spell_name}) (ID: 1)"
        return self.artifact_id_map.get(art_id, f"Unknown ({art_id})")

    def _refresh_hero_ui(self):
        if not self.selected_hero or not self.mem.is_connected():
            return
        addr = self.selected_hero["address"]
        details = self.mem.get_hero_details(addr)
        h_name = details["name"]

        freeze_tags = self.mem.get_hero_freeze_tags(addr)
        lock_status = f" | Active Locks: {', '.join(freeze_tags)}" if freeze_tags else ""
        info = (f"Hero: {h_name:<10} | Level: {details['level']:2d} | "
                f"Movement: {details['cur_movement']:4d}/{details['max_movement']:4d} | "
                f"Mana: {details['mana']:3d} | "
                f"Stats: A:{details['attack']:2d} D:{details['defense']:2d} P:{details['power']:2d} K:{details['knowledge']:2d}{lock_status}")
        self.hero_info_lbl.configure(text=info)

        # Update per-hero freeze checkboxes
        self.freeze_mv_var.set(self.mem.is_hero_frozen_movement(addr))
        self.freeze_mana_var.set(self.mem.is_hero_frozen_mana(addr))
        self.freeze_skills_var.set(self.mem.is_hero_frozen_skills(addr))

        # Dynamic checkbox text reflecting current hero
        if hasattr(self, "freeze_mv_cb"):
            self.freeze_mv_cb.configure(text=f"Lock Movement ({h_name})")
        if hasattr(self, "freeze_mana_cb"):
            self.freeze_mana_cb.configure(text=f"Lock Mana ({h_name})")
        if hasattr(self, "freeze_skills_cb"):
            self.freeze_skills_cb.configure(text=f"Lock / Freeze Skills ({h_name})")

        self.atk_var.set(str(details["attack"]))
        self.dfn_var.set(str(details["defense"]))
        self.pwr_var.set(str(details["power"]))
        self.knw_var.set(str(details["knowledge"]))

        sec_levels = details["secondary_skills"]
        level_names = ["None (0)", "Basic (1)", "Advanced (2)", "Expert (3)"]
        for i in range(min(len(sec_levels), len(self.skill_combos))):
            lvl = sec_levels[i]
            self.skill_combos[i].set(level_names[lvl])

        active_count = sum(1 for v in sec_levels if v > 0)
        if hasattr(self, "skills_count_lbl"):
            if active_count <= 8:
                self.skills_count_lbl.configure(text=f"Individual Skill Levels ({active_count} / 8 Standard Slots)")
            elif self.mem.is_hota:
                self.skills_count_lbl.configure(text=f"Individual Skill Levels ({active_count} Skills Active)")
            else:
                self.skills_count_lbl.configure(text=f"Individual Skill Levels ({active_count} Skills - Lock Recommended)")

        spells = details["spells_known"]
        learned_count = sum(spells)
        self.spells_count_lbl.configure(text=f"Learned Spells: {learned_count} / {len(spells)}")
        for i in range(min(len(spells), len(self.spell_vars))):
            self.spell_vars[i].set(bool(spells[i]))

        # Load troops
        troop_types = details.get("troop_types", [-1]*7)
        troop_counts = details.get("troop_counts", [0]*7)
        for i in range(7):
            t_id = troop_types[i]
            count = troop_counts[i]
            name_str = self.creature_id_map.get(t_id, f"Unknown ({t_id})" if t_id != -1 else "[Empty]")
            self.troop_type_vars[i].set(name_str)
            self.troop_count_vars[i].set(str(max(0, count)))

        # Load equipped artifacts
        equipped = self.mem.get_equipped_artifacts(addr)
        use_filter = getattr(self, "filter_slots_var", None) and self.filter_slots_var.get()
        for item in self.eq_combos:
            slot_idx, cvar, cb = item[0], item[1], item[2]
            if slot_idx < len(equipped):
                art_id, mod = equipped[slot_idx]
                name_str = self._format_artifact_display(art_id, mod)
                if use_filter and hasattr(self, "slot_artifact_names"):
                    base_vals = list(self.slot_artifact_names.get(slot_idx, self.artifact_names))
                else:
                    base_vals = list(self.artifact_names)
                if name_str not in base_vals:
                    base_vals.append(name_str)
                cb["values"] = base_vals
                cvar.set(name_str)

        # Load war machines & spell book
        if hasattr(self, "wm_vars"):
            wm_status = self.mem.get_war_machines(addr)
            for key, var in self.wm_vars.items():
                var.set(wm_status.get(key, False))

        # Refresh Artifact Forge backpack view & combo progress
        if hasattr(self, "forge_bp_inner"):
            self._refresh_forge_backpack()

    def _refresh_resources(self):
        if not self.mem.is_connected():
            return
        color = self.mem.get_current_player_color()
        if hasattr(self, "res_header_lbl"):
            self.res_header_lbl.configure(
                text=f"Player Resources ({color} Player's Turn)" if color else "Player Resources"
            )
        res = self.mem.get_resources()
        for k, v in res.items():
            if k in self.res_entries:
                self.res_entries[k].set(str(v))

    def _periodic_poll(self):
        # Auto-(re)connect: every ~3 s while the game isn't attached
        self._poll_ticks = getattr(self, "_poll_ticks", 0) + 1
        if not self.mem.is_connected():
            if self._status_state == "ok":
                self.mem.disconnect()
                self.selected_hero = None
                self._set_status("warn", "Game closed · waiting for it to start...")
            # Waiting for the process is cheap; a running game with no map loaded triggers a full
            # memory scan, and a permissions error won't fix itself, so those retry less often.
            interval = 3 if "start" in self._status_text else 15
            if self._poll_ticks % interval == 0:
                self.try_connect(quiet=True)
        if self.mem.is_connected() and self.selected_hero:
            try:
                addr = self.selected_hero["address"]
                details = self.mem.get_hero_details(addr)
                freeze_tags = self.mem.get_hero_freeze_tags(addr)
                lock_status = f" | Active Locks: {', '.join(freeze_tags)}" if freeze_tags else ""
                info = (f"Hero: {details['name']:<10} | Level: {details['level']:2d} | "
                        f"Movement: {details['cur_movement']:4d}/{details['max_movement']:4d} | "
                        f"Mana: {details['mana']:3d} | "
                        f"Stats: A:{details['attack']:2d} D:{details['defense']:2d} P:{details['power']:2d} K:{details['knowledge']:2d}{lock_status}")
                self.hero_info_lbl.configure(text=info)
                color = self.mem.get_current_player_color()
                if hasattr(self, "res_header_lbl") and color:
                    self.res_header_lbl.configure(text=f"Player Resources ({color} Player's Turn)")
            except Exception:
                pass
        self.root.after(1000, self._periodic_poll)

    # Actions: Movement & Mana
    def action_refill_movement(self):
        if not self.selected_hero:
            return
        self.mem.set_movement(self.selected_hero["address"])
        self.set_log(f"{self.selected_hero['name']}: Movement refilled!")
        self._refresh_hero_ui()

    def _toggle_freeze_mv(self):
        if not self.selected_hero:
            return
        addr = self.selected_hero["address"]
        is_locked = self.freeze_mv_var.get()
        self.mem.set_hero_freeze_movement(addr, is_locked)
        state = "locked / infinite" if is_locked else "unlocked"
        self.set_log(f"{self.selected_hero['name']}: Movement {state}.")
        self._update_hero_dropdown_labels()

    def action_refill_mana(self):
        if not self.selected_hero:
            return
        self.mem.set_mana(self.selected_hero["address"], 999)
        self.set_log(f"{self.selected_hero['name']}: Mana refilled to 999!")
        self._refresh_hero_ui()

    def _toggle_freeze_mana(self):
        if not self.selected_hero:
            return
        addr = self.selected_hero["address"]
        is_locked = self.freeze_mana_var.get()
        self.mem.set_hero_freeze_mana(addr, is_locked)
        state = "locked / infinite" if is_locked else "unlocked"
        self.set_log(f"{self.selected_hero['name']}: Mana {state}.")
        self._update_hero_dropdown_labels()

    # Actions: Primary Skills
    def action_set_primary_skills(self):
        if not self.selected_hero:
            return
        try:
            a = int(self.atk_var.get())
            d = int(self.dfn_var.get())
            p = int(self.pwr_var.get())
            k = int(self.knw_var.get())
            self.mem.set_primary_skills(self.selected_hero["address"], a, d, p, k)
            self.set_log(f"{self.selected_hero['name']}: Primary stats set to {a}/{d}/{p}/{k}!")
            self._refresh_hero_ui()
        except ValueError:
            messagebox.showerror("Invalid Input", "Please enter valid integer values for primary skills.")

    def action_add_10_primary(self):
        self._add_to_primary(10)

    def action_add_50_primary(self):
        self._add_to_primary(50)

    def _add_to_primary(self, delta):
        if not self.selected_hero:
            return
        try:
            a = min(99, int(self.atk_var.get()) + delta)
            d = min(99, int(self.dfn_var.get()) + delta)
            p = min(99, int(self.pwr_var.get()) + delta)
            k = min(99, int(self.knw_var.get()) + delta)
            self.atk_var.set(str(a))
            self.dfn_var.set(str(d))
            self.pwr_var.set(str(p))
            self.knw_var.set(str(k))
            self.action_set_primary_skills()
        except Exception:
            pass

    # Actions: Secondary Skills
    def action_teach_favorite_skills(self):
        if not self.selected_hero:
            return
        addr = self.selected_hero["address"]
        n = self.mem.num_skills
        levels = [3 if i in self.favorite_skills else 0 for i in range(n)]
        self.mem.set_secondary_skills(addr, levels)
        if not self.mem.is_hota and (self.freeze_skills_var.get() or self.mem.is_hero_frozen_skills(addr)):
            self.mem.set_hero_freeze_skills(addr, True, levels)
            self.freeze_skills_var.set(True)
        taught = sum(1 for v in levels if v > 0)
        self.set_log(f"{self.selected_hero['name']}: Taught {taught} favorite skills at Expert level!")
        self._refresh_hero_ui()
        self._update_hero_dropdown_labels()

    def action_teach_all_skills(self):
        if not self.selected_hero:
            return
        addr = self.selected_hero["address"]
        n = self.mem.num_skills
        levels = [3] * n
        self.mem.set_secondary_skills(addr, levels)
        if not self.mem.is_hota and (self.freeze_skills_var.get() or self.mem.is_hero_frozen_skills(addr)):
            self.mem.set_hero_freeze_skills(addr, True, levels)
            self.freeze_skills_var.set(True)
        self.set_log(f"{self.selected_hero['name']}: All {n} secondary skills set to Expert (3)!")
        self._refresh_hero_ui()
        self._update_hero_dropdown_labels()

    def action_clear_skills(self):
        if not self.selected_hero:
            return
        addr = self.selected_hero["address"]
        n = self.mem.num_skills
        levels = [0] * n
        self.mem.set_secondary_skills(addr, levels)
        if self.mem.is_hero_frozen_skills(addr):
            self.mem.set_hero_freeze_skills(addr, False)
            self.freeze_skills_var.set(False)
        self.set_log(f"{self.selected_hero['name']}: Secondary skills cleared.")
        self._refresh_hero_ui()
        self._update_hero_dropdown_labels()

    def action_apply_skill_checklist(self):
        if not self.selected_hero:
            return
        addr = self.selected_hero["address"]
        n = self.mem.num_skills
        levels = []
        for cvar in self.skill_combos[:n]:
            txt = cvar.get()
            lvl = int(txt.split("(")[-1].replace(")", "")) if "(" in txt else 0
            levels.append(lvl)
        self.mem.set_secondary_skills(addr, levels)
        if not self.mem.is_hota and (self.freeze_skills_var.get() or self.mem.is_hero_frozen_skills(addr)):
            self.mem.set_hero_freeze_skills(addr, True, levels)
            self.freeze_skills_var.set(True)
        active_count = sum(1 for v in levels if v > 0)
        self.set_log(f"{self.selected_hero['name']}: {active_count} skills applied and registered to hero slots!")
        self._refresh_hero_ui()
        self._update_hero_dropdown_labels()

    def _toggle_freeze_skills(self):
        if not self.selected_hero:
            return
        addr = self.selected_hero["address"]
        if self.mem.is_hota:
            self.mem.set_hero_freeze_skills(addr, False)
            self.freeze_skills_var.set(False)
            return
        is_locked = self.freeze_skills_var.get()
        if is_locked:
            n = self.mem.num_skills
            levels = []
            for cvar in self.skill_combos[:n]:
                txt = cvar.get()
                lvl = int(txt.split("(")[-1].replace(")", "")) if "(" in txt else 0
                levels.append(lvl)
            self.mem.set_hero_freeze_skills(addr, True, levels)
            self.set_log(f"{self.selected_hero['name']}: Secondary skills locked & frozen!")
        else:
            self.mem.set_hero_freeze_skills(addr, False)
            self.set_log(f"{self.selected_hero['name']}: Skills lock removed.")
        self._update_hero_dropdown_labels()

    def action_unlock_all_heroes(self):
        self.mem.clear_all_hero_freezes()
        self.freeze_skills_var.set(False)
        self.freeze_mv_var.set(False)
        self.freeze_mana_var.set(False)
        self.set_log("All hero locks removed.")
        self._refresh_hero_ui()
        self._update_hero_dropdown_labels()

    def _save_presets(self, silent=False):
        try:
            PRESETS["theme"] = self.current_theme
            PRESETS["favorite_skills"] = sorted(list(self.favorite_skills))
            PRESETS["favorite_spells"] = sorted(list(self.favorite_spells))
            PRESETS["unlearned_favorite_spell_indices"] = [i for i in range(len(ALL_SPELLS)) if i not in self.favorite_spells]
            app_paths.save_presets(PRESETS)
            return True
        except Exception as e:
            if not silent:
                messagebox.showerror("Save Error", f"Could not save settings to {app_paths.USER_PRESETS_FILE}: {e}")
            return False

    def _update_skill_favorite_markers(self):
        n = self.mem.num_skills
        for lbl, sk_name, i in self.skill_labels:
            fav_marker = "★ " if i in self.favorite_skills else "  "
            lbl.configure(text=f"{fav_marker}{sk_name}:")
        if hasattr(self, "teach_fav_skills_btn"):
            active_fav_count = sum(1 for i in self.favorite_skills if i < n)
            self.teach_fav_skills_btn.configure(text=f"⭐ Teach Favorite Skills ({active_fav_count} Skills)")

    def action_save_current_skills_as_favorites(self):
        n = self.mem.num_skills
        new_favs = set()
        for idx, cvar in enumerate(self.skill_combos[:n]):
            txt = cvar.get()
            lvl = int(txt.split("(")[-1].replace(")", "")) if "(" in txt else 0
            if lvl > 0:
                new_favs.add(idx)
        if not new_favs:
            messagebox.showwarning("No Skills Selected", "Please select at least one skill with level > 0 to save as favorites.")
            return
        self.favorite_skills = new_favs
        self._save_presets()
        self._update_skill_favorite_markers()
        self.set_log(f"Saved {len(self.favorite_skills)} active skills as favorite skills!")
        messagebox.showinfo("Favorites Saved", f"Successfully saved {len(self.favorite_skills)} skills as your favorites!")

    def open_configure_favorite_skills_dialog(self):
        dlg = tk.Toplevel(self.root)
        dlg.title("Configure Favorite Secondary Skills")
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        dw = min(520, max(480, sw - 60))
        dh = min(620, max(440, sh - 100))
        dlg.geometry(f"{dw}x{dh}")
        dlg.minsize(480, 380)
        dlg.configure(bg=self.bg_dark)
        dlg.transient(self.root)
        dlg.grab_set()

        header = ttk.Frame(dlg, style="Card.TFrame", padding=12)
        header.pack(fill="x", padx=10, pady=(10, 5))
        ttk.Label(header, text="Configure Favorite Secondary Skills", style="Header.TLabel").pack(anchor="w")
        ttk.Label(header, text="Skills marked here will be taught by the 'Teach Favorite Skills' button.", style="Muted.TLabel").pack(anchor="w", pady=(2, 0))

        n = self.mem.num_skills
        active_skills = self.profile["skills"]
        skill_vars = {}
        for i in range(n):
            skill_vars[i] = tk.BooleanVar(value=(i in self.favorite_skills))

        content_frame = ttk.Frame(dlg, style="Card.TFrame", padding=10)
        content_frame.pack(fill="both", expand=True, padx=10, pady=5)

        canvas = tk.Canvas(content_frame, bg=self.card_bg, highlightthickness=0)
        self.register_canvas(canvas, "card")
        scrollbar = ttk.Scrollbar(content_frame, orient="vertical", command=canvas.yview)
        inner = ttk.Frame(canvas, style="Card.TFrame")
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        self._bind_mousewheel_scroll(canvas)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        rows_per_col = (len(active_skills) + 1) // 2
        for i, sk_name in enumerate(active_skills):
            col = i // rows_per_col
            row = i % rows_per_col
            cb = ttk.Checkbutton(inner, text=f"{sk_name}", variable=skill_vars[i])
            cb.grid(row=row, column=col, padx=12, pady=3, sticky="w")

        quick_frame = ttk.Frame(dlg, style="Card.TFrame", padding=6)
        quick_frame.pack(fill="x", padx=10, pady=2)

        def select_all():
            for v in skill_vars.values():
                v.set(True)

        def clear_all():
            for v in skill_vars.values():
                v.set(False)

        def reset_defaults():
            for i, v in skill_vars.items():
                v.set(i in DEFAULT_FAVORITE_SKILLS)

        ttk.Button(quick_frame, text="Select All", command=select_all).pack(side="left", padx=5)
        ttk.Button(quick_frame, text="Clear All", command=clear_all).pack(side="left", padx=5)
        ttk.Button(quick_frame, text="Reset Default (26 Skills)", command=reset_defaults).pack(side="left", padx=5)

        bot_frame = ttk.Frame(dlg, style="Card.TFrame", padding=10)
        bot_frame.pack(fill="x", padx=10, pady=(5, 10))

        def on_save():
            new_favs = set(i for i, v in skill_vars.items() if v.get())
            if not new_favs:
                if not messagebox.askyesno("No Skills Selected", "You have selected 0 favorite skills. Are you sure?"):
                    return
            self.favorite_skills = new_favs
            self._save_presets()
            self._update_skill_favorite_markers()
            self.set_log(f"Favorite skills updated ({len(self.favorite_skills)} skills).")
            dlg.destroy()

        ttk.Button(bot_frame, text="💾 Save Favorites", style="Accent.TButton", command=on_save).pack(side="right", padx=5)
        ttk.Button(bot_frame, text="Cancel", command=dlg.destroy).pack(side="right", padx=5)

    # Actions: Troops
    def _parse_creature_id(self, text):
        if not text or text == "[Empty]":
            return -1
        return self.creature_label_to_id.get(text, -1)

    def _set_single_troop_count(self, slot_idx, count):
        self.troop_count_vars[slot_idx].set(str(count))

    def _clear_single_troop(self, slot_idx):
        self.troop_type_vars[slot_idx].set("[Empty]")
        self.troop_count_vars[slot_idx].set("0")

    def action_apply_troops(self):
        if not self.selected_hero:
            return
        troops_list = []
        for i in range(7):
            t_text = self.troop_type_vars[i].get()
            t_id = self._parse_creature_id(t_text)
            try:
                count = int(self.troop_count_vars[i].get())
            except ValueError:
                count = 0
            if t_id == -1:
                count = 0
            troops_list.append((t_id, count))

        self.mem.set_troops(self.selected_hero["address"], troops_list)
        self.set_log(f"{self.selected_hero['name']}: Army updated successfully!")
        self._refresh_hero_ui()

    def action_boost_existing_troops(self):
        if not self.selected_hero:
            return
        current_troops = self.mem.get_troops(self.selected_hero["address"])
        boosted = []
        for t_id, count in current_troops:
            if t_id != -1:
                boosted.append((t_id, 9999))
            else:
                boosted.append((-1, 0))
        self.mem.set_troops(self.selected_hero["address"], boosted)
        self.set_log(f"{self.selected_hero['name']}: All existing troops refilled to 9,999!")
        self._refresh_hero_ui()

    def action_load_power_army(self):
        if not self.selected_hero:
            return
        # 13: Archangel, 97: Ancient Behemoth, 41: Titan, 83: Black Dragon, 67: Dread Knight, 55: Arch Devil, 125: Phoenix
        power_army = [
            (13, 1000),   # Archangels
            (97, 1000),   # Ancient Behemoths
            (41, 1000),   # Titans
            (83, 1000),   # Black Dragons
            (67, 1000),   # Dread Knights
            (55, 1000),   # Arch Devils
            (125, 1000)   # Phoenixes
        ]
        self.mem.set_troops(self.selected_hero["address"], power_army)
        self.set_log(f"{self.selected_hero['name']}: Legendary Power Army loaded!")
        self._refresh_hero_ui()

    def action_clear_all_troops(self):
        if not self.selected_hero:
            return
        cleared = [(-1, 0)] * 7
        self.mem.set_troops(self.selected_hero["address"], cleared)
        self.set_log(f"{self.selected_hero['name']}: Troops cleared.")
        self._refresh_hero_ui()

    # Actions: Spells
    def action_teach_favorite_spells(self):
        if not self.selected_hero:
            return
        mask = [1 if i in self.favorite_spells else 0 for i in range(len(ALL_SPELLS))]
        self.mem.teach_spells(self.selected_hero["address"], mask)
        self.set_log(f"{self.selected_hero['name']}: Taught {len(self.favorite_spells)} favorite spells!")
        self._refresh_hero_ui()

    def action_teach_all_spells(self):
        if not self.selected_hero:
            return
        mask = [1] * len(ALL_SPELLS)
        self.mem.teach_spells(self.selected_hero["address"], mask)
        self.set_log(f"{self.selected_hero['name']}: Taught ALL {len(ALL_SPELLS)} spells!")
        self._refresh_hero_ui()

    def action_clear_spells(self):
        if not self.selected_hero:
            return
        mask = [0] * len(ALL_SPELLS)
        self.mem.teach_spells(self.selected_hero["address"], mask)
        self.set_log(f"{self.selected_hero['name']}: Spellbook cleared.")
        self._refresh_hero_ui()

    def action_apply_spell_checklist(self):
        if not self.selected_hero:
            return
        mask = [1 if v.get() else 0 for v in self.spell_vars]
        self.mem.teach_spells(self.selected_hero["address"], mask)
        self.set_log(f"{self.selected_hero['name']}: Custom spell checklist applied!")
        self._refresh_hero_ui()

    def _update_spell_favorite_markers(self):
        for cb, sp_name, i in self.spell_cbs:
            fav_indicator = "★ " if i in self.favorite_spells else "  "
            cb.configure(text=f"{fav_indicator}{sp_name}")
        if hasattr(self, "teach_fav_spells_btn"):
            self.teach_fav_spells_btn.configure(text=f"⭐ Teach Favorite Spells ({len(self.favorite_spells)} Spells)")

    def action_save_checked_spells_as_favorites(self):
        new_favs = set()
        for idx, svar in enumerate(self.spell_vars):
            if svar.get():
                new_favs.add(idx)
        if not new_favs:
            messagebox.showwarning("No Spells Checked", "Please check at least one spell to save as favorites.")
            return
        self.favorite_spells = new_favs
        self._save_presets()
        self._update_spell_favorite_markers()
        self.set_log(f"Saved {len(self.favorite_spells)} checked spells as favorite spells!")
        messagebox.showinfo("Favorites Saved", f"Successfully saved {len(self.favorite_spells)} spells as your favorites!")

    def open_configure_favorite_spells_dialog(self):
        dlg = tk.Toplevel(self.root)
        dlg.title("Configure Favorite Spells")
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        dw = min(740, max(660, sw - 60))
        dh = min(640, max(440, sh - 100))
        dlg.geometry(f"{dw}x{dh}")
        dlg.minsize(480, 380)
        dlg.configure(bg=self.bg_dark)
        dlg.transient(self.root)
        dlg.grab_set()

        header = ttk.Frame(dlg, style="Card.TFrame", padding=12)
        header.pack(fill="x", padx=10, pady=(10, 5))
        ttk.Label(header, text="Configure Favorite Spells", style="Header.TLabel").pack(anchor="w")
        ttk.Label(header, text="Spells marked here will be taught by the 'Teach Favorite Spells' button.", style="Muted.TLabel").pack(anchor="w", pady=(2, 0))

        spell_vars = {}
        for i in range(len(ALL_SPELLS)):
            spell_vars[i] = tk.BooleanVar(value=(i in self.favorite_spells))

        content_frame = ttk.Frame(dlg, style="Card.TFrame", padding=10)
        content_frame.pack(fill="both", expand=True, padx=10, pady=5)

        canvas = tk.Canvas(content_frame, bg=self.card_bg, highlightthickness=0, height=180)
        self.register_canvas(canvas, "card")
        scrollbar = ttk.Scrollbar(content_frame, orient="vertical", command=canvas.yview)
        xscrollbar = ttk.Scrollbar(content_frame, orient="horizontal", command=canvas.xview)
        inner = ttk.Frame(canvas, style="Card.TFrame")
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas_win = canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(canvas_win, width=max(e.width, inner.winfo_reqwidth())))
        canvas.configure(yscrollcommand=scrollbar.set, xscrollcommand=xscrollbar.set)
        self._bind_mousewheel_scroll(canvas)

        scrollbar.pack(side="right", fill="y")
        xscrollbar.pack(side="bottom", fill="x")
        canvas.pack(side="left", fill="both", expand=True)

        self._populate_organized_spells_grid(inner, spell_vars, show_fav_star=False)

        quick_frame = ttk.Frame(dlg, style="Card.TFrame", padding=6)
        quick_frame.pack(fill="x", padx=10, pady=2)

        def select_all():
            for v in spell_vars.values():
                v.set(True)

        def clear_all():
            for v in spell_vars.values():
                v.set(False)

        def reset_defaults():
            for i, v in spell_vars.items():
                v.set(i in DEFAULT_FAVORITE_SPELLS)

        ttk.Button(quick_frame, text="Select All", command=select_all).pack(side="left", padx=5)
        ttk.Button(quick_frame, text="Clear All", command=clear_all).pack(side="left", padx=5)
        ttk.Button(quick_frame, text="Reset Default (54 Spells)", command=reset_defaults).pack(side="left", padx=5)

        bot_frame = ttk.Frame(dlg, style="Card.TFrame", padding=10)
        bot_frame.pack(fill="x", padx=10, pady=(5, 10))

        def on_save():
            new_favs = set(i for i, v in spell_vars.items() if v.get())
            if not new_favs:
                if not messagebox.askyesno("No Spells Selected", "You have selected 0 favorite spells. Are you sure?"):
                    return
            self.favorite_spells = new_favs
            self._save_presets()
            self._update_spell_favorite_markers()
            self.set_log(f"Favorite spells updated ({len(self.favorite_spells)} spells).")
            dlg.destroy()

        ttk.Button(bot_frame, text="💾 Save Favorites", style="Accent.TButton", command=on_save).pack(side="right", padx=5)
        ttk.Button(bot_frame, text="Cancel", command=dlg.destroy).pack(side="right", padx=5)

    # Actions: Artifacts
    def _parse_artifact_id(self, text):
        if not text or text == "[Empty]":
            return -1
        if "ID: " in text:
            try:
                return int(text.split("ID: ")[-1].replace(")", ""))
            except:
                return -1
        return -1

    def _on_toggle_slot_filter(self):
        use_filter = self.filter_slots_var.get()
        for slot_idx, cvar, cb in self.eq_combos:
            current_val = cvar.get()
            if use_filter:
                base_vals = list(self.slot_artifact_names.get(slot_idx, self.artifact_names))
            else:
                base_vals = list(self.artifact_names)
            if current_val and current_val not in base_vals:
                base_vals.append(current_val)
            cb["values"] = base_vals

    def action_apply_equipped_artifacts(self):
        if not self.selected_hero:
            return
        addr = self.selected_hero["address"]
        current_equipped = self.mem.get_equipped_artifacts(addr)
        for item in self.eq_combos:
            slot_idx, cvar = item[0], item[1]
            art_id = self._parse_artifact_id(cvar.get())
            mod = -1
            if art_id == 1:
                # Preserve existing scroll's spell ID if already holding a scroll in this slot
                if slot_idx < len(current_equipped) and current_equipped[slot_idx][0] == 1:
                    mod = current_equipped[slot_idx][1]
            self.mem.set_equipped_artifact(addr, slot_idx, art_id, mod=mod)
        self.set_log(f"{self.selected_hero['name']}: Equipped artifacts updated!")
        self._refresh_hero_ui()

    def _on_toggle_war_machine(self, machine_key):
        if not self.selected_hero:
            return
        addr = self.selected_hero["address"]
        enabled = self.wm_vars[machine_key].get()
        self.mem.set_war_machine(addr, machine_key, enabled)
        label = machine_key.replace("_", " ").title()
        state = "equipped" if enabled else "unequipped"
        self.set_log(f"{self.selected_hero['name']}: {label} {state}!")
        self._refresh_hero_ui()

    def action_equip_all_war_machines(self):
        if not self.selected_hero:
            return
        addr = self.selected_hero["address"]
        for key in ["ballista", "ammo_cart", "first_aid", "catapult", "spell_book"]:
            self.mem.set_war_machine(addr, key, True)
            self.wm_vars[key].set(True)
        if "cannon" in self.wm_vars:
            self.wm_vars["cannon"].set(False)
        self.set_log(f"{self.selected_hero['name']}: All war machines & spell book equipped!")

    def action_clear_war_machines(self):
        if not self.selected_hero:
            return
        addr = self.selected_hero["address"]
        for key in ["ballista", "cannon", "ammo_cart", "first_aid", "catapult"]:
            if key in self.wm_vars:
                self.mem.set_war_machine(addr, key, False)
                self.wm_vars[key].set(False)
        self.set_log(f"{self.selected_hero['name']}: War machines removed.")

    def action_add_to_backpack(self):
        if not self.selected_hero:
            return
        art_id = self._parse_artifact_id(self.bp_add_var.get())
        if art_id == -1:
            messagebox.showwarning("Select Artifact", "Please choose an artifact to add.")
            return
        ok, slot_idx = self.mem.add_backpack_artifact(self.selected_hero["address"], art_id)
        if ok:
            name = self.profile["artifact_dict"].get(art_id, f"Item {art_id}")
            self.set_log(f"Added {name} to backpack slot {slot_idx+1}!")
            self._refresh_forge_backpack()
        else:
            messagebox.showerror("Backpack Full", "No empty backpack slots found.")

    def action_give_tomes(self):
        if not self.selected_hero:
            return
        # 86: Fire, 87: Air, 88: Water, 89: Earth
        for tid in [86, 87, 88, 89]:
            self.mem.add_backpack_artifact(self.selected_hero["address"], tid)
        self.set_log("All 4 Magic Tomes added to backpack!")
        self._refresh_forge_backpack()

    def action_give_combo_artifacts(self):
        if not self.selected_hero:
            return
        # 129: Angelic Alliance, 130: Cloak of Undead King, 131: Elixir of Life, 132: Armor of Damned,
        # 135: Titan's Thunder, 136: Admiral's Hat, 137: Bow of Sharpshooter, 138: Wizard's Well, 140: Cornucopia
        for cid in [129, 130, 131, 132, 135, 136, 137, 138, 140]:
            self.mem.add_backpack_artifact(self.selected_hero["address"], cid)
        self.set_log("Combination artifacts added to backpack!")
        self._refresh_forge_backpack()

    def action_give_movement_gear(self):
        if not self.selected_hero:
            return
        # 70: Equestrian's Gloves, 98: Boots of Speed, 99: Cape of Velocity, 90: Boots of Levitation, 72: Angel Wings
        for mid in [70, 98, 99, 90, 72]:
            self.mem.add_backpack_artifact(self.selected_hero["address"], mid)
        self.set_log("Movement artifacts added to backpack!")
        self._refresh_forge_backpack()

    # Actions: Resources
    def action_refill_rich_resources(self):
        res = PRESETS.get("resources", {})
        self.mem.set_all_resources(res)
        self._refresh_resources()
        self.set_log("Resources set to rich baseline (100k Gold, 200 Wood/Ore, 100 Rare).")

    def action_set_custom_resources(self):
        try:
            custom = {}
            for k, var in self.res_entries.items():
                custom[k] = int(var.get())
            self.mem.set_all_resources(custom)
            self._refresh_resources()
            self.set_log("Custom resources applied successfully!")
        except ValueError:
            messagebox.showerror("Invalid Input", "Please enter valid integers for resources.")

    # Actions: Inventory Safety
    def action_clean_inventory(self):
        if not self.selected_hero:
            return
        count = self.mem.clean_inventory(self.selected_hero["address"])
        msg = f"Cleaned {count} corrupted slots! All ghost items scrubbed." if count > 0 else "Inventory is already clean (0 corrupted slots)."
        self.inv_status_lbl.configure(text=f"Inventory Status: {msg}")
        self.set_log(msg)
        self._refresh_forge_backpack()

    def action_backup_inventory(self):
        if not self.selected_hero:
            return
        self.inventory_backup = self.mem.backup_inventory(self.selected_hero["address"])
        self.inv_status_lbl.configure(text=f"Inventory Status: Backup snapshot saved ({len(self.inventory_backup)} bytes).")
        self.set_log("Inventory snapshot saved in memory.")

    def action_restore_inventory(self):
        if not self.selected_hero or not self.inventory_backup:
            messagebox.showwarning("No Backup", "Please create an inventory snapshot first.")
            return
        ok = self.mem.restore_inventory(self.selected_hero["address"], self.inventory_backup)
        status = "Snapshot restored successfully!" if ok else "Failed to restore snapshot."
        self.inv_status_lbl.configure(text=f"Inventory Status: {status}")
        self.set_log(status)
        self._refresh_hero_ui()

    # Actions: Artifact Forge / Trade
    @staticmethod
    def _fmt_pts(val):
        if float(val).is_integer():
            return str(int(round(val)))
        return f"{val:g}"

    @classmethod
    def _fmt_pts_label(cls, val):
        return f"{cls._fmt_pts(val)} pt{'s' if val != 1 else ''}"

    def _get_artifact_tier_and_cost(self, art_id, mod=-1):
        if art_id == 1:
            lvl = game_data.SPELL_LEVEL_MAP.get(mod)
            if lvl in game_data.SPELL_SCROLL_LEVEL_POINTS:
                return f"Scroll Lv.{lvl}", game_data.SPELL_SCROLL_LEVEL_POINTS[lvl]
            return "Scroll", 0
        tier = self.profile["artifact_tiers"].get(art_id, "Special")
        cost = game_data.ARTIFACT_TIER_POINTS.get(tier, 0)
        return tier, cost

    def _get_forge_offered_totals(self):
        offered_indices = []
        offered_pts = 0.0
        for slot_idx, (var, aid, mod) in self.forge_offer_vars.items():
            if var.get():
                _tier, pts = self._get_artifact_tier_and_cost(aid, mod)
                if pts > 0:
                    offered_indices.append(slot_idx)
                    offered_pts += pts
        return offered_indices, offered_pts

    def _get_forge_basket_cost(self):
        return sum(self._get_artifact_tier_and_cost(aid)[1] for aid in self.forge_basket)

    def _refresh_forge_backpack(self):
        if not hasattr(self, "forge_bp_inner"):
            return
        for w in self.forge_bp_inner.winfo_children():
            w.destroy()
        self.forge_offer_vars = {}

        if not self.selected_hero or not self.mem.is_connected():
            ttk.Label(self.forge_bp_inner, text="Connect to a game & select a hero.", style="Muted.TLabel").pack(anchor="w", pady=4)
            self._update_forge_trade_status()
            return

        bp = self.mem.get_backpack_artifacts(self.selected_hero["address"])
        comp_map = self.profile["component_to_combo"]
        combo_recipes = self.profile["combo_recipes"]
        valid_rows = [
            (idx, aid, mod)
            for idx, (aid, mod) in enumerate(bp)
            if 0 <= aid <= self.mem.max_artifact_id
        ]

        if not valid_rows:
            ttk.Label(self.forge_bp_inner, text="Hero backpack is empty.", style="Muted.TLabel").pack(anchor="w", pady=4)
        else:
            for slot_idx, aid, mod in valid_rows:
                tier, pts = self._get_artifact_tier_and_cost(aid, mod)
                display = self._format_artifact_display(aid, mod)
                if " (ID:" in display:
                    display = display.rsplit(" (ID:", 1)[0]
                is_combo_piece = (aid in comp_map) or (aid in combo_recipes)
                piece_tag = "🧩 " if is_combo_piece else ""
                cost_tag = f"[{tier} · {self._fmt_pts_label(pts)}]" if pts > 0 else f"[{tier} · Untradeable]"

                row = ttk.Frame(self.forge_bp_inner, style="Card.TFrame")
                row.pack(fill="x", pady=1)

                var = tk.BooleanVar(value=False)
                self.forge_offer_vars[slot_idx] = (var, aid, mod)

                cb = ttk.Checkbutton(
                    row,
                    variable=var,
                    state="normal" if pts > 0 else "disabled",
                    command=lambda a=aid: self._on_forge_offer_toggle(a)
                )
                cb.pack(side="left")

                lbl = ttk.Label(row, text=f"{piece_tag}{display}  {cost_tag}", style="Card.TLabel", cursor="hand2")
                lbl.pack(side="left", fill="x", expand=True)
                lbl.bind("<Button-1>", lambda e, a=aid: self._inspect_combo_for_artifact(a))

        self._update_forge_trade_status()
        if self.forge_affordable_var.get():
            self._refresh_forge_catalog()
        if self._inspected_art_id is not None:
            self._inspect_combo_for_artifact(self._inspected_art_id)

    def _on_forge_offer_toggle(self, art_id):
        self._update_forge_trade_status()
        if self.forge_affordable_var.get():
            self._refresh_forge_catalog()
        self._inspect_combo_for_artifact(art_id)

    def _forge_clear_offer(self):
        for var, _aid, _mod in self.forge_offer_vars.values():
            var.set(False)
        self._update_forge_trade_status()
        if self.forge_affordable_var.get():
            self._refresh_forge_catalog()

    def _set_forge_tier_filter(self, tier):
        self.forge_tier_var.set(tier)
        for tkey, btn in self.forge_tier_btns.items():
            btn.configure(style="CompactAccent.TButton" if tkey == tier else "Compact.TButton")
        self._refresh_forge_catalog()

    def _refresh_forge_catalog(self):
        if not hasattr(self, "forge_catalog_lb"):
            return
        selected_aid = None
        sel = self.forge_catalog_lb.curselection()
        if sel and 0 <= sel[0] < len(self.forge_catalog_ids):
            selected_aid = self.forge_catalog_ids[sel[0]]

        tier_filter = self.forge_tier_var.get()
        query = self.forge_search_var.get().strip().lower()
        affordable_only = self.forge_affordable_var.get()
        _indices, offered_pts = self._get_forge_offered_totals()
        remaining_pts = max(0, offered_pts - self._get_forge_basket_cost())

        comp_map = self.profile["component_to_combo"]
        entries = []
        for aid, name in self.profile["artifacts"]:
            tier, pts = self._get_artifact_tier_and_cost(aid)
            if pts <= 0:  # Excludes Special (Scroll/Grail/Book/War Machines) and Combo artifacts
                continue
            if tier_filter != "All" and tier != tier_filter:
                continue
            if affordable_only and pts > remaining_pts:
                continue
            if query and query not in name.lower():
                continue
            piece_tag = "🧩 " if aid in comp_map else ""
            label = f"[{pts} · {tier:<8}] {piece_tag}{name}"
            entries.append((pts, name.lower(), aid, label))

        entries.sort(key=lambda x: (x[0], x[1]))
        self.forge_catalog_ids = [item[2] for item in entries]
        self.forge_catalog_lb.delete(0, tk.END)
        for item in entries:
            self.forge_catalog_lb.insert(tk.END, item[3])

        if selected_aid in self.forge_catalog_ids:
            idx = self.forge_catalog_ids.index(selected_aid)
            self.forge_catalog_lb.selection_set(idx)
            self.forge_catalog_lb.see(idx)

    def _on_forge_catalog_select(self, _event=None):
        sel = self.forge_catalog_lb.curselection()
        if sel and 0 <= sel[0] < len(self.forge_catalog_ids):
            self._inspect_combo_for_artifact(self.forge_catalog_ids[sel[0]])

    def _on_forge_basket_select(self, _event=None):
        sel = self.forge_basket_lb.curselection()
        if sel and 0 <= sel[0] < len(self.forge_basket):
            self._inspect_combo_for_artifact(self.forge_basket[sel[0]])

    def action_forge_add_selected(self):
        sel = self.forge_catalog_lb.curselection()
        if not sel or sel[0] >= len(self.forge_catalog_ids):
            messagebox.showinfo("Select Artifact", "Select an artifact from the Catalog first.")
            return
        aid = self.forge_catalog_ids[sel[0]]
        self.forge_basket.append(aid)
        self._refresh_forge_basket_ui()
        self._inspect_combo_for_artifact(aid)

    def action_forge_remove_selected(self):
        sel = self.forge_basket_lb.curselection()
        if not sel:
            return
        for idx in sorted(sel, reverse=True):
            if 0 <= idx < len(self.forge_basket):
                self.forge_basket.pop(idx)
        self._refresh_forge_basket_ui()

    def action_forge_clear_basket(self):
        self.forge_basket.clear()
        self._refresh_forge_basket_ui()

    def _refresh_forge_basket_ui(self):
        if not hasattr(self, "forge_basket_lb"):
            return
        self.forge_basket_lb.delete(0, tk.END)
        art_dict = self.profile["artifact_dict"]
        comp_map = self.profile["component_to_combo"]
        for aid in self.forge_basket:
            name = art_dict.get(aid, f"Artifact {aid}")
            tier, pts = self._get_artifact_tier_and_cost(aid)
            piece_tag = "🧩 " if aid in comp_map else ""
            self.forge_basket_lb.insert(tk.END, f"{piece_tag}{name} [{tier} · {pts} pt{'s' if pts != 1 else ''}]")
        self._update_forge_trade_status()
        if self.forge_affordable_var.get():
            self._refresh_forge_catalog()

    def _update_forge_trade_status(self):
        if not hasattr(self, "forge_offer_lbl") or not hasattr(self, "forge_status_lbl"):
            return
        offered_indices, offered_pts = self._get_forge_offered_totals()
        basket_pts = self._get_forge_basket_cost()
        n_offer = len(offered_indices)
        n_basket = len(self.forge_basket)

        self.forge_offer_lbl.configure(
            text=f"Offered: {self._fmt_pts_label(offered_pts)} ({n_offer} item{'s' if n_offer != 1 else ''})"
        )

        if n_basket == 0 and n_offer == 0:
            self.forge_status_lbl.configure(
                text="Check item(s) to offer on the left, then add desired artifact(s) to the basket.",
                foreground=self.fg_muted
            )
        elif n_basket == 0:
            self.forge_status_lbl.configure(
                text=f"Offered: {self._fmt_pts_label(offered_pts)} available — add artifact(s) from Catalog.",
                foreground=self.accent
            )
        elif offered_pts < basket_pts:
            need = basket_pts - offered_pts
            self.forge_status_lbl.configure(
                text=f"Offered: {self._fmt_pts_label(offered_pts)} | Basket: {self._fmt_pts_label(basket_pts)} ({n_basket}) — Need {self._fmt_pts(need)} more pt{'s' if need != 1 else ''}",
                foreground=self.danger_color
            )
        elif offered_pts > basket_pts:
            extra = offered_pts - basket_pts
            self.forge_status_lbl.configure(
                text=f"Offered: {self._fmt_pts_label(offered_pts)} | Basket: {self._fmt_pts_label(basket_pts)} ({n_basket}) — Ready ({self._fmt_pts_label(extra)} forfeited)",
                foreground=self.warn_color
            )
        else:
            self.forge_status_lbl.configure(
                text=f"Offered: {self._fmt_pts_label(offered_pts)} | Basket: {self._fmt_pts_label(basket_pts)} ({n_basket}) — Exact match! Ready to trade",
                foreground=self.success_color
            )

    def action_complete_forge_trade(self):
        if not self.selected_hero or not self.mem.is_connected():
            return
        offered_indices, offered_pts = self._get_forge_offered_totals()
        basket_pts = self._get_forge_basket_cost()
        if not offered_indices:
            messagebox.showwarning("No Offer Selected", "Select at least one artifact in Your Backpack (Offer) to trade.")
            return
        if not self.forge_basket:
            messagebox.showwarning("Empty Basket", "Add at least one artifact from the Catalog to the Receive Basket.")
            return
        if offered_pts < basket_pts:
            messagebox.showwarning(
                "Insufficient Trade Value",
                f"Your offered items total {self._fmt_pts_label(offered_pts)}, but the Receive Basket costs {self._fmt_pts_label(basket_pts)}."
            )
            return

        ok, msg = self.mem.trade_backpack_artifacts(
            self.selected_hero["address"], offered_indices, list(self.forge_basket)
        )
        if not ok:
            messagebox.showerror("Trade Failed", msg)
            return

        n_out = len(self.forge_basket)
        self.forge_basket.clear()
        self.forge_offer_vars.clear()
        self._refresh_forge_basket_ui()
        self._refresh_hero_ui()
        self.set_log(
            f"{self.selected_hero['name']}: Traded {len(offered_indices)} artifact(s) ({self._fmt_pts_label(offered_pts)}) for {n_out} artifact(s) ({self._fmt_pts_label(basket_pts)})!"
        )

    def _find_missing_component_in_catalog(self, comp_id):
        self.forge_affordable_var.set(False)
        self.forge_search_var.set("")
        self._set_forge_tier_filter("All")
        if comp_id in self.forge_catalog_ids:
            idx = self.forge_catalog_ids.index(comp_id)
            self.forge_catalog_lb.selection_clear(0, tk.END)
            self.forge_catalog_lb.selection_set(idx)
            self.forge_catalog_lb.activate(idx)
            self.forge_catalog_lb.see(idx)
            self._inspect_combo_for_artifact(comp_id)

    def action_assemble_combo(self, combo_id):
        if not self.selected_hero or not self.mem.is_connected():
            return
        comp_ids = self.profile["combo_recipes"].get(combo_id, [])
        if not comp_ids:
            return
        ok, msg = self.mem.assemble_combo_artifact(self.selected_hero["address"], combo_id, comp_ids)
        if not ok:
            messagebox.showwarning("Cannot Assemble", msg)
            return
        combo_name = self.profile["artifact_dict"].get(combo_id, f"Combo {combo_id}")
        self.set_log(f"{self.selected_hero['name']}: Assembled {combo_name} into backpack!")
        self._inspected_art_id = combo_id
        self._refresh_hero_ui()

    def _inspect_combo_for_artifact(self, art_id):
        if not hasattr(self, "forge_combo_body"):
            return
        self._inspected_art_id = art_id
        for w in self.forge_combo_body.winfo_children():
            w.destroy()

        combo_recipes = self.profile["combo_recipes"]
        comp_map = self.profile["component_to_combo"]
        art_dict = self.profile["artifact_dict"]

        if art_id in combo_recipes:
            combo_id = art_id
        elif art_id in comp_map:
            combo_id = comp_map[art_id]
        else:
            combo_id = None

        if combo_id is None:
            self.forge_combo_title_lbl.configure(text="Combo Artifact Recipe Inspector")
            name = art_dict.get(art_id, "")
            msg = (
                f"{name} is not part of a Combination Artifact."
                if name else
                "Select any 🧩 artifact in your Backpack, Catalog, or Basket to view its Combo recipe and owned pieces."
            )
            ttk.Label(self.forge_combo_body, text=msg, style="Muted.TLabel").pack(anchor="w")
            return

        combo_name = art_dict.get(combo_id, f"Combo {combo_id}")
        comp_ids = combo_recipes[combo_id]

        # Locate owned pieces in hero's backpack + paperdoll equipped slots
        used_bp = set()
        used_eq = set()
        bp_items = self.mem.get_backpack_artifacts(self.selected_hero["address"]) if (self.selected_hero and self.mem.is_connected()) else []
        eq_items = self.mem.get_equipped_artifacts(self.selected_hero["address"]) if (self.selected_hero and self.mem.is_connected()) else []
        paperdoll_slots = list(range(13)) + ([18] if self.mem.is_hota else [])

        piece_status = []
        owned_count = 0
        for cid in comp_ids:
            loc = None
            for idx, (aid, _mod) in enumerate(bp_items):
                if idx not in used_bp and 0 <= aid <= self.mem.max_artifact_id and aid == cid:
                    used_bp.add(idx)
                    loc = "In Pack"
                    break
            if loc is None:
                for sidx in paperdoll_slots:
                    if sidx < len(eq_items) and sidx not in used_eq and eq_items[sidx][0] == cid:
                        used_eq.add(sidx)
                        loc = "Equipped"
                        break
            if loc is not None:
                owned_count += 1
            piece_status.append((cid, loc))

        self.forge_combo_title_lbl.configure(
            text=f"🧩 {combo_name} — Owned {owned_count} / {len(comp_ids)} pieces"
        )

        pieces_grid = ttk.Frame(self.forge_combo_body, style="Card.TFrame")
        pieces_grid.pack(fill="x", pady=(2, 4))
        for col_i in range(2):
            pieces_grid.columnconfigure(col_i, weight=1)

        rows_per_col = (len(piece_status) + 1) // 2
        for idx, (cid, loc) in enumerate(piece_status):
            col = idx // rows_per_col
            row = idx % rows_per_col
            cname = art_dict.get(cid, f"Artifact {cid}")
            tier, pts = self._get_artifact_tier_and_cost(cid)
            cell = ttk.Frame(pieces_grid, style="Card.TFrame")
            cell.grid(row=row, column=col, sticky="ew", padx=(0, 8), pady=1)

            if loc is not None:
                ttk.Label(
                    cell,
                    text=f"✓ {cname} ({tier} · {pts} pt) [{loc}]",
                    style="Card.TLabel",
                    foreground=self.success_color
                ).pack(side="left")
            else:
                ttk.Label(
                    cell,
                    text=f"✗ {cname} ({tier} · {pts} pt)",
                    style="Card.TLabel",
                    foreground=self.fg_muted
                ).pack(side="left")
                ttk.Button(
                    cell, text="Find", width=5,
                    command=lambda c=cid: self._find_missing_component_in_catalog(c)
                ).pack(side="left", padx=(6, 0))

        if owned_count == len(comp_ids) and self.selected_hero and self.mem.is_connected():
            ttk.Button(
                self.forge_combo_body,
                text=f"⚒️ Assemble {combo_name} into Backpack",
                style="Green.TButton",
                command=lambda c=combo_id: self.action_assemble_combo(c)
            ).pack(anchor="w", pady=(4, 0))

def main():
    root = tk.Tk()
    try:
        GrailApp(root)
    except Exception:
        # The packaged app has no console, so surface start-up errors instead of vanishing.
        import traceback
        err = traceback.format_exc()
        log = os.path.join(app_paths.user_config_dir(), "crash.log")
        try:
            os.makedirs(os.path.dirname(log), exist_ok=True)
            with open(log, "w", encoding="utf-8") as f:
                f.write(err)
        except OSError:
            log = None
        messagebox.showerror(f"{APP_NAME} failed to start",
                             err[-1500:] + (f"\n\nSaved to {log}" if log else ""))
        root.destroy()
        return
    root.mainloop()

if __name__ == "__main__":
    main()

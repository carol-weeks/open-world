#!/usr/bin/env python3
"""2.41.0: the game speaks for itself. With self-voicing on, everything you move to is spoken: buttons, lists,
check boxes, number boxes, what you type, tabs and the words on the screen, so no screen reader is needed. Also
reads the screen under your finger on a touchscreen (touch_gestures.py has the gestures).
It never moves the focus by itself, and it is silent while another program is in front.
Copyright (C) 2026 Carol and Josh (jhdrummer3).
Primary owners: Carol Weeks and Joshua Hildebrand. GNU AGPL v3 or later."""
import os
import subprocess
import time

from gi.repository import Gdk, Gtk

import touch_gestures

LONG = 700          # a text longer than this is read by its first paragraph; the arrow keys read on
SOON = 0.5          # what you move to waits its turn when the game has just said something


def screen_reader_running():
    """True when Orca or Linda runs. Linda is a Python program, so it is found by its script (it is never started)."""
    try:
        if subprocess.run(["pgrep", "-x", "orca"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
            return True
    except OSError:
        pass
    uid = os.getuid()
    for pid in filter(str.isdigit, os.listdir("/proc") if os.path.isdir("/proc") else []):
        try:
            if os.stat(f"/proc/{pid}").st_uid != uid:
                continue
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                args = f.read().split(b"\0")[:6]
        except OSError:
            continue
        if any(os.path.basename(a) in (b"linda.py", b"linda", b"orca") for a in args):
            return True
    return False


# ---- what a control says ------------------------------------------------------------------------------
def tidy(text):
    return " ".join((text or "").split())


def name_of(w):
    acc = w.get_accessible()
    name = (acc.get_name() if acc is not None else "") or ""
    if isinstance(w, Gtk.Button) and not name:
        name = (w.get_label() or "").replace("_", "")
    if isinstance(w, Gtk.ListBoxRow) and not name and isinstance(w.get_child(), Gtk.Label):
        name = w.get_child().get_text()
    return tidy(name)


def tip_of(w):
    tip = tidy(w.get_tooltip_text())
    return "" if tip == name_of(w) else tip


def combo_text(c):
    model, i = c.get_model(), c.get_active()
    if model is None or i < 0:
        return "nothing chosen"
    col = c.get_entry_text_column() if isinstance(c, Gtk.ComboBoxText) else 0
    return f"{tidy(str(model[i][max(0, col)]))}, {i + 1} of {len(model)}"


def number(spin):
    return f"{spin.get_value():.{spin.get_digits()}f}"


def value_of(w):
    """What can change while you stay on a control, in words. None for controls that have nothing to change."""
    if isinstance(w, Gtk.ToggleButton):
        return ("chosen" if w.get_active() else "not chosen") if isinstance(w, Gtk.RadioButton) else \
            ("on, checked" if w.get_active() else "off, not checked")
    if isinstance(w, Gtk.Switch):
        return "on" if w.get_active() else "off"
    if isinstance(w, Gtk.ComboBox):
        return combo_text(w)
    if isinstance(w, Gtk.SpinButton):
        return number(w)
    if isinstance(w, Gtk.Range):
        return f"{w.get_value():g}"
    if isinstance(w, Gtk.Entry):
        text = w.get_text()
        return text if w.get_visibility() else "star " * len(text)
    if isinstance(w, Gtk.Notebook):
        return tab_text(w)
    return None


def tab_text(nb):
    page = nb.get_nth_page(nb.get_current_page())
    return f"{nb.get_tab_label_text(page)}, tab {nb.get_current_page() + 1} of {nb.get_n_pages()}" if page else ""


def kind_of(w):
    for cls, word in ((Gtk.RadioButton, "choice button"), (Gtk.CheckButton, "check box"), (Gtk.ToggleButton, "switch"),
                      (Gtk.Switch, "switch"), (Gtk.Button, "button"), (Gtk.ComboBox, "list of choices"),
                      (Gtk.SpinButton, "number box"), (Gtk.Entry, "text box"), (Gtk.Range, "slider"),
                      (Gtk.ListBox, "list")):
        if isinstance(w, cls):
            return word
    return ""


def describe(w, came_from=None):
    """Everything to say about a control when you arrive on it."""
    if isinstance(w, Gtk.Label):
        text = w.get_text().strip()
        if len(text) > LONG:
            return tidy(text.split("\n\n")[0]) + ". Press Down arrow to read on."
        return tidy(text)
    if isinstance(w, Gtk.Notebook):
        return tab_text(w)
    said = [name_of(w)]
    if isinstance(w, Gtk.ListBoxRow):
        lst = w.get_parent()
        rows = [r for r in lst.get_children() if r.get_visible()] if isinstance(lst, Gtk.ListBox) else [w]
        said.append(f"{rows.index(w) + 1} of {len(rows)}" if w in rows else "")
        old = came_from.get_parent() if isinstance(came_from, Gtk.ListBoxRow) else came_from
        if isinstance(lst, Gtk.ListBox) and old is not lst:
            said.insert(0, f"{name_of(lst)}, list" if name_of(lst) else "list")
            said.append(tip_of(lst))
    else:
        said += [kind_of(w), (value_of(w) or ("blank" if isinstance(w, Gtk.Entry) else "")),
                 "" if w.is_sensitive() else "not available", tip_of(w)]
    return ". ".join(s.rstrip(". ") for s in said if s) + "."


# ---- the things on the screen, in reading order ------------------------------------------------------------
LEAVES = (Gtk.Button, Gtk.ComboBox, Gtk.Entry, Gtk.Range, Gtk.Switch, Gtk.ListBoxRow)


def items(root):
    """Every control and every text on the screen below root, in reading order."""
    out = []

    def walk(w):
        if not w.get_mapped():
            return
        if isinstance(w, LEAVES):
            out.append(w)
        elif isinstance(w, Gtk.Label):
            if w.get_text().strip() and w.get_mnemonic_widget() is None:
                out.append(w)
        elif isinstance(w, Gtk.Notebook):
            page = w.get_nth_page(w.get_current_page())
            if page is not None:
                walk(page)
        elif isinstance(w, Gtk.Container):
            for c in w.get_children():
                walk(c)
    walk(root)
    return out


def _box_in(w, top):
    at = w.translate_coordinates(top, 0, 0)
    return (at[0], at[1], w.get_allocated_width(), w.get_allocated_height()) if at else None


def _inside(box, x, y):
    return box is not None and box[0] <= x < box[0] + box[2] and box[1] <= y < box[1] + box[3]


def at_point(top, x, y):
    """The control or text under a finger, or a (notebook, page) pair for a tab, or None."""
    for w in items(top):
        if _inside(_box_in(w, top), x, y):
            up = w.get_parent()
            while up is not None and up is not top:         # scrolled out of sight does not count
                if isinstance(up, Gtk.ScrolledWindow) and not _inside(_box_in(up, top), x, y):
                    break
                up = up.get_parent()
            else:
                return w
    stack = [top]
    while stack:
        w = stack.pop()
        if isinstance(w, Gtk.Notebook):
            for i in range(w.get_n_pages()):
                lab = w.get_tab_label(w.get_nth_page(i))
                if lab is not None and lab.get_mapped() and lab.get_child_visible() and _inside(_box_in(lab, top), x, y):
                    return w, i
        elif isinstance(w, Gtk.Container):
            stack += w.get_children()
    return None


def screen_text(root):
    """The words on the screen, without the controls."""
    return " ".join(tidy(w.get_text()) for w in items(root) if isinstance(w, Gtk.Label))


# ---- the voice itself ----------------------------------------------------------------------------------------
class SelfVoice:
    """Watches where you are (from the window's timer) and speaks it. on() says if self-voicing is on, and
    talk(text, urgent) speaks. A watcher needs no signals, so windows and rows that come and go cannot confuse it."""

    def __init__(self, win, talk, on, touch_on, touch_switch):
        self.win, self.talk, self.on, self.touch_on, self.touch_switch = win, talk, on, touch_on, touch_switch
        self.top = self.focus = self.value = self.page = self.menu_text = None
        self.caret = 0
        self.last_said = 0.0            # when the game last gave a message
        self.gestures = touch_gestures.Gestures()
        self.at = None                  # where the reading finger is
        self.touch_top = None

    # The window you are in: a dialog, or the game. None while another program is in front.
    def window(self):
        grab = Gtk.grab_get_current()
        dlg = grab.get_toplevel() if grab is not None else None
        for w in (dlg, self.win):
            if isinstance(w, Gtk.Window) and w.get_mapped() and w.get_window_type() == Gtk.WindowType.TOPLEVEL and w.is_active():
                return w
        return None

    def menu_choice(self):
        """The choice you are on in an open list of choices."""
        for t in Gtk.Window.list_toplevels():
            menu = t.get_child() if t.get_mapped() else None
            if isinstance(menu, Gtk.MenuShell):
                it = menu.get_selected_item()
                view = it.get_child() if it is not None else None
                if isinstance(view, Gtk.CellView) and view.get_displayed_row() is not None:
                    path = view.get_displayed_row()
                    model = view.get_model()
                    return f"{tidy(str(model[path][0]))}, {path.get_indices()[0] + 1} of {len(model)}"
                return name_of(it) if it is not None else ""
        return None

    def forget(self):
        self.top = self.focus = self.value = self.page = self.menu_text = None

    def tick(self, now=None):
        now = time.monotonic() if now is None else now
        for g in self.gestures.tick(now):
            self.gesture(*g)
        if not self.on():
            if self.focus is not None:
                self.forget()
            return
        choice = self.menu_choice()
        if choice is not None:
            if choice and choice != self.menu_text:
                self.talk(choice, True)
            self.menu_text = choice
            return
        self.menu_text = None
        top = self.window()
        if top is None:
            return
        focus, parts = _whole(top.get_focus()), []
        if top is not self.top:
            if top is not self.win:                             # a new dialog: its title and its words
                parts += [tidy(top.get_title()), screen_text(top)]
            self.top = top
            self.focus = None if focus is None else self.focus
        if top is self.win:
            page = self.win.notebook.get_current_page()
            if page != self.page:
                if self.page is not None:
                    parts.append(tab_text(self.win.notebook))
                self.page = page
                if focus is self.win.notebook:
                    self._stay(focus)
        if focus is not self.focus:
            came, self.focus = self.focus, focus
            self._stay(focus)
            if focus is not None:
                self.at = focus
                parts.append(describe(focus, came))
        elif focus is not None:
            parts.append(self._changed(focus))
        text = " ".join(p for p in parts if p)
        if text:
            self.talk(text, now - self.last_said > SOON)

    def _stay(self, w):
        """Remember how a control is now, so only later changes are spoken."""
        self.focus = w
        self.value = value_of(w) if w is not None else None
        self.caret = w.get_property("cursor-position") if isinstance(w, (Gtk.Entry, Gtk.Label)) else 0

    def _changed(self, w):
        """What to say when something changed on the control you are on."""
        old, new, was = self.value, value_of(w), self.caret
        caret = w.get_property("cursor-position") if isinstance(w, (Gtk.Entry, Gtk.Label)) else 0
        if new == old and caret == was:
            return ""
        self.value, self.caret = new, caret
        if isinstance(w, Gtk.Label):
            return self._read_from(w.get_text(), was, caret)
        if isinstance(w, Gtk.Entry) and not isinstance(w, Gtk.SpinButton):
            hidden = not w.get_visibility()
            if new == old:
                return "" if hidden else _letter(new, caret)
            if len(new) > len(old) and hidden:
                return "star"
            if len(new) == len(old) + 1 and caret >= 1:
                typed = _letter(new, caret - 1)
                if typed == "space":                            # a finished word is said once more
                    words = new[:caret - 1].split()
                    return words[-1] if words else typed
                return typed
            if len(new) == len(old) - 1 and not hidden:
                return "deleted " + _letter(old, min(caret, len(old) - 1))
            return ("deleted" if len(new) < len(old) else "changed") if hidden else (new or "blank")
        return "" if new == old else new or ""

    @staticmethod
    def _read_from(text, was, caret):
        if abs(caret - was) == 1:
            return _letter(text, caret)
        start, end = text.rfind("\n", 0, caret) + 1, text.find("\n", caret)
        old = text.rfind("\n", 0, was) + 1
        return "" if old == start else tidy(text[start:end if end >= 0 else None]) or "blank line"

    def read_screen(self):
        top = self.window() or self.win
        if top is self.win:
            nb = self.win.notebook
            return f"{tab_text(nb)}. {screen_text(nb)}"
        return f"{tidy(top.get_title())}. {screen_text(top)}"

    # ---- touchscreen --------------------------------------------------------------------------------------
    def touch_event(self, ev, now=None):
        """A touch event from the window system. True when it was used, and must not reach the buttons."""
        now = time.monotonic() if now is None else now
        t, T = ev.type, Gdk.EventType
        if t not in (T.TOUCH_BEGIN, T.TOUCH_UPDATE, T.TOUCH_END, T.TOUCH_CANCEL):
            return False
        if t == T.TOUCH_CANCEL:
            self.gestures.cancel()
            return self.touch_on()
        top = self._top_of(ev)
        if top is None:
            return False                                        # an open list of choices is touched directly
        self.touch_top = top
        seq = ev.touch.sequence
        fid = str(seq) if seq is not None else 0
        _ok, ox, oy = top.get_window().get_origin()
        x, y = ev.touch.x_root - ox, ev.touch.y_root - oy
        step = {T.TOUCH_BEGIN: self.gestures.down, T.TOUCH_UPDATE: self.gestures.move, T.TOUCH_END: self.gestures.up}[t]
        used = self.touch_on()
        for g in step(fid, x, y, now):
            self.gesture(*g)
        return used

    @staticmethod
    def _top_of(ev):
        w = Gtk.get_event_widget(ev)
        top = w.get_toplevel() if w is not None else None
        return top if isinstance(top, Gtk.Window) and top.get_window_type() == Gtk.WindowType.TOPLEVEL else None

    def gesture(self, name, fingers, x, y):
        if name == "tap" and fingers == 3:                      # always works, so it can be found without sight
            self.touch_switch()
            return
        if not self.touch_on():
            return
        top = self.touch_top or self.win
        if name == "tap" and fingers == 2:
            self.win.speaker.stop()
        elif name in ("left", "right") and fingers >= 2:
            nb = self.win.notebook
            if top is self.win:
                nb.set_current_page((nb.get_current_page() + (1 if name == "left" else -1)) % nb.get_n_pages())
                self.at = None
        elif name in ("tap", "explore"):
            hit = at_point(top, x, y)
            if hit is not None and (name == "tap" or hit != self.at):
                self._go(hit)
        elif name == "double":
            self._press()
        elif name in ("left", "right"):
            self._step(top, 1 if name == "right" else -1)
        else:
            self._up_down(top, 1 if name == "up" else -1)

    def _go(self, item):
        came, self.at = self.at, item
        if isinstance(item, tuple):
            nb, i = item
            return self.talk(f"{nb.get_tab_label_text(nb.get_nth_page(i))}, tab", True)
        _show(item)
        self.talk(describe(item, came if isinstance(came, Gtk.Widget) else None), True)

    def _step(self, top, by):
        all_items = items(top)
        if not all_items:
            return
        if self.at in all_items:
            i = all_items.index(self.at) + by
            if not 0 <= i < len(all_items):
                self.talk("End of the screen." if by > 0 else "Top of the screen.", True)
                return
        else:
            i = 0
        self._go(all_items[i])

    def _press(self):
        w = self.at
        if isinstance(w, tuple):
            w[0].set_current_page(w[1])
            return
        if w is None or not w.get_mapped():
            return self.talk("Nothing is chosen. Touch something first.", True)
        if not w.is_sensitive():
            return self.talk("Not available.", True)
        if isinstance(w, Gtk.ListBoxRow):
            lst = w.get_parent()
            lst.select_row(w)
            w.grab_focus()
            self._stay(w)
            lst.emit("row-activated", w)
        elif isinstance(w, (Gtk.ComboBox, Gtk.SpinButton, Gtk.Range)):
            self.talk("Swipe up or down with one finger to change it.", True)
        elif isinstance(w, Gtk.Button):
            if isinstance(w, Gtk.ToggleButton):
                w.clicked()
                self.talk(value_of(w), False)
            else:
                w.clicked()
        elif isinstance(w, Gtk.Entry):
            w.grab_focus()
            self._stay(w)
            self.talk("Type now.", True)
        else:
            self.talk(describe(w), True)

    def _up_down(self, top, by):
        w = self.at if isinstance(self.at, Gtk.Widget) and self.at.get_mapped() else None
        if isinstance(w, Gtk.ComboBox) and w.is_sensitive():
            n = len(w.get_model())
            if n:
                w.set_active(max(0, min(n - 1, w.get_active() + by)))
        elif isinstance(w, Gtk.SpinButton) and w.is_sensitive():
            w.spin(Gtk.SpinType.STEP_FORWARD if by > 0 else Gtk.SpinType.STEP_BACKWARD, 0)
        elif isinstance(w, Gtk.Range) and w.is_sensitive():
            w.set_value(w.get_value() + by * (w.get_adjustment().get_step_increment() or 1))
        else:
            sc = w.get_ancestor(Gtk.ScrolledWindow) if w is not None else None
            sc = sc or next((s for s in _all(top) if isinstance(s, Gtk.ScrolledWindow) and s.get_mapped()), None)
            if sc is not None:
                adj = sc.get_vadjustment()
                was = adj.get_value()
                adj.set_value(was + by * adj.get_page_size() * 0.8)
                self.talk("Scrolled." if adj.get_value() != was else "No more this way.", True)
            return
        if w is self.focus:
            self._stay(w)
        self.talk(value_of(w), True)


def _whole(w):
    """GTK puts the focus on a nameless button inside a list of choices; the list itself is what you are on."""
    if isinstance(w, Gtk.ToggleButton):
        return w.get_ancestor(Gtk.ComboBox) or w
    return w


def _letter(text, i):
    ch = text[i] if 0 <= i < len(text) else ""
    return {"": "end", " ": "space", "\n": "new line"}.get(ch, f"capital {ch}" if ch.isupper() else ch)


def _all(w):
    yield w
    if isinstance(w, Gtk.Container):
        for c in w.get_children():
            yield from _all(c)


def _show(w):
    """Scroll until a control can be seen."""
    up = w.get_parent()
    while up is not None:
        if isinstance(up, Gtk.ScrolledWindow):
            box = _box_in(w, up)
            adj = up.get_vadjustment()
            if box is not None:
                if box[1] < 0:
                    adj.set_value(adj.get_value() + box[1] - 8)
                elif box[1] + box[3] > up.get_allocated_height():
                    adj.set_value(adj.get_value() + box[1] + box[3] - up.get_allocated_height() + 8)
        up = up.get_parent()

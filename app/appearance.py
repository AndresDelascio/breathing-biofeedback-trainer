"""Artwork and native Tk styles for the desktop trainer."""

from math import hypot
from operator import itemgetter
from pathlib import Path
import tkinter as tk
from tkinter import font as tkfont, ttk

ASSETS = Path(__file__).with_name("assets")
BG = "#090c0b"
GUIDE = "#0f1514"  # Matches the background painted into the breathing artwork.
CARD = "#151917"
FIELD = "#0e1210"
EDGE = "#313a35"
CONTROL = "#252c28"
INK = "#f3f6f1"
MUTED = "#b1bbb3"
FAINT = "#56615a"  # Placeholder dashes, so a missing reading does not look like a bright bar.
MINT = "#9fe8c9"
ROSE = "#f5a5b0"
AMBER = "#efd199"
PHASE_BAND = "#20322a"
FONT = "Segoe UI"
MONO = "Consolas"
# px. ttk keeps an image element's border and tiles its centre. With the 3 px centre the
# corners alone need, Tk painted each panel as ~10^4 tiles (first paint 11.8 s, measured).
TILE = 128


def enable_dark_caption(window):
    if window.tk.call("tk", "windowingsystem") != "win32":
        return
    import ctypes
    try:
        set_attribute = ctypes.windll.dwmapi.DwmSetWindowAttribute
    except (OSError, AttributeError):
        return

    def on_map(event):
        if event.widget is window:
            hwnd = ctypes.c_void_p(int(window.frame(), 0))
            enabled = ctypes.c_int(1)
            # DWMWA_USE_IMMERSIVE_DARK_MODE for this native window.
            set_attribute(hwnd, 20, ctypes.byref(enabled), ctypes.sizeof(enabled))

    window.bind("<Map>", on_map, add="+")


def rounded_patch(master, radius, outside, fill, edge):
    """Antialiased rounded tile for a ttk image element, with a TILE px centre to stretch."""
    side = 2 * radius + 5
    middle = side / 2
    colors = [bytes.fromhex(color[1:]) for color in (outside, edge, fill)]
    pixels = bytearray()
    for y in range(side):
        for x in range(side):
            dx = abs(x + .5 - middle) - (middle - radius)
            dy = abs(y + .5 - middle) - (middle - radius)
            distance = hypot(max(dx, 0), max(dy, 0)) + min(max(dx, dy), 0) - radius
            cover = max(0, min(1, .5 - distance))
            inside = max(0, min(1, -.5 - distance))
            for background, border, body in zip(*colors):
                pixels.append(round(background * (1 - cover) + border * (cover - inside) + body * inside))
    # Repeat the middle column and row, which are plain fill and edge, to widen the centre.
    stride, cut, extra = side * 3, (side // 2) * 3, TILE - 3
    rows = [pixels[start:start + stride] for start in range(0, len(pixels), stride)]
    rows = [row[:cut] + row[cut:cut + 3] * extra + row[cut:] for row in rows]
    rows[side // 2:side // 2] = [rows[side // 2]] * extra
    side += extra
    return tk.PhotoImage(master=master, data=f"P6\n{side} {side}\n255\n".encode() + b"".join(rows),
                         format="ppm")


class Appearance:
    def __init__(self, root):
        self.root = root
        self.style = ttk.Style(root)
        self.style.theme_use("clam")
        self.images = []
        self.icons = {}
        sheet = tk.PhotoImage(master=root, file=ASSETS / "symbols.png")
        # The source strip has one 64-pixel cell per symbol.
        symbols = (("mark", 42), ("heart", 64), ("heart_beat", 64), ("heart_idle", 64),
                   ("sensor", 18), ("play", 16), ("pause", 16), ("reset", 16),
                   ("record", 16), ("stop", 16), ("timing", 22))
        for index, (name, size) in enumerate(symbols):
            icon = tk.PhotoImage(master=root, width=size, height=size)
            x = index * 64
            root.tk.call(icon, "copy", sheet, "-from", x, 0, x + size, size)
            self.icons[name] = icon
        root.iconphoto(True, self.icons["mark"])

        for name, fill, outer, edge, radius in (
                ("Guide", GUIDE, BG, "#2d3c34", 18), ("Card", CARD, BG, EDGE, 18),
                ("Source", "#20241e", BG, "#363c30", 13), ("Tabs", FIELD, CARD, EDGE, 9)):
            element = self.element(name, radius, outer, fill, edge)
            self.style.layout(name + ".TFrame", [(element, {"sticky": "nsew"})])
            self.style.configure(name + ".TFrame", background=fill)

        # A disabled Primary button looks like a switched-off Guide button, not a bright one with grey text.
        self.button("Primary", GUIDE, MINT, MINT, "#b3f3d8", "#2c5943", "#0b221a", (18, 9),
                    disabled=("#1b241f", "#38463d"))
        # Same button on a card or dialog: its corners are painted on CARD, and it is as tall as Utility.
        self.button("CardPrimary", CARD, MINT, MINT, "#b3f3d8", "#2c5943", "#0b221a", (14, 7),
                    disabled=("#1b241f", "#38463d"))
        self.button("Guide", GUIDE, "#1b241f", "#38463d", CONTROL, MINT, INK, (14, 9))
        self.button("Header", BG, "#1a201c", "#3a443d", CONTROL, MINT, INK, (13, 8))
        self.button("Utility", CARD, CONTROL, "#424b45", "#323c35", MINT, INK, (12, 7))
        self.button("Tab", FIELD, FIELD, FIELD, "#222a25", MINT, MUTED, (6, 4), selected="#333d35")

        for name in ("TSpinbox", "TCombobox"):
            self.style.configure(name, padding=(8, 5), fieldbackground=FIELD, foreground=INK,
                                 background=CONTROL, arrowcolor=INK, bordercolor="#748076",
                                 lightcolor=FIELD, darkcolor=FIELD, arrowsize=12)
            self.style.map(name, fieldbackground=[("disabled", CARD)], foreground=[("disabled", MUTED)],
                           arrowcolor=[("disabled", MUTED)], bordercolor=[("focus", MINT)],
                           background=[("active", "#374139")])
        # A read-only picker shows its choice as plain text, not as a selection bar.
        self.style.map("TCombobox", selectbackground=[("readonly", FIELD)], selectforeground=[("readonly", INK)],
                       fieldbackground=[("disabled", CARD), ("readonly", FIELD)],
                       foreground=[("disabled", MUTED), ("readonly", INK)])
        self.style.configure("Vertical.TScrollbar", background=CONTROL, troughcolor=FIELD, bordercolor=CARD,
                             lightcolor=CONTROL, darkcolor=CONTROL, arrowcolor=MUTED, arrowsize=12)
        self.style.map("Vertical.TScrollbar", background=[("active", "#374139")])
        for option, color in (("background", FIELD), ("foreground", INK), ("selectBackground", EDGE),
                              ("selectForeground", INK)):
            root.option_add(f"*TCombobox*Listbox.{option}", color)
        for name, color in (("trough", EDGE), ("pbar", MINT)):
            strip = tk.PhotoImage(master=root, width=TILE, height=4)
            strip.put(color, to=(0, 0, TILE, 4))
            self.images.append(strip)
            self.style.element_create(f"Session.{name}", "image", strip, width=2, sticky="nsew")
        self.style.layout("Session.Horizontal.TProgressbar", [
            ("Session.trough", {"sticky": "nsew", "children": [("Session.pbar", {"side": "left"})]})])

    def element(self, name, radius, outer, fill, edge, states=()):
        patch = rounded_patch(self.root, radius, outer, fill, edge)
        self.images.append(patch)
        name += ".surface"
        # width/height keep the element asking for the corner size only, not the widened image.
        side = 2 * radius + 5
        self.style.element_create(name, "image", patch, *states, border=radius + 1, padding=0,
                                  width=side, height=side, sticky="nsew")
        return name

    def button(self, name, outer, fill, edge, hover, focus, ink, padding, selected=None, disabled=None):
        states = []
        if disabled:  # (fill, edge). Listed first: ttk uses the first state that matches.
            patch = rounded_patch(self.root, 8, outer, *disabled)
            self.images.append(patch)
            states.append(("disabled", patch))
        for flags, body, border in ((("selected", "focus"), selected, focus), (("focus",), fill, focus),
                                    (("pressed",), hover, focus), (("selected",), selected, selected),
                                    (("active",), hover, edge)):
            if body:
                patch = rounded_patch(self.root, 8, outer, body, border)
                self.images.append(patch)
                states.append((*flags, patch))
        element = self.element(name + ".Button", 8, outer, fill, edge, states)
        style_name = name + ".TButton"
        self.style.layout(style_name, [(element, {"sticky": "nsew", "children": [
            ("Button.padding", {"sticky": "nsew", "children": [("Button.label", {"sticky": "nsew"})]})]})])
        self.style.configure(style_name, font=(FONT, 10, "bold"), padding=padding, foreground=ink,
                             background=outer, anchor="center")
        foreground_states = [("disabled", MUTED)]
        if selected:
            foreground_states.extend([("selected", INK), ("active", INK)])
        self.style.map(style_name, foreground=foreground_states)


class BreathRing:
    """Resize the oversampled filament artwork in memory as the guide expands."""

    def __init__(self, canvas):
        self.canvas = canvas
        source = tk.PhotoImage(master=canvas, file=ASSETS / "breath_ring.png")
        self.side = source.width()
        ppm = canvas.tk.call(source, "data", "-format", "ppm")
        rgb = ppm.split(b"\n", 3)[3]
        stride = self.side * 3
        self.rows = [rgb[start:start + stride] for start in range(0, len(rgb), stride)]
        self.frames = {}
        self.extent = 0
        self.ruler = tkfont.Font(root=canvas, family=FONT, size=-100)  # measures text at a 100 px font
        self.widths = {}  # text -> px wide at 100 px
        self.art = canvas.create_image(0, 0)
        self.you = canvas.create_oval(0, 0, 0, 0, outline=INK, width=2, state="hidden")  # live breath
        self.note = canvas.create_text(0, 0, anchor="s")
        self.cue = canvas.create_text(0, 0, fill=INK)
        self.detail = canvas.create_text(0, 0)

    # Outer edge of the artwork's filament band, measured as a fraction of the image half-width.
    FILAMENT = .94
    # Free width inside the band as a fraction of the image width, measured on breath_ring.png at the
    # row of each text. The hole is lopsided, so this is twice its narrower side.
    CUE_HOLE, DETAIL_HOLE = .46, .48
    NOTE_PX = 22  # px kept free under the ring, so the outline never crosses the note line

    def fitted(self, text, size_px, hole_px):
        """Font size in px: size_px, or smaller if `text` would be wider than hole_px."""
        if text not in self.widths:
            self.widths[text] = max(1, self.ruler.measure(text))
        return max(9, min(size_px, int(hole_px * 100 / self.widths[text])))  # width grows in step with size

    def draw(self, expansion, cue, detail, detail_color, you=None, note="", note_color=MUTED,
             cue_color=INK, fit=0.0):
        """expansion is the guide (0..1); you is the measured breath on the same scale, or None.

        fit is the smallest ring size (0..1) the texts must fit inside. The caller passes the
        smallest size of the current phase, so the font does not change while the ring moves.
        """
        width, height = self.canvas.winfo_width(), self.canvas.winfo_height() - self.NOTE_PX
        extent = int(min(width * .92, height, 430))
        if extent < 32:
            return
        if extent != self.extent:
            self.extent = extent
            self.frames.clear()
        # A two-pixel change in diameter moves the outside edge by one pixel.
        size = 2 * round(extent * (.72 + .28 * expansion) / 2)
        if size not in self.frames:
            indices = [(2 * x + 1) * self.side // (2 * size) for x in range(size)]
            sample_row = itemgetter(*(3 * x + channel for x in indices for channel in (0, 1, 2)))
            pixels = b"".join(bytes(sample_row(self.rows[y])) for y in indices)
            self.frames[size] = tk.PhotoImage(master=self.canvas, format="ppm",
                                              data=f"P6\n{size} {size}\n255\n".encode() + pixels)
        x, y = width / 2, height / 2
        self.canvas.coords(self.art, x, y)
        self.canvas.itemconfigure(self.art, image=self.frames[size])
        if you is None:
            self.canvas.itemconfigure(self.you, state="hidden")
        else:
            r = extent * (.72 + .28 * min(1, max(0, you))) / 2 * self.FILAMENT
            self.canvas.coords(self.you, x - r, y - r, x + r, y + r)
            self.canvas.itemconfigure(self.you, state="normal")
        self.canvas.coords(self.note, x, height + self.NOTE_PX - 2)
        self.canvas.itemconfigure(self.note, text=note, fill=note_color, font=(FONT, -12))
        # The typography stays still throughout each breath. A long cue gets a smaller font so it
        # stays inside the band; the positions keep to the normal size.
        cue_size = min(42, max(23, round(extent * .113)))
        hole = extent * (.72 + .28 * fit)  # px, image size at the smallest ring of this phase
        self.canvas.coords(self.cue, x, y - cue_size * .23)
        self.canvas.itemconfigure(self.cue, text=cue, fill=cue_color,
                                  font=(FONT, -self.fitted(cue, cue_size, hole * self.CUE_HOLE)))
        self.canvas.coords(self.detail, x, y + cue_size * .58)
        detail_size = max(12, min(16, round(cue_size * .39)))
        self.canvas.itemconfigure(self.detail, text=detail, fill=detail_color,
                                  font=(FONT, -self.fitted(detail, detail_size, hole * self.DETAIL_HOLE)))

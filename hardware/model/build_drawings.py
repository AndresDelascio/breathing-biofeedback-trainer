r"""Engineering drawings of the breathing trainer hardware: one SolidWorks drawing, 2 A3 sheets:
the assembly with its parts list, and the breadboard pin layout.

Run from the repo root after build_solidworks.py, with SOLIDWORKS 2026 installed (1 to 9 minutes in tests):
    .\.venv\Scripts\python.exe hardware\model\build_drawings.py

Opens the assembly in hardware/model/solidworks/ and writes:
    hardware/model/solidworks/breathing_trainer.SLDDRW
    docs/drawings/breathing_trainer_drawings.pdf (all sheets)
    docs/drawings/sheet<N>_<name>.png (one per sheet, A3 at 200 dpi)
Units mm, third-angle projection. Every dimension is the model's nominal value, not a
caliper measurement, and carries its source: [D] datasheet, [V] vendor listing,
[S] industry standard, [E] estimate (no source found, or the model differs from the source).
Edges are picked by their model geometry, so the dimensions follow the parts as built.

Frame: SolidWorks model space is Y-up, so a point (x, y, z) in build_solidworks.py is
(x, z, -y) here. Below, "x", "y", "z" are SolidWorks axes; y is height above the desk.
"""
from pathlib import Path
import time

import pythoncom
import win32com.client as wc
from win32com.client import VARIANT

HERE = Path(__file__).resolve().parent
SWD = HERE / "solidworks"
OUT = HERE.parents[1] / "docs" / "drawings"
DRW = SWD / "breathing_trainer.SLDDRW"
FMT = r"C:\ProgramData\SOLIDWORKS\SOLIDWORKS 2026\lang\english\sheetformat\a3 - iso.slddrt"
MM = 0.001          # the API works in metres; everything below is mm unless named _m
P = 2.54            # breadboard pitch, mm (same as build_solidworks.py)
AX = {"x": 0, "y": 1, "z": 2}
NOTHING = VARIANT(pythoncom.VT_DISPATCH, None)
T0 = time.time()


def doubles(vals):
    return VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [float(v) for v in vals])


def byref():
    return VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)


def hole(col, row):
    """Breadboard hole centre in SolidWorks (x, z), mm. Same grid as build_solidworks.py."""
    ry = {"a": 5.5, "b": 4.5, "c": 3.5, "d": 2.5, "e": 1.5,
          "f": -1.5, "g": -2.5, "h": -3.5, "i": -4.5, "j": -5.5}[row]
    return (col - 32) * P, -ry * P


sw = wc.Dispatch("SldWorks.Application")
sw.Visible = True
assert sw.OpenDoc6(str(SWD / "breathing_trainer.SLDASM"), 2, 1, "", byref(), byref()) is not None, "cannot open assembly"
sw.CloseDoc(str(DRW))
drw = sw.NewDocument(sw.GetUserPreferenceStringValue(10), 8, 0.42, 0.297)   # 10 = drawing template, 8 = A3
drw.SetUnits(0, 0, 0, 2, False)                                             # mm, 2 decimals (trimmed per dimension)
cpm = drw.Extension.CustomPropertyManager("")                               # title-block fields
for k, val in {"Title": "Breathing biofeedback trainer", "Description": "Breathing biofeedback trainer",
               "DrawnBy": "A. Delascio", "DrawnDate": "2026-12-10"}.items():
    cpm.Add3(k, 30, val, 2)                                                 # 30 = text, 2 = replace


# ---------- helpers ----------
def sheet(n, name):
    if n == 1:
        assert drw.SetupSheet5("Sheet1", 8, 12, 1, 1, False, FMT, 0.42, 0.297, "Default", True)
        drw.GetCurrentSheet.SetName(name)
    else:
        assert drw.NewSheet4(name, 8, 12, 1, 1, False, FMT, 0.42, 0.297, "Default", 0, 0, 0, 0, 0, 0)
    title_block()
    note(f"SHEET {n}: {name.upper()}\n"
         "Units mm. Third-angle projection. Nominal model dimensions, not measured with calipers.\n"
         "Source tags: [D] datasheet, [V] vendor listing, [S] standard, [E] estimate.", 0.022, 0.287)


def title_block():
    """The A3 ISO format links TITLE to the model's Description ($PRPSHEET), which the assembly
    does not have, and SCALE to the sheet scale, which no view uses. Relink them on this sheet."""
    relink = {'$PRPSHEET:"Description"': '$PRP:"Title"\n$PRP:"SW-Sheet Name"',
              'SCALE:$PRP:"SW-Sheet Scale"': "SCALE: AS SHOWN"}
    drw.EditTemplate
    notes = {n.PropertyLinkedText: n for n in drw.GetFirstView.GetNotes or []}   # the first view is the sheet itself
    for link in list(relink):
        if link in notes:
            notes[link].PropertyLinkedText = relink.pop(link)
    # The format's 8 mm centred title wraps out of its box: 3.5 mm, left-aligned 6 mm right of "TITLE:".
    a = notes['$PRPSHEET:"Description"'].GetAnnotation
    tf = a.GetTextFormat(0)
    tf.CharHeight = 0.0035
    a.SetTextFormat(0, False, tf)
    notes['$PRPSHEET:"Description"'].SetTextJustification(1)  # 1 = left
    x_m, y_m, _ = notes["TITLE:"].GetAnnotation.GetPosition
    a.SetPosition2(x_m + 0.006, y_m - 0.004, 0)
    drw.EditSheet
    assert not relink, f"title-block fields not found: {list(relink)}"


def view(model, named, x_m, y_m, scale, label=None, hide=()):
    """Standard view of a model at a fixed scale; hide = component name prefixes to hide."""
    v = drw.CreateDrawViewFromModelView3(str(SWD / model), named, x_m, y_m, 0)
    assert v is not None, f"{named} view of {model} failed"
    if hide:
        for dc in v.RootDrawingComponent.GetChildren:
            if short(dc.Name) in hide:
                dc.Visible = False
    v.UseSheetScale = False
    v.ScaleDecimal = scale
    v.Position = doubles([x_m, y_m])
    drw.EditRebuild3
    if label:
        x0, y0, x1, _ = v.GetOutline
        ratio = f"{round(scale)}:1" if scale >= 1 else f"1:{round(1 / scale)}"
        note(f"{label}  {ratio}", (x0 + x1) / 2 - 0.012, y0 - 0.012)   # below lvl-1 dimensions
    return v


def note(text, x_m, y_m):
    n = drw.InsertNote(text)
    assert n is not None, f"note failed: {text[:30]}"
    n.GetAnnotation.SetPosition2(x_m, y_m, 0)
    drw.ClearSelection2(True)
    return n


def short(name):
    """'breathing_trainer-1/desk-1' -> 'desk'."""
    return name.split("/")[-1].rsplit("-", 1)[0]


def component(v, name):
    return next(dc.Component for dc in v.RootDrawingComponent.GetChildren if short(dc.Name) == name)


CACHE = {}


def lines(v, comp=None):
    """Visible straight axis-aligned edges of a view (or of one assembly component in it)
    as (entity, start_mm, end_mm). Cached: each edge costs a COM round trip (about 15 ms)."""
    key = (v.Name, comp)
    if key in CACHE:
        return CACHE[key]
    out = CACHE[key] = []
    for e in v.GetVisibleEntities2(component(v, comp) if comp else NOTHING, 1) or []:   # 1 = edges
        c = e.GetCurveParams3
        if c.CurveType != 3001:                                # 3001 = line
            continue
        a, b = [p / MM for p in c.StartPoint], [p / MM for p in c.EndPoint]
        if sum(abs(q - p) > 1e-3 for p, q in zip(a, b)) == 1:
            out.append((e, a, b))
    return out


def edge(v, along, length, pick=None, comp=None, **at):
    """Edge running along axis `along` with this length (mm). at: midpoint coordinate
    on other axes, e.g. x=12.3. pick=("x", max): of the matches, the one with the largest x."""
    k = AX[along]
    hits = [h for h in lines(v, comp) if abs(abs(h[2][k] - h[1][k]) - length) < 0.02
            and abs(h[2][k] - h[1][k]) > 1e-3
            and all(abs((h[1][AX[n]] + h[2][AX[n]]) / 2 - val) < 0.05 for n, val in at.items())]
    assert hits, f"no edge along {along}, {length} mm, at {at}"
    if pick:
        n, f = pick
        return f(hits, key=lambda h: h[1][AX[n]])
    return hits[0]


def to_sheet(v, p_mm):
    """Model point (mm) to sheet (m). ArrayData = 3x3 rotation (row vectors), translation, scale."""
    a = v.ModelToViewTransform.ArrayData
    p = [c * MM for c in p_mm]
    return [sum(p[i] * a[3 * i + j] for i in range(3)) * a[12] + a[9 + j] for j in range(2)]


def dim(v, edges, tag, side="top", lvl=1):
    """Length of one edge, or distance between two parallel edges, with a source tag.
    The text goes outside the view outline on `side`, lvl x 8 mm out."""
    drw.ClearSelection2(True)
    for i, h in enumerate(edges):
        assert v.SelectEntity(h[0], i > 0)
    mid = [sum(p[k] for h in edges for p in h[1:]) / (2 * len(edges)) for k in range(3)]
    mx, my = to_sheet(v, mid)
    x0, y0, x1, y1 = v.GetOutline
    off = 0.008 * lvl
    x, y = {"top": (mx, y1 + off), "bottom": (mx, y0 - off),
            "left": (x0 - off, my), "right": (x1 + off, my)}[side]
    dd = drw.AddDimension2(x, y, 0)
    assert dd is not None, f"dimension failed ({tag})"
    val = dd.GetDimension2(0).SystemValue / MM
    dec = next(d for d in (0, 1, 2) if abs(val * 10 ** d - round(val * 10 ** d)) < 0.02)
    dd.SetPrecision3(dec, -1, -1, -1)
    dd.SetText(2, f" [{tag}]")                                 # 2 = suffix
    drw.ClearSelection2(True)
    print(f"  {val:.2f} [{tag}]")
    return val


def table(rows, x_m, y_m, widths_mm):
    """General table, top-left corner at (x, y). rows[0] is the header."""
    t = drw.Extension.InsertGeneralTableAnnotation(True, x_m, y_m, 1, "", len(rows), len(rows[0]))
    assert t is not None, "table failed"
    t.GetAnnotation.SetPosition2(x_m, y_m, 0)                 # the insert point is ignored
    tf = t.GetTextFormat
    tf.CharHeight = 0.0025                                     # 2.5 mm text (default is 5 mm)
    t.SetTextFormat(False, tf)
    put = t._oleobj_.GetIDsOfNames("Text")
    for r, row in enumerate(rows):
        for c, txt in enumerate(row):
            t._oleobj_.Invoke(put, 0, pythoncom.DISPATCH_PROPERTYPUT, 0, r, c, str(txt))
    for c, w in enumerate(widths_mm):
        t.SetColumnWidth(c, w * MM, 0)
    return t


def balloon(v, comp_prefix, item, dx_mm, dy_mm):
    """Numbered balloon with a leader to an edge of one component, offset on the sheet."""
    e, a, b = max(lines(v, comp_prefix), key=lambda h: sum(abs(q - p) for p, q in zip(h[1], h[2])))
    x, y = to_sheet(v, [(p + q) / 2 for p, q in zip(a, b)])
    drw.ClearSelection2(True)
    v.SelectEntity(e, False)                                   # a note inserted with an edge selected gets a leader to it
    n = note(str(item), x + dx_mm * MM, y + dy_mm * MM)
    n.SetBalloon(1, 0)                                         # 1 = circular


# ---------- sheet 1: assembly ----------
ASM = "breathing_trainer.SLDASM"
sheet(1, "Assembly")
vt = view(ASM, "*Top", 0.135, 0.185, 0.2, "TOP", hide=("desk", "torso"))
vf = view(ASM, "*Front", 0.135, 0.088, 0.2, "FRONT", hide=("desk", "torso"))
vi = view(ASM, "*Isometric", 0.32, 0.20, 1 / 8, "ISOMETRIC", hide=("desk", "torso"))
dim(vt, [edge(vt, "x", 165.1, comp="breadboard")], "S")
dim(vt, [edge(vt, "z", 54.6, pick=("x", max), comp="breadboard")], "S", "right")
dim(vt, [edge(vt, "z", 50, pick=("x", min), comp="belt_strap")], "V", "left")
for comp, item, dx, dy in [("esp32_devkit", 1, 15, 22), ("max30102", 2, -5, 25), ("gy6500", 3, -10, -25),
                           ("breadboard", 4, 25, -20), ("wiring", 5, 25, 20), ("belt_strap", 6, -30, 10)]:
    balloon(vi, comp, item, dx, dy)
table([["ITEM", "PART (AMAZON.CA)", "QTY", "ASIN"],
       [1, "ELEGOO ESP32 DevKit, USB-C, CP2102 (2-pack)", 1, "B0D8T7Z1P5"],
       [2, "MAX30102 pulse sensor, MH-ET LIVE (5-pack)", 1, "B0DZP6X86Y"],
       [3, "Robojax GY-6500 (MPU-6500) IMU", 1, "B0GX7VWZ34"],
       [4, "MMOBIEL 830-point breadboard (3-pack)", 2, "B09CH1DN7V"],
       [5, "RGBZONE dupont jumpers 20 cm (120 kit)", 12, "B08TWSV2DY"],
       [6, "Trilancer hook-and-loop strap 61 x 5 cm (4-pack)", 2, "B099RNRT7Z"],
       [7, "MG Chemicals 63/37 solder 0.8 mm (not shown)", 1, "B00425DZGK"]],
      0.235, 0.136, (10, 100, 10, 26))
note("Belt shown off the body, lying flat; layout and USB cable run are illustrative.\n"
     "Item 4: one shown; the build uses two side by side (bom.md).", 0.235, 0.075)

# ---------- sheet 2: breadboard layout ----------
LAY = ("desk", "torso", "wiring", "belt_strap", "gy6500")
sheet(2, "Breadboard layout")
vt = view(ASM, "*Top", 0.13, 0.19, 1.0, "TOP", hide=LAY)
vf = view(ASM, "*Front", 0.13, 0.085, 1.0, "FRONT", hide=LAY)
vi = view(ASM, "*Isometric", 0.33, 0.235, 0.75, "ISOMETRIC", hide=LAY)
x1a, z1a = hole(1, "a")
dim(vt, [edge(vt, "z", 1.0, x=x1a - 0.5, z=z1a, comp="breadboard"), edge(vt, "z", 1.0, x=x1a + P - 0.5, z=z1a, comp="breadboard")], "S", "top", 1)
x1j, z1j = hole(1, "j")
dim(vt, [edge(vt, "z", 1.0, x=x1j - 0.5, z=z1j, comp="breadboard"), edge(vt, "z", 1.0, x=hole(63, "j")[0] - 0.5, z=z1j, comp="breadboard")], "S", "bottom", 1)
dim(vt, [edge(vt, "x", 1.0, x=x1a, z=hole(1, "e")[1] - 0.5, comp="breadboard"), edge(vt, "x", 1.0, x=x1a, z=hole(1, "f")[1] - 0.5, comp="breadboard")], "S", "left", 1)
xb, zb = hole(59, "b")
dim(vt, [edge(vt, "x", 0.64, x=xb, z=zb - 0.32, comp="esp32_devkit"), edge(vt, "x", 0.64, x=xb, z=hole(59, "j")[1] - 0.32, comp="esp32_devkit")], "E", "right", 1)
note("PIN MAP (columns 1-63, rows a-j)\n"
     "ESP32 header pins: rows b and j, columns 45-59 (antenna end at 45).\n"
     "MAX30102 header: rows e and f, columns 30-33 = 3V3, SDA, SCL, GND.\n"
     "Jumpers in row a: ESP32 3V3 col 59 -> 30, D21/SDA col 49 -> 31,\n"
     "D22/SCL col 46 -> 32, GND col 58 -> 33. Belt leads: MAX30102 columns.\n"
     "Board direction and wire colours are ASSUMPTIONS (hardware/wiring.md).\n"
     "ESP32 row spacing 25.4 matches Espressif DevKitC; some clones use 22.86 [E].",
     0.235, 0.135)

# ---------- save and export ----------
drw.ForceRebuild3(False)
assert drw.SaveAs3(str(DRW), 0, 1) == 0, "drawing save failed"
OUT.mkdir(parents=True, exist_ok=True)
names = list(drw.GetSheetNames)
ex = sw.GetExportFileData(1)                    # 1 = PDF
ex.SetSheets(1, NOTHING)                        # 1 = all sheets
err, warn = byref(), byref()
assert drw.Extension.SaveAs(str(OUT / "breathing_trainer_drawings.pdf"), 0, 1, ex, err, warn), f"PDF failed {err.value}"
# "Print capture" renders images at paper size x DPI instead of the window size; these are
# SolidWorks system options, so the user's values are put back afterwards (as build_solidworks.py).
DPI = 200
INT_OPTS = {6: 1, 9: DPI, 10: 12}
DBL_OPTS = {9: 0.42, 8: 0.297}
saved = ({k: sw.GetUserPreferenceIntegerValue(k) for k in INT_OPTS},
         {k: sw.GetUserPreferenceDoubleValue(k) for k in DBL_OPTS})
try:
    for k, v in INT_OPTS.items():
        sw.SetUserPreferenceIntegerValue(k, v)
    for k, v in DBL_OPTS.items():
        sw.SetUserPreferenceDoubleValue(k, v)
    for i, s in enumerate(names, 1):
        drw.ActivateSheet(s)
        png = OUT / f"sheet{i}_{s.lower().replace(' ', '_')}.png"
        assert drw.SaveAs3(str(png), 0, 1) == 0, f"{png.name} failed"
finally:
    for k, v in saved[0].items():
        sw.SetUserPreferenceIntegerValue(k, v)
    for k, v in saved[1].items():
        sw.SetUserPreferenceDoubleValue(k, v)
print(f"DRAWINGS_OK {len(names)} sheets in {time.time() - T0:.0f} s")

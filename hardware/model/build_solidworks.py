r"""Build the breathing trainer hardware as a SolidWorks assembly.

Run from the repo root with SOLIDWORKS 2026 installed (about 8 minutes):
    .\.venv\Scripts\python.exe hardware\model\build_solidworks.py

Drives SolidWorks through its COM API (pywin32, dev-only, not an app dependency).
Every part is modelled in place in assembly coordinates, so the assembly needs no
mates: each component is fixed at the origin. Writes:
    hardware/model/solidworks/*.SLDPRT and breathing_trainer.SLDASM (not committed)
    hardware/model/breathing_trainer_hardware.step
    docs/figures/hardware_cad_{overview,breadboard,belt}.jpg
Dimensions are in mm, from the vendor boards and a standard 830-point breadboard;
they are nominal, not measured with calipers. Layout and wire colours follow the
photos of the built prototype (2026-12).

Frame used below: x to the right, y away from the person, z up, desk top at z = 0.
SolidWorks is Y-up, so a point (x, y, z) here is (x, z, -y) in SolidWorks.
"""
from pathlib import Path
import math
import time

import pythoncom
import win32api
import win32con
import win32gui
import win32com.client as wc
from win32com.client import VARIANT

HERE = Path(__file__).resolve().parent
OUT = HERE / "solidworks"
FIGS = HERE.parents[1] / "docs" / "figures"
MM = 0.001          # the SolidWorks API works in metres; every size below is in mm
P = 2.54            # breadboard pitch, mm
BB_TOP = 8.5        # breadboard top surface above the desk, mm

# Wire colours as photographed. Which colour carries which signal is an
# ASSUMPTION (not readable in the video); the schematic is hardware/wiring.md.
WIRE = {"3V3": (0.85, 0.08, 0.10), "GND": (0.55, 0.55, 0.55),
        "SDA": (0.05, 0.55, 0.30), "SCL": (0.95, 0.42, 0.05)}
WHITE, HOLE = (0.93, 0.93, 0.90), (0.10, 0.10, 0.10)
RED, BLUE = (0.80, 0.15, 0.15), (0.15, 0.35, 0.80)
PCB_BLK, PCB_BLUE = (0.05, 0.05, 0.06), (0.06, 0.20, 0.65)
HDR, HDR_Y = (0.03, 0.03, 0.03), (0.95, 0.78, 0.05)
GOLD, STEEL, CHIP = (0.90, 0.70, 0.30), (0.75, 0.75, 0.75), (0.06, 0.06, 0.06)
LED_R, GLASS, SILK = (1.0, 0.05, 0.05), (0.12, 0.12, 0.14), (0.92, 0.92, 0.92)
DESK, SHIRT, STRAP = (0.78, 0.76, 0.70), (0.45, 0.68, 0.88), (0.08, 0.08, 0.08)
USB_W, TAPE = (0.95, 0.95, 0.95), (0.25, 0.26, 0.28)

NOTHING = VARIANT(pythoncom.VT_DISPATCH, None)


def doubles(vals):
    return VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [float(v) for v in vals])


def sw_pt(x, y, z):
    """Point in this script's frame (mm) -> SolidWorks model space (m)."""
    return x * MM, z * MM, -y * MM


# ---------- SolidWorks helpers ----------
# Late-bound COM: methods that take no arguments are read like properties
# (doc.GetTitle, not doc.GetTitle()), which is how pywin32 resolves them.
sw = wc.Dispatch("SldWorks.Application")
sw.Visible = True
sw.CommandInProgress = True                     # tells SolidWorks a script is driving it (faster)
# The JPG views are the size of the SolidWorks window, so put it maximized on the
# second (left) monitor when there is one, the primary one otherwise.
_left = [m for m in win32api.EnumDisplayMonitors() if m[2][0] < 0]
if _left:
    _l, _t, _r, _b = win32api.GetMonitorInfo(_left[0][0])["Work"]
    _hwnd = sw.Frame.GetHWnd
    win32gui.ShowWindow(_hwnd, win32con.SW_RESTORE)
    win32gui.MoveWindow(_hwnd, _l, _t, _r - _l, _b - _t, True)
    win32gui.ShowWindow(_hwnd, win32con.SW_MAXIMIZE)
T0 = time.time()
PART_T, ASM_T = sw.GetUserPreferenceStringValue(8), sw.GetUserPreferenceStringValue(9)


class Part:
    """One SolidWorks part. Each call adds one feature; features stay separate bodies."""

    def __init__(self, name):
        self.path = OUT / f"{name}.SLDPRT"
        self.doc = sw.NewDocument(PART_T, 0, 0, 0)
        self.sm, self.fm, self.ext = self.doc.SketchManager, self.doc.FeatureManager, self.doc.Extension
        self.sm.AddToDB = True                  # no snapping to nearby geometry while sketching
        self.sm.DisplayWhenAdded = False        # don't redraw each sketch entity (much faster)
        self.doc.ActiveView.EnableGraphicsUpdate = False

    def _sketch(self, plane="Top Plane"):
        self.doc.ClearSelection2(True)
        self.ext.SelectByID2(plane, "PLANE", 0, 0, 0, False, 0, NOTHING, 0)
        self.sm.InsertSketch(True)

    def _extrude(self, z0, h, rgb):
        """Extrude the open sketch h mm up, starting z0 mm from its plane."""
        start = 3 if z0 else 0                  # 3 = start at an offset from the plane
        f = self.fm.FeatureExtrusion3(True, False, False, 0, 0, h * MM, 0, False, False, False, False,
                                      0, 0, False, False, False, False, False, True, True,
                                      start, abs(z0) * MM, z0 < 0)
        assert f is not None, f"extrude failed in {self.path.name}"
        return colour(f, rgb)

    def boxes(self, rgb, size, centres):
        """Axis-aligned boxes of one size; all centres must share one z."""
        if len(centres) > 64:       # sketch solve time grows faster than linearly: split big ones
            for i in range(0, len(centres), 64):
                f = self.boxes(rgb, size, centres[i:i + 64])
            return f
        sx, sy, sz = size
        self._sketch()
        for x, y, _ in centres:     # corner rectangles: CreateCenterRectangle fails below ~1 mm
            self.sm.CreateCornerRectangle((x - sx / 2) * MM, (y - sy / 2) * MM, 0,
                                          (x + sx / 2) * MM, (y + sy / 2) * MM, 0)
        return self._extrude(centres[0][2] - sz / 2, sz, rgb)

    def box(self, rgb, size, centre):
        return self.boxes(rgb, size, [centre])

    def cyl(self, rgb, r, h, centre):
        """Vertical cylinder."""
        x, y, z = centre
        self._sketch()
        self.sm.CreateCircleByRadius(x * MM, y * MM, 0, r * MM)
        return self._extrude(z - h / 2, h, rgb)

    def ring(self, rgb, centre, rx, ry, wall, h):
        """Vertical elliptical band (the belt strap)."""
        x, y, z = centre
        self._sketch()
        for d in (0, wall):
            self.sm.CreateEllipse(x * MM, y * MM, 0, (x + rx - d) * MM, y * MM, 0, x * MM, (y + ry - d) * MM, 0)
        return self._extrude(z - h / 2, h, rgb)

    def ellipsoid(self, rgb, centre, radii, base=100.0):
        """Revolve a sphere about the vertical, then scale it per axis about its centroid."""
        _, y, z = centre                        # on the Right Plane (x = 0): sketch (a, b) = (y, z)
        self._sketch("Right Plane")
        self.sm.CreateCenterLine(y * MM, (z - base - 10) * MM, 0, y * MM, (z + base + 10) * MM, 0)
        self.sm.CreateArc(y * MM, z * MM, 0, y * MM, (z + base) * MM, 0, y * MM, (z - base) * MM, 0, 1)
        self.sm.CreateLine(y * MM, (z - base) * MM, 0, y * MM, (z + base) * MM, 0)
        f = self.fm.FeatureRevolve2(True, True, False, False, False, False, 0, 0, 2 * math.pi, 0,
                                    False, False, 0, 0, 0, 0, 0, True, True, True)
        assert f is not None, "revolve failed"
        self.doc.ClearSelection2(True)
        self.doc.GetBodies2(0, False)[0].Select2(False, None)
        rx, ry, rz = (r / base for r in radii)  # SolidWorks axes are (x, z, y) here
        colour(self.fm.InsertScale(0, False, rx, rz, ry), rgb)
        return colour(f, rgb)

    def _sweep(self, rgb, d):
        self.sm.Insert3DSketch(True)
        self.doc.ClearSelection2(True)
        self.doc.FeatureByPositionReverse(0).Select2(False, 4)   # mark 4 = sweep path
        f = self.fm.InsertProtrusionSwept4(False, False, 0, False, False, 0, 0, False, 0, 0, 0, 0,
                                           False, True, True, 0, True, True, d * MM, 0)
        assert f is not None, f"sweep failed in {self.path.name}"
        return colour(f, rgb)

    def wire(self, rgb, pts, d=1.3):
        """Round wire of diameter d mm along a spline through pts."""
        self.doc.ClearSelection2(True)
        self.sm.Insert3DSketch(True)
        self.sm.CreateSpline2(doubles(c for p in pts for c in sw_pt(*p)), True)
        return self._sweep(rgb, d)

    def rod(self, rgb, a, b, d):
        """Straight round rod from a to b."""
        self.doc.ClearSelection2(True)
        self.sm.Insert3DSketch(True)
        self.sm.CreateLine(*sw_pt(*a), *sw_pt(*b))
        return self._sweep(rgb, d)

    def save(self):
        self.doc.ActiveView.EnableGraphicsUpdate = True
        self.doc.ForceRebuild3(False)
        err = self.doc.SaveAs3(str(self.path), 0, 1)   # 1 = silent
        assert err == 0, f"save failed ({err}): {self.path}"
        print(f"{self.path.name}: {time.time() - T0:.0f} s", flush=True)
        return self.path


def colour(feature, rgb):
    # ambient, diffuse, specular, shininess, transparency, emission
    feature.SetMaterialPropertyValues2(doubles([*rgb, 1, 1, 0.3, 0.3, 0, 0]), 2, None)
    return feature


def hole(col, row):
    """Breadboard hole centre (x, y) in mm. Columns 1-63, rows 'a'-'j'."""
    ry = {"a": 5.5, "b": 4.5, "c": 3.5, "d": 2.5, "e": 1.5,
          "f": -1.5, "g": -2.5, "h": -3.5, "i": -4.5, "j": -5.5}[row]
    return ((col - 32) * P, ry * P)


# ---------- build ----------
OUT.mkdir(exist_ok=True)
ASM = OUT / "breathing_trainer.SLDASM"
for f in [ASM, *OUT.glob("*.SLDPRT")]:          # a previous run's files may still be open
    sw.CloseDoc(str(f))
parts = {}

# Desk, and the person (light-blue shirt) at the front edge.
d = Part("desk")
d.box(DESK, (1200, 700, 30), (0, 50, -15))
parts["desk"] = d.save()
T_C, T_R = (0, -540, -150), (170, 120, 300)    # torso ellipsoid centre and radii, mm
t = Part("torso")
t.ellipsoid(SHIRT, T_C, T_R)
parts["torso"] = t.save()

# Breadboard (830 points, 165 x 55 x 8.5 mm). Holes are thin dark squares on the top.
bb = Part("breadboard")
bb.box(WHITE, (165.1, 54.6, BB_TOP), (0, 0, BB_TOP / 2))
bb.box(HOLE, (160, 2.2, 0.1), (0, 0, BB_TOP + 0.05))                 # centre channel
term = [hole(c, r) for c in range(1, 64) for r in "abcdefghij"]
rails = [((g * 6 + k - 30) * P + 1.5 * P, y) for g in range(10) for k in range(5)
         for y in (8.9 * P, 9.9 * P, -8.9 * P, -9.9 * P)]
bb.boxes(HOLE, (1.0, 1.0, 0.05), [(x, y, BB_TOP + 0.025) for x, y in term + rails])
for y, c in ((10.55 * P, RED), (8.25 * P, BLUE), (-8.25 * P, RED), (-10.55 * P, BLUE)):
    bb.box(c, (150, 0.5, 0.05), (0, y, BB_TOP + 0.025))
parts["breadboard"] = bb.save()

# ESP32 DevKit (ELEGOO, 30-pin, USB-C), pins in rows b and j.
# Top header (row b), antenna end at column 45, USB end at column 59. The board's
# direction is an ASSUMPTION (not readable in the video).
ESP_TOP = ["D23", "D22", "TX0", "RX0", "D21", "D19", "D18", "D5", "TX2", "RX2", "D4", "D2", "D15", "GND", "3V3"]
COL = {n: 45 + i for i, n in enumerate(ESP_TOP)}
e = Part("esp32_devkit")
pcb_z = BB_TOP + 2.5                                                # plastic header spacer
xc, yc = hole(52, "b")[0] - 1.5, (hole(52, "b")[1] + hole(52, "j")[1]) / 2
e.box(PCB_BLK, (51.5, 28.3, 1.6), (xc, yc, pcb_z + 0.8))
for row in "bj":
    e.box(HDR, (15 * P, 2.5, 2.5), (hole(52, row)[0], hole(45, row)[1], BB_TOP + 1.25))
e.boxes(GOLD, (0.64, 0.64, 2.0), [(*hole(c, r), pcb_z + 2.6) for c in range(45, 60) for r in "bj"])
# WROOM-32 module: 18 x 25.5 mm, shield 16 x 17.6 x 3 mm, antenna past the shield.
mx = xc - 25.75 + 12.75 - 3.0
e.box(PCB_BLK, (25.5, 18, 0.8), (mx, yc, pcb_z + 2.0))
e.box(STEEL, (17.6, 16, 2.6), (mx + 3.5, yc, pcb_z + 3.7))
e.boxes(GOLD, (0.4, 6, 0.05), [(mx - 8.5 + i * 0.9, yc, pcb_z + 2.43) for i in range(5)])  # antenna trace
e.box(STEEL, (7.5, 9.0, 3.2), (xc + 23.0, yc, pcb_z + 3.2))         # USB-C receptacle
e.box(CHIP, (5, 5, 1.0), (xc + 11, yc + 5, pcb_z + 2.1))            # CP2102
e.box(CHIP, (6.5, 3.5, 1.6), (xc + 11, yc - 6, pcb_z + 2.4))        # AMS1117 regulator
e.boxes(STEEL, (4, 3.5, 1.2), [(xc + 19, yc + dy, pcb_z + 2.2) for dy in (-9, 9)])  # EN / BOOT
for dy in (-9, 9):
    e.cyl(HDR, 0.9, 0.8, (xc + 19, yc + dy, pcb_z + 3.2))
e.box(LED_R, (1.6, 0.8, 0.6), (xc + 15, yc + 1, pcb_z + 1.9))
parts["esp32"] = e.save()

# MAX30102 (MH-ET LIVE): straddles the channel, headers in rows e and f, so no two
# pins share a row. On the real board it sits in the top half.
# Seen from the sensor side, row e reads VIN SDA SCL GND at columns 30-33.
MAX_TOP = {"3V3": 30, "SDA": 31, "SCL": 32, "GND": 33}
m = Part("max30102")
mxc = (hole(30, "e")[0] + hole(33, "e")[0]) / 2
mz = BB_TOP + 2.5
m.box(PCB_BLK, (20.3, 15.2, 1.6), (mxc, 0, mz + 0.8))
for row in "ef":
    m.box(HDR_Y, (4 * P, 2.5, 2.5), (mxc, hole(30, row)[1], BB_TOP + 1.25))
m.box(GLASS, (5.6, 3.3, 1.3), (mxc, 0, mz + 2.25))                  # sensor window
m.box(LED_R, (0.8, 0.8, 0.1), (mxc - 1.3, 0, mz + 2.95))
m.box(SILK, (1.4, 1.4, 0.1), (mxc + 1.2, 0, mz + 2.95))             # photodiode
parts["max30102"] = m.save()

# GY-6500 on the belly under the elastic strap.
GY_Z = -30                                       # belt height, mm (desk top = 0)
k = math.sqrt(1 - ((GY_Z - T_C[2]) / T_R[2]) ** 2)   # ellipsoid radius factor there
belly_y = T_C[1] + T_R[1] * k                    # front of the belly at belt height
gx, gy, gz = 0, belly_y + 1.0, GY_Z              # board centre on the belly
g = Part("gy6500")
g.box(PCB_BLUE, (25.5, 1.6, 15.5), (gx, gy, gz))
g.box(CHIP, (3, 0.9, 3), (gx + 2, gy + 1.25, gz))                   # MPU-6500, 3 x 3 mm QFN
g.box(SILK, (6, 0.1, 0.8), (gx - 6, gy + 0.85, gz - 4))             # printed axis arrow
g.box(HDR, (10 * P, 2.5, 2.5), (gx, gy + 2.05, gz + 6.2))
g.boxes(GOLD, (0.64, 6, 0.64), [(gx + (i - 4.5) * P, gy + 6.0, gz + 6.2) for i in range(10)])
g.box(HDR, (4 * P, 14, 2.6), (gx - 3 * P, gy + 12, gz + 6.2))       # 4-way female housing
parts["gy6500"] = g.save()
s = Part("belt_strap")
s.ring(STRAP, (0, T_C[1], gz - 4), T_R[0] * k + 5.5, T_R[1] * k + 5, 1.5, 50)
parts["strap"] = s.save()

# Wires: ESP32 -> MAX30102 jumpers, belt leads, USB cable.
w = Part("wiring")
ends = []


def jumper_end(x, y):
    ends.append((x, y))


esp_to_max = {"3V3": "a", "SDA": "b", "SCL": "c", "GND": "d"}
top = BB_TOP + 14
for i, (sig, row) in enumerate(esp_to_max.items()):
    a, b = hole(COL[{"SDA": "D21", "SCL": "D22"}.get(sig, sig)], "a"), hole(MAX_TOP[sig], row)
    jumper_end(*a)
    jumper_end(*b)
    lift = 14 + 4 * i
    w.wire(WIRE[sig], [(a[0], a[1], top), (a[0], a[1] + 6, top + lift * 0.7),
                       ((a[0] + b[0]) / 2, a[1] + 14 + lift / 6, top + lift),
                       (b[0], b[1] + 6, top + lift * 0.7), (b[0], b[1], top)])

# Belt leads to the MAX30102 columns (rows not used by the jumpers). The taped
# sleeves mark the chained-jumper joints seen in the photos.
belt_row = {"3V3": "c", "SDA": "d", "SCL": "a", "GND": "b"}
for i, sig in enumerate(["3V3", "GND", "SCL", "SDA"]):
    sx = gx + (i - 4.5) * P
    b = hole(MAX_TOP[sig], belt_row[sig])
    jumper_end(*b)
    off = (i - 1.5) * 6
    pts = [(sx, gy + 19, gz + 6.2), (sx + 10, belly_y + 40, gz + 45), (40 + off, -290, 14),
           (70 + off, -200, 2), (60 + off, -110, 2), (b[0] + off, -40, 2),
           (b[0], b[1] - 12, BB_TOP + 28), (b[0], b[1], top)]
    w.wire(WIRE[sig], pts)
    for j in (3, 4):                                         # tape over each joint
        (ax, ay, az), (bx, by, bz) = pts[j - 1], pts[j + 1]
        n = math.dist((ax, ay, az), (bx, by, bz))
        u = ((bx - ax) / n * 12, (by - ay) / n * 12, (bz - az) / n * 12)
        c = pts[j]
        w.rod(TAPE, (c[0] - u[0], c[1] - u[1], c[2] - u[2]), (c[0] + u[0], c[1] + u[1], c[2] + u[2]), 2.6)

w.boxes(HDR, (2.5, 2.5, 14), [(x, y, BB_TOP + 7) for x, y in ends])          # DuPont housings
w.boxes(STEEL, (0.6, 0.6, 2), [(x, y, BB_TOP + 15) for x, y in ends])

# USB-C cable from the ESP32 to the laptop (off to the right).
ux = xc + 23.0 + 3.75
w.box(STEEL, (6, 8.2, 2.4), (ux + 3, yc, pcb_z + 3.2))
w.box(USB_W, (16, 11, 6), (ux + 14, yc, pcb_z + 3.2))
w.wire(USB_W, [(ux + 22, yc, pcb_z + 3.2), (ux + 60, yc + 5, 4),
               (230, 60, 3.5), (330, 180, 3.5), (420, 330, 3.5)], d=3.6)
parts["wiring"] = w.save()

# ---------- assembly ----------
asm = sw.NewDocument(ASM_T, 0, 0, 0)
comps = {}
for name, path in parts.items():
    # AddComponent5 puts the part's bounding-box centre at (x, y, z); passing the
    # centre it has in its own file leaves it exactly where it was modelled.
    boxes = [b.GetBodyBox() for b in sw.GetOpenDocumentByName(str(path)).GetBodies2(0, False)]
    ctr = [(min(b[i] for b in boxes) + max(b[i + 3] for b in boxes)) / 2 for i in range(3)]
    comp = asm.AddComponent5(str(path), 0, "", False, "", *ctr)
    assert comp is not None, f"could not add {path.name}"
    comps[name] = comp
asm.ClearSelection2(True)
for comp in comps.values():
    comp.Select4(True, NOTHING, False)
asm.FixComponent                                # no mates: every part is fixed where it was modelled
asm.ClearSelection2(True)
asm.ForceRebuild3(False)
assert asm.SaveAs3(str(ASM), 0, 1) == 0, "assembly save failed"
assert asm.SaveAs3(str(HERE / "breathing_trainer_hardware.step"), 0, 1) == 0, "STEP export failed"
for path in parts.values():
    sw.CloseDoc(str(path))

# ---------- views for the README ----------
view = asm.ActiveView


def shot(name, zoom_to, hide=(), rotate=None, zoom_factor=None):
    """Save the isometric (or rotated back) view zoomed onto some components."""
    for c in comps.values():
        c.Visible = 1
    for h in hide:
        comps[h].Visible = 0
    asm.ShowNamedView2("*Back" if rotate else "*Isometric", -1)
    if rotate:
        view.RotateAboutCenter(*rotate)                     # radians about screen x, y
    asm.ClearSelection2(True)
    for c in zoom_to:
        comps[c].Select4(True, NOTHING, False)
    asm.ViewZoomToSelection()
    if zoom_factor:
        view.ZoomByFactor(zoom_factor)
    asm.ClearSelection2(True)
    assert asm.SaveAs3(str(FIGS / f"hardware_cad_{name}.jpg"), 0, 1) == 0, f"{name} view failed"


shot("overview", ["torso", "breadboard", "esp32"])
shot("breadboard", ["breadboard"])
shot("belt", ["gy6500"], hide=["desk", "strap"], rotate=(0.35, 0.45), zoom_factor=0.4)
for c in comps.values():
    c.Visible = 1
asm.ShowNamedView2("*Isometric", -1)
asm.ViewZoomtofit2()
sw.CommandInProgress = False
print(f"MODEL_OK in {time.time() - T0:.0f} s")

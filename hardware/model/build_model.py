"""Build a 3D model of the breathing trainer hardware in Blender.

Run headless from the repo root (Blender 4.2+):
    blender -b --factory-startup --python hardware/model/build_model.py

Writes hardware/model/breathing_trainer_hardware.blend and .glb, and three
renders in docs/figures/. Dimensions are in mm, taken from the vendor boards
and a standard 830-point breadboard; they are nominal, not measured with calipers.
Layout and wire colours follow the photos of the built prototype (2026-12).
"""
from pathlib import Path
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
FIGS = HERE.parents[1] / "docs" / "figures"
MM = 0.001          # Blender works in metres; every size below is in mm
P = 2.54            # breadboard pitch, mm
BB_TOP = 8.5        # breadboard top surface above the desk, mm

# Wire colours as photographed. Which colour carries which signal is an
# ASSUMPTION (not readable in the video); the schematic is hardware/wiring.md.
WIRE = {"3V3": (0.85, 0.08, 0.10), "GND": (0.55, 0.55, 0.55),
        "SDA": (0.05, 0.55, 0.30), "SCL": (0.95, 0.42, 0.05)}


# ---------- helpers ----------
def mat(name, rgb, rough=0.5, metal=0.0, emit=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    if hasattr(m, "use_nodes") and not m.use_nodes:
        m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = (*rgb, 1)
    return m


def collection(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


class Part:
    """Collects boxes and cylinders per material into one mesh object each."""

    def __init__(self, name, coll):
        self.name, self.coll, self.bms = name, coll, {}

    def _bm(self, m):
        return self.bms.setdefault(m.name, (bmesh.new(), m))[0]

    def box(self, m, size, loc, rot=None):
        mx = Matrix.LocRotScale(Vector(loc) * MM, rot, Vector(size) * MM)
        bmesh.ops.create_cube(self._bm(m), size=1, matrix=mx)

    def cyl(self, m, r, h, loc, rot=None, seg=24):
        mx = Matrix.LocRotScale(Vector(loc) * MM, rot, (1, 1, 1))
        bmesh.ops.create_cone(self._bm(m), cap_ends=True, segments=seg,
                              radius1=r * MM, radius2=r * MM, depth=h * MM, matrix=mx)

    def quads(self, m, size, centres, z):
        bm, s = self._bm(m), size * MM / 2
        for x, y in centres:
            vs = [bm.verts.new(((x * MM) + dx, (y * MM) + dy, z * MM))
                  for dx, dy in ((-s, -s), (s, -s), (s, s), (-s, s))]
            bm.faces.new(vs)

    def build(self, bevel=0.0):
        objs = []
        for mname, (bm, m) in self.bms.items():
            me = bpy.data.meshes.new(f"{self.name}_{mname}")
            bm.to_mesh(me)
            bm.free()
            ob = bpy.data.objects.new(f"{self.name}_{mname}", me)
            ob.data.materials.append(m)
            self.coll.objects.link(ob)
            if bevel and len(me.polygons) < 400:
                mod = ob.modifiers.new("bevel", "BEVEL")
                mod.width, mod.segments = bevel * MM, 2
            objs.append(ob)
        return objs


def wire(coll, name, pts_mm, rgb, r=0.65):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", r * MM, 3
    cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts_mm) - 1)
    for bp, p in zip(sp.bezier_points, pts_mm):
        bp.co = Vector(p) * MM
        bp.handle_left_type = bp.handle_right_type = "AUTO"
    for bp in sp.bezier_points:            # lying on the desk: keep the tangent flat,
        if bp.co.z <= 3 * MM:              # or the auto handles dip into the desk
            bp.handle_left_type = bp.handle_right_type = "ALIGNED"
            bp.handle_left.z = bp.handle_right.z = bp.co.z
    ob = bpy.data.objects.new(name, cu)
    ob.data.materials.append(mat(f"wire_{name}", rgb, 0.45))
    coll.objects.link(ob)
    return ob


def label(coll, text, loc_mm, size_mm):
    cu = bpy.data.curves.new(text, "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y = text, size_mm * MM, "CENTER", "CENTER"
    ob = bpy.data.objects.new(f"label_{text[:20]}", cu)
    ob.location = Vector(loc_mm) * MM
    ob.data.materials.append(mat("label", (0.04, 0.05, 0.05), 0.9))
    coll.objects.link(ob)
    return ob


def hole(col, row):
    """Breadboard hole centre (x, y) in mm. Columns 1-63, rows 'a'-'j'."""
    ry = {"a": 5.5, "b": 4.5, "c": 3.5, "d": 2.5, "e": 1.5,
          "f": -1.5, "g": -2.5, "h": -3.5, "i": -4.5, "j": -5.5}[row]
    return ((col - 32) * P, ry * P)


# ---------- scene ----------
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)
C_DESK, C_BB, C_ESP, C_MAX = (collection(n) for n in ("Desk", "Breadboard", "ESP32", "MAX30102"))
C_BELT, C_WIRES, C_LAB = (collection(n) for n in ("Belt_GY6500", "Wires", "Labels"))

WHITE = mat("bb_plastic", (0.93, 0.93, 0.90), 0.35)
HOLE = mat("bb_hole", (0.10, 0.10, 0.10), 0.9)
RED, BLUE = mat("rail_red", (0.80, 0.15, 0.15), 0.5), mat("rail_blue", (0.15, 0.35, 0.80), 0.5)
PCB_BLK = mat("pcb_black", (0.03, 0.03, 0.035), 0.4)
PCB_BLUE = mat("pcb_blue", (0.06, 0.20, 0.65), 0.35)
HDR = mat("header_black", (0.02, 0.02, 0.02), 0.6)
HDR_Y = mat("header_yellow", (0.95, 0.78, 0.05), 0.5)
GOLD = mat("pin_gold", (0.90, 0.70, 0.30), 0.25, 1.0)
STEEL = mat("steel", (0.75, 0.75, 0.75), 0.25, 1.0)
CHIP = mat("chip", (0.05, 0.05, 0.05), 0.5)
LED_R = mat("led_red", (1.0, 0.05, 0.05), 0.3, emit=6.0)
GLASS = mat("sensor_glass", (0.10, 0.10, 0.12), 0.05)
SILK = mat("silk_white", (0.92, 0.92, 0.92), 0.6)
DESK = mat("desk", (0.78, 0.76, 0.70), 0.7)
SHIRT = mat("shirt", (0.45, 0.68, 0.88), 0.9)
STRAP = mat("strap", (0.03, 0.03, 0.03), 0.95)
USB_W = mat("usb_white", (0.95, 0.95, 0.95), 0.4)
TAPE = mat("tape", (0.25, 0.26, 0.28), 0.5)

# Desk, mouse pad and the person (light-blue shirt) at the front edge.
d = Part("desk", C_DESK)
d.box(DESK, (1200, 700, 30), (0, 50, -15))
d.build()
# Torso: an ellipsoid, 340 x 240 x 600 mm, sitting back from the desk edge.
T_C, T_R = Vector((0, -540, -150)), Vector((170, 120, 300))
bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=1)
t_ob = bpy.context.object
for c in t_ob.users_collection:
    c.objects.unlink(t_ob)
C_DESK.objects.link(t_ob)
t_ob.name, t_ob.scale, t_ob.location = "torso", T_R * MM, T_C * MM
t_ob.data.materials.append(SHIRT)
bpy.ops.object.shade_smooth()

# ---------- breadboard (830 points, 165 x 55 x 8.5 mm) ----------
bb = Part("breadboard", C_BB)
bb.box(WHITE, (165.1, 54.6, BB_TOP), (0, 0, BB_TOP / 2))
bb.box(HOLE, (160, 2.2, 0.4), (0, 0, BB_TOP - 0.1))                # centre channel
term = [hole(c, r) for c in range(1, 64) for r in "abcdefghij"]
rails = [((g * 6 + k - 30) * P + 1.5 * P, y) for g in range(10) for k in range(5)
         for y in (8.9 * P, 9.9 * P, -8.9 * P, -9.9 * P)]
bb.quads(HOLE, 1.0, term + rails, BB_TOP + 0.02)
for y, m in ((10.55 * P, RED), (8.25 * P, BLUE), (-8.25 * P, RED), (-10.55 * P, BLUE)):
    bb.box(m, (150, 0.5, 0.05), (0, y, BB_TOP + 0.03))
bb.build(bevel=0.8)

# ---------- ESP32 DevKit (ELEGOO, 30-pin, USB-C), pins in rows b and j ----------
# Top header (row b), antenna end at column 45, USB end at column 59.
ESP_TOP = ["D23", "D22", "TX0", "RX0", "D21", "D19", "D18", "D5", "TX2", "RX2", "D4", "D2", "D15", "GND", "3V3"]
COL = {n: 45 + i for i, n in enumerate(ESP_TOP)}
e = Part("esp32", C_ESP)
pcb_z = BB_TOP + 2.5                                                # plastic header spacer
xc, yc = (hole(52, "b")[0] - 1.5, (hole(52, "b")[1] + hole(52, "j")[1]) / 2)
e.box(PCB_BLK, (51.5, 28.3, 1.6), (xc, yc, pcb_z + 0.8))
for row in "bj":
    x0 = hole(45, row)
    e.box(HDR, (15 * P, 2.5, 2.5), (hole(52, row)[0], x0[1], BB_TOP + 1.25))
    for c in range(45, 60):
        x, y = hole(c, row)
        e.box(GOLD, (0.64, 0.64, 2.0), (x, y, pcb_z + 2.0))
# WROOM-32 module: 18 x 25.5 mm, shield 16 x 17.6 x 3 mm, antenna past the shield.
mx = xc - 25.75 + 12.75 - 3.0
e.box(PCB_BLK, (25.5, 18, 0.8), (mx, yc, pcb_z + 2.0))
e.box(STEEL, (17.6, 16, 2.6), (mx + 3.5, yc, pcb_z + 3.7))
for i in range(5):                                                  # antenna trace
    e.box(GOLD, (0.4, 12 - i * 1.5, 0.05), (mx - 8.5 + i * 0.9, yc, pcb_z + 2.43))
e.box(STEEL, (7.5, 9.0, 3.2), (xc + 23.0, yc, pcb_z + 3.2))         # USB-C receptacle
e.box(CHIP, (5, 5, 1.0), (xc + 11, yc + 5, pcb_z + 2.1))            # CP2102
e.box(CHIP, (6.5, 3.5, 1.6), (xc + 11, yc - 6, pcb_z + 2.4))        # AMS1117 regulator
for dy in (-9, 9):                                                  # EN / BOOT buttons
    e.box(STEEL, (4, 3.5, 1.2), (xc + 19, yc + dy, pcb_z + 2.2))
    e.cyl(HDR, 0.9, 0.8, (xc + 19, yc + dy, pcb_z + 3.1))
e.box(LED_R, (1.6, 0.8, 0.6), (xc + 15, yc + 1, pcb_z + 1.9))
e.build(bevel=0.3)

# ---------- MAX30102 (MH-ET LIVE): straddles the channel, headers in rows e and f ----------
# Seen from the sensor side, row e reads VIN SDA SCL GND at columns 30-33.
MAX_TOP = {"3V3": 30, "SDA": 31, "SCL": 32, "GND": 33}
m = Part("max30102", C_MAX)
mxc = (hole(30, "e")[0] + hole(33, "e")[0]) / 2
mz = BB_TOP + 2.5
m.box(PCB_BLK, (20.3, 15.2, 1.6), (mxc, 0, mz + 0.8))
for row in "ef":
    m.box(HDR_Y, (4 * P, 2.5, 2.5), (mxc, hole(30, row)[1], BB_TOP + 1.25))
m.box(GLASS, (5.6, 3.3, 1.3), (mxc, 0, mz + 2.25))                  # sensor window
m.box(LED_R, (0.8, 0.8, 0.1), (mxc - 1.3, 0, mz + 2.92))
m.box(SILK, (1.4, 1.4, 0.1), (mxc + 1.2, 0, mz + 2.92))             # photodiode
for dx in (-8, 8):
    m.box(HDR, (1.0, 9.0, 0.05), (mxc + dx, 0, mz + 1.62))          # board slots
m.build(bevel=0.3)

# ---------- jumpers: ESP32 (row a) -> MAX30102 columns ----------
def jumper_end(part, x, y):
    part.box(HDR, (2.5, 2.5, 14), (x, y, BB_TOP + 7))
    part.box(STEEL, (0.6, 0.6, 2), (x, y, BB_TOP + 15))


jp = Part("jumper_housings", C_WIRES)
esp_to_max = {"3V3": "a", "SDA": "b", "SCL": "c", "GND": "d"}
for sig, row in esp_to_max.items():
    s, t = hole(COL[{"SDA": "D21", "SCL": "D22"}.get(sig, sig)], "a"), hole(MAX_TOP[sig], row)
    jumper_end(jp, *s)
    jumper_end(jp, *t)
    lift = 14 + 4 * list(esp_to_max).index(sig)
    top = BB_TOP + 14
    wire(C_WIRES, f"jumper_{sig}", [(s[0], s[1], top), (s[0], s[1] + 6, top + lift * 0.7),
                                    ((s[0] + t[0]) / 2, s[1] + 14 + lift / 6, top + lift),
                                    (t[0], t[1] + 6, top + lift * 0.7), (t[0], t[1], top)],
         WIRE[sig])

# ---------- belt: GY-6500 under the elastic strap, leads to the breadboard ----------
GY_PINS = ["VCC", "GND", "SCL", "SDA", "EDA", "ECL", "AD0", "INT", "NCS", "FSYNC"]
GY_Z = -30                                 # belt height, mm (desk top = 0)
k = math.sqrt(1 - ((GY_Z - T_C.z) / T_R.z) ** 2)   # ellipsoid radius factor there
belly_y = T_C.y + T_R.y * k                # front of the belly at belt height
gy_c = Vector((0, belly_y + 1.0, GY_Z))    # board centre on the belly
g = Part("gy6500", C_BELT)
g.box(PCB_BLUE, (25.5, 1.6, 15.5), gy_c)
g.box(CHIP, (3, 0.9, 3), gy_c + Vector((2, 1.2, 0)))      # MPU-6500, 3 x 3 mm QFN
g.box(SILK, (6, 0.1, 0.8), gy_c + Vector((-6, 0.85, -4)))  # printed axis arrow
g.box(HDR, (10 * P, 2.5, 2.5), gy_c + Vector((0, 2.05, 6.2)))
for i in range(10):
    x = gy_c.x + (i - 4.5) * P
    g.box(GOLD, (0.64, 6, 0.64), (x, gy_c.y + 6.0, gy_c.z + 6.2))
g.box(HDR, (4 * P, 14, 2.6), (gy_c.x - 3 * P, gy_c.y + 12, gy_c.z + 6.2))   # 4-way F housing
g.build(bevel=0.2)
st = Part("strap", C_BELT)
st.cyl(STRAP, 1, 1, (0, 0, 0), seg=64)
(strap,) = st.build()
strap.scale = (T_R.x * k + 4, T_R.y * k + 3.5, 50)
strap.location = Vector((0, T_C.y, gy_c.z - 4)) * MM

# Leads from the belt to the MAX30102 columns (rows not used by the jumpers).
# The taped sleeves mark the chained-jumper joints seen in the photos.
belt_row = {"3V3": "c", "SDA": "d", "SCL": "a", "GND": "b"}
tp = Part("lead_parts", C_WIRES)
for i, sig in enumerate(["3V3", "GND", "SCL", "SDA"]):
    sx = gy_c.x + (i - 4.5) * P
    start = (sx, gy_c.y + 19, gy_c.z + 6.2)
    t = hole(MAX_TOP[sig], belt_row[sig])
    jumper_end(tp, *t)
    off = (i - 1.5) * 6
    pts = [start, (sx + 10, belly_y + 40, gy_c.z + 45), (40 + off, -290, 14),
           (70 + off, -200, 2), (60 + off, -110, 2), (t[0] + off, -40, 2),
           (t[0], t[1] - 12, BB_TOP + 28), (t[0], t[1], BB_TOP + 14)]
    wire(C_WIRES, f"belt_lead_{sig}", pts, WIRE[sig])
    for j in (3, 4):                                         # tape over each joint
        a, b = Vector(pts[j - 1]), Vector(pts[j + 1])
        rot = (b - a).to_track_quat("Z", "Y").to_matrix()
        tp.cyl(TAPE, 1.3, 24, pts[j], rot, seg=12)
tp.build()

# USB-C cable from the ESP32 to the laptop (off to the right).
usb = Part("usb_plug", C_WIRES)
ux = xc + 23.0 + 3.75
usb.box(STEEL, (6, 8.2, 2.4), (ux + 3, yc, pcb_z + 3.2))
usb.box(USB_W, (16, 11, 6), (ux + 14, yc, pcb_z + 3.2))
usb.build(bevel=1.0)
wire(C_WIRES, "usb_cable", [(ux + 22, yc, pcb_z + 3.2), (ux + 60, yc + 5, 4),
                            (230, 60, 3.5), (330, 180, 3.5), (420, 330, 3.5)],
     (0.95, 0.95, 0.95), r=1.8)

# ---------- labels ----------
LAB = {
    "esp": label(C_LAB, "ESP32 DevKit\n(USB-C to laptop)", (xc + 5, yc - 47, 5), 4),
    "max": label(C_LAB, "MAX30102 pulse\nI2C 0x57", (mxc - 30, 45, 12), 5),
    "gy": label(C_LAB, "GY-6500 tilt sensor\nbelly strap, I2C 0x68", (0, belly_y + 20, 60), 12),
    "esp_o": label(C_LAB, "ESP32 + MAX30102\non the breadboard", (150, 40, 150), 11),
    "gy_c": label(C_LAB, "GY-6500 (MPU-6500), I2C 0x68\nstrap hidden for the view", (0, belly_y + 28, GY_Z - 16), 3.5),
}

# ---------- camera, lights, render ----------
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
sc.render.image_settings.file_format = "JPEG"   # ~0.2 MB per figure instead of ~1.7 MB PNG
sc.render.image_settings.quality = 90
sc.render.film_transparent = False
w = sc.world or bpy.data.worlds.new("World")
sc.world = w
if hasattr(w, "use_nodes") and not w.use_nodes:
    w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.85, 0.86, 0.88, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.45


def light(name, kind, loc, energy, rot=(0, 0, 0), size=0.5):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    if kind == "AREA":
        ld.size = size
    ob = bpy.data.objects.new(name, ld)
    ob.location, ob.rotation_euler = loc, rot
    sc.collection.objects.link(ob)


light("sun", "SUN", (0, 0, 2), 1.6, (math.radians(35), math.radians(15), math.radians(30)))
light("fill", "AREA", (-0.4, -0.6, 0.8), 25, (math.radians(50), 0, math.radians(-30)), 1.0)

cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
sc.collection.objects.link(cam)
sc.camera = cam


def shoot(name, loc, target, lens, labels):
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    cam.data.clip_start = 0.005           # m; the belt close-up sits ~0.1 m from the leads
    for k, ob in LAB.items():
        ob.hide_render = k not in labels
        ob.rotation_euler = cam.rotation_euler
    sc.render.filepath = str(FIGS / f"hardware_model_{name}.jpg")
    bpy.ops.render.render(write_still=True)


shoot("overview", (0.36, 0.12, 0.30), (0.0, -0.20, -0.03), 32, {"esp_o", "gy"})
shoot("breadboard", (0.06, -0.16, 0.17), (0.005, 0.0, 0.005), 42, {"esp", "max"})
strap.hide_render = True
shoot("belt", (0.10, -0.28, 0.04), (-0.005, belly_y * MM, GY_Z * MM), 50, {"gy_c"})
strap.hide_render = False
for ob in LAB.values():
    ob.hide_render = False

bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "breathing_trainer_hardware.blend"))
bpy.ops.object.select_all(action="DESELECT")
for ob in sc.objects:
    ob.select_set(ob.type in {"MESH", "CURVE"})
bpy.ops.export_scene.gltf(filepath=str(HERE / "breathing_trainer_hardware.glb"),
                          export_format="GLB", use_selection=True, export_apply=True)
print("BUILD_OK")

"""Animate a seated person using the trainer, driven by data/sample_live_session.csv.

Run after build_model.py, from the repo root:
    blender -b hardware/model/breathing_trainer_hardware.blend --python hardware/model/animate_person.py -- <frames_dir>

He sits breathing with the belt on, reaches over and puts his finger on the MAX30102.
Once the finger is on, each beat the firmware detected flashes the sensor and the
readout, and a beep is written to <frames_dir>/beeps.wav. The label beside the strap
shows the belt direction and the app's breathing rate.
Measured (2026-12-09 session): belly motion (resp_raw), beat times and heart rate
(ibi_ms), breathing rate (breathing_rate_bpm). Staged: the body, the reach, and when
the finger lands. Belly motion is scaled up to be visible.
Then make the GIF and the MP4 (commands in docs/hardware.md).
"""
import csv
import math
import struct
import sys
import wave
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
CSV = ROOT / "data" / "sample_live_session.csv"
OUT = Path(sys.argv[sys.argv.index("--") + 1])

# ---------- timing and display settings ----------
FPS = 12
DUR_S = 22.0              # two guided breaths of 11 s
START_AFTER_S = 110       # the clip starts at the first guided inhale after this, s
REACH_S = (2.5, 4.8)      # hand moves from the desk to above the sensor, s
CONTACT_S = 5.5           # finger pad lands on the sensor, s
FIRST_BEAT_AFTER_S = 0.8  # beats sooner than this after contact are not shown (no stable signal yet), s
BELLY_GAIN = 0.08         # torso depth grows by up to 8% (about 10 mm at the belt), for visibility
CHEST_GAIN = 0.02         # chest depth grows by up to 2%
SMOOTH_S = 0.5            # moving average on resp_raw, s
FLASH_S = 0.15            # LED and dot flash after each beat, s
RING_S = 0.45             # pulse ring grows and fades over this, s
BEEP_HZ, BEEP_S = 1000, 0.07
GY_Z = -30                # belt height, mm, same as build_model.py
MM = 0.001

# Body sizes, m (a generic adult, not measured).
UPPER_ARM, FOREARM = 0.29, 0.27
SHOULDER_R = Vector((0.19, -0.545, 0.255))
SHOULDER_L = Vector((-0.19, -0.545, 0.255))
PAD = Vector((0.022, -0.0085, 0.155))     # index fingertip pad in hand coordinates (x thumb side, y back of hand, z forward)

# ---------- data: two guided breaths ----------
with open(CSV, newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
cycle_s = float(rows[0]["inhale_s"]) + float(rows[0]["exhale_s"])
t0 = next(float(r["session_s"]) for a, r in zip(rows, rows[1:])
          if float(r["session_s"]) > START_AFTER_S and r["phase"] == "inhale" and a["phase"] != "inhale")
clip = [r for r in rows if t0 - SMOOTH_S <= float(r["session_s"]) <= t0 + DUR_S]
belt = [(float(r["session_s"]) - t0, float(r["resp_raw"])) for r in clip if r["resp_raw"]]
rate = [(float(r["session_s"]) - t0, float(r["breathing_rate_bpm"])) for r in clip if r["breathing_rate_bpm"]]
beats = [(float(r["session_s"]) - t0, 60000 / float(r["ibi_ms"])) for r in clip if r["beat"] == "1" and r["ibi_ms"]]
beats = [(s, b) for s, b in beats if s >= CONTACT_S + FIRST_BEAT_AFTER_S]


def belt_at(t):
    window = [v for s, v in belt if t - SMOOTH_S <= s <= t]
    return sum(window) / len(window)


frames = [i / FPS for i in range(round(DUR_S * FPS))]
raw = [belt_at(t) for t in frames]
half = round(cycle_s / 2 * FPS)
if raw[half] < raw[0]:                    # strap sign: make the belly grow on the guided inhale
    raw = [-v for v in raw]
lo, hi = min(raw), max(raw)
expansion = [(v - lo) / (hi - lo) for v in raw]


# ---------- small mesh helpers ----------
def unit_mesh(kind):
    bm = bmesh.new()
    if kind == "cyl":                     # radius 1, from z=0 to z=1
        bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=1, radius2=1, depth=1,
                              matrix=Matrix.Translation((0, 0, 0.5)))
    else:
        bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=1)
    for fc in bm.faces:
        fc.smooth = True
    me = bpy.data.meshes.new(kind)
    bm.to_mesh(me)
    bm.free()
    return me


CYL, SPH = unit_mesh("cyl"), unit_mesh("sph")
COLL = bpy.data.collections.new("Person")
bpy.context.scene.collection.children.link(COLL)


def mat(name, rgb, rough=0.6, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Emission Color"].default_value = (*rgb, 1)
    b.inputs["Emission Strength"].default_value = emit
    return m, b


def obj(name, kind, m, parent=None):
    ob = bpy.data.objects.new(name, (CYL if kind == "cyl" else SPH).copy())
    ob.data.materials.append(m)
    ob.rotation_mode = "QUATERNION"
    COLL.objects.link(ob)
    ob.parent = parent
    return ob


def limb(ob, a, b, r):
    """Point a unit cylinder from a to b with radius r."""
    v = b - a
    ob.location, ob.rotation_quaternion, ob.scale = a, v.to_track_quat("Z", "Y"), (r, r, v.length)


def ball(ob, c, radii):
    ob.location, ob.scale = c, radii if hasattr(radii, "__len__") else (radii,) * 3


SKIN, _ = mat("skin", (0.80, 0.62, 0.50))
HAIR, _ = mat("hair", (0.06, 0.04, 0.03), 0.8)
PANTS, _ = mat("pants", (0.08, 0.10, 0.16), 0.9)
CHAIR, _ = mat("chair", (0.12, 0.12, 0.13), 0.7)
FLOOR, _ = mat("floor", (0.62, 0.62, 0.64), 0.9)
SHIRT = bpy.data.materials["shirt"]

# ---------- body (static parts) ----------
torso = bpy.data.objects["torso"]                     # belly ellipsoid from build_model.py
chest = obj("chest", "sph", SHIRT)
ball(chest, Vector((0, -0.545, 0.13)), (0.185, 0.115, 0.17))
for x in (-1, 1):
    ball(obj(f"shoulder_{x}", "sph", SHIRT), Vector((0.19 * x, -0.545, 0.255)), 0.052)
    hip, knee, ankle = Vector((0.095 * x, -0.55, -0.40)), Vector((0.10 * x, -0.16, -0.42)), Vector((0.10 * x, -0.12, -0.86))
    limb(obj(f"thigh_{x}", "cyl", PANTS), hip, knee, 0.07)
    ball(obj(f"knee_{x}", "sph", PANTS), knee, 0.07)
    limb(obj(f"shin_{x}", "cyl", PANTS), knee, ankle, 0.05)
ball(obj("pelvis", "sph", PANTS), Vector((0, -0.56, -0.40)), (0.18, 0.13, 0.10))
limb(obj("neck", "cyl", SKIN), Vector((0, -0.545, 0.30)), Vector((0, -0.54, 0.39)), 0.045)
head = bpy.data.objects.new("head", None)
COLL.objects.link(head)
head.location, head.rotation_euler = (0, -0.54, 0.39), (math.radians(-18), 0, 0)   # looking down at the desk
ball(obj("skull", "sph", SKIN, head), Vector((0, 0.005, 0.10)), (0.078, 0.092, 0.108))
ball(obj("hair", "sph", HAIR, head), Vector((0, -0.012, 0.13)), (0.082, 0.092, 0.088))
ball(obj("nose", "sph", SKIN, head), Vector((0, 0.095, 0.09)), (0.012, 0.016, 0.02))
for x in (-1, 1):
    ball(obj(f"ear_{x}", "sph", SKIN, head), Vector((0.078 * x, -0.005, 0.10)), (0.01, 0.022, 0.03))

# Chair, desk legs and floor (the desk top is at z = 0, the floor 0.74 m below).
for name, size, loc in (("seat", (0.46, 0.44, 0.06), (0, -0.58, -0.50)), ("back", (0.42, 0.04, 0.50), (0, -0.72, -0.15)),
                        ("floor", (4, 4, 0.02), (0, -0.2, -0.75))):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, scale=size)
    ob = bpy.context.object
    ob.name = name
    ob.data.materials.append(FLOOR if name == "floor" else CHAIR)
for x in (-0.57, 0.57):
    for y in (-0.27, 0.37):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, -0.385), scale=(0.04, 0.04, 0.71))
        bpy.context.object.data.materials.append(bpy.data.materials["desk"])


# ---------- arms and hands ----------
def build_hand(side):
    """A hand with the index finger out; side +1 right, -1 left (mirrors the thumb)."""
    root = bpy.data.objects.new(f"hand_{side}", None)
    COLL.objects.link(root)
    sx = lambda v: Vector((v[0] * side, v[1], v[2]))
    ball(obj("palm", "sph", SKIN, root), sx((0, 0, 0.045)), (0.040, 0.014, 0.050))
    ball(obj("fist", "sph", SKIN, root), sx((-0.010, -0.010, 0.090)), (0.030, 0.016, 0.020))
    for name, a, b, r in (("index", (0.022, 0, 0.085), (0.022, 0, 0.155), 0.0085),
                          ("thumb", (0.035, -0.004, 0.030), (0.042, -0.014, 0.075), 0.009)):
        limb(obj(name, "cyl", SKIN, root), sx(a), sx(b), r)
        ball(obj(f"{name}_tip", "sph", SKIN, root), sx(b), r)
    return root


arms = {}
for side, sh in ((1, SHOULDER_R), (-1, SHOULDER_L)):
    arms[side] = dict(shoulder=sh, hand=build_hand(side),
                      upper=obj(f"upper_arm_{side}", "cyl", SHIRT), fore=obj(f"forearm_{side}", "cyl", SKIN),
                      elbow=obj(f"elbow_{side}", "sph", SKIN), wrist=obj(f"wrist_{side}", "sph", SKIN))
reach_report = {"short_mm": 0.0, "elbow_low": 1.0}


def hand_frame(yaw, pitch):
    """Rotation whose columns are (thumb side, back of hand, finger direction) for a palm-down hand."""
    d = Vector((math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), -math.sin(pitch)))
    side = Vector((0, 0, 1)).cross(d).normalized()
    return Matrix((side, d.cross(side), d)).transposed()


def pose_arm(side, pad_world, yaw, pitch):
    """Place the hand so the fingertip pad is at pad_world, then solve the elbow (2-link IK)."""
    a = arms[side]
    rot = hand_frame(yaw, pitch)
    pad = Vector((PAD.x * side, PAD.y, PAD.z))
    wrist = pad_world - rot @ pad
    a["hand"].matrix_world = Matrix.Translation(wrist) @ rot.to_4x4()
    s = a["shoulder"]
    v = wrist - s
    dist = min(v.length, UPPER_ARM + FOREARM - 1e-4)
    reach_report["short_mm"] = max(reach_report["short_mm"], (v.length - dist) / MM)
    along = (UPPER_ARM ** 2 + dist ** 2 - FOREARM ** 2) / (2 * dist)
    out = math.sqrt(max(UPPER_ARM ** 2 - along ** 2, 0))
    n = v.normalized()
    pole = Vector((side, -0.3, -1)).normalized()          # elbow goes out, back and down
    perp = (pole - n * pole.dot(n)).normalized()
    elbow = s + n * along + perp * out
    reach_report["elbow_low"] = min(reach_report["elbow_low"], elbow.z)
    limb(a["upper"], s, elbow, 0.044)
    limb(a["fore"], elbow, wrist, 0.033)
    ball(a["elbow"], elbow, 0.036)
    ball(a["wrist"], wrist, 0.030)


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


glass = bpy.data.objects["max30102_sensor_glass"]
corners = [glass.matrix_world @ Vector(c) for c in glass.bound_box]
sensor = Vector((sum(c.x for c in corners) / 8, sum(c.y for c in corners) / 8, max(c.z for c in corners)))
REST = Vector((0.13, -0.21, 0.014))
HOVER = sensor + Vector((0, -0.004, 0.045))
TOUCH = sensor + Vector((0, -0.004, 0.0012))
PRESS_PITCH, PRESS_YAW = math.radians(25), math.radians(8)


def right_hand_at(t):
    if t < REACH_S[0]:
        return REST, 0.0, 0.0
    if t < REACH_S[1]:
        u = smooth((t - REACH_S[0]) / (REACH_S[1] - REACH_S[0]))
        p = REST.lerp(HOVER, u) + Vector((0, 0, 0.06 * math.sin(math.pi * u)))   # lift over the wires
        return p, PRESS_YAW * u, PRESS_PITCH * u
    u = smooth((t - REACH_S[1]) / (CONTACT_S - REACH_S[1]))
    return HOVER.lerp(TOUCH, u), PRESS_YAW, PRESS_PITCH


pose_arm(-1, Vector((-0.15, -0.22, 0.014)), math.radians(-6), 0.0)      # left hand rests on the desk

# ---------- belt and sensor parts that move ----------
sc = bpy.context.scene
strap = next(ob for ob in bpy.data.objects if ob.name.startswith("strap_"))
gy = [ob for ob in bpy.data.objects if ob.name.startswith("gy6500")]
leads = [ob for ob in bpy.data.objects if ob.name.startswith("belt_lead_")]
led = bpy.data.materials["led_red"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
ry, rz, cz = torso.scale.y, torso.scale.z, torso.location.z
k = math.sqrt(1 - ((GY_Z * MM - cz) / rz) ** 2)        # ellipsoid radius factor at the belt
strap_y, chest_y = strap.scale.y, chest.scale.y
gy_y = {ob: ob.location.y for ob in gy}
lead_pts = {ob: [(bp, bp.co.copy(), bp.handle_left.copy(), bp.handle_right.copy())
                 for bp in ob.data.splines[0].bezier_points[:2]] for ob in leads}
for ob in bpy.data.collections["Labels"].objects:
    ob.hide_render = True

bpy.ops.mesh.primitive_torus_add(major_radius=0.013, minor_radius=0.0011, location=sensor + Vector((0, 0, 0.002)))
ring = bpy.context.object
RING_M, ring_bsdf = mat("ring", (1.0, 0.08, 0.10), 0.4, 0.0)
ring.data.materials.append(RING_M)

# ---------- camera and labels ----------
cam = sc.camera
cam.location = Vector((1.00, 0.52, 0.55))
cam.rotation_euler = (Vector((-0.04, -0.30, 0.16)) - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.lens = 32
cam.data.clip_start = 0.01
sc.render.resolution_x, sc.render.resolution_y = 960, 540
bpy.context.view_layer.update()
HUD_Z = 0.1                                            # screen-pinned items sit this far in front of the camera, m
half_w = HUD_Z * cam.data.sensor_width / 2 / cam.data.lens
half_h = half_w * 540 / 960


def screen(u, v, z=HUD_Z):
    """Camera-local point for screen position (u, v), 0..1 from the bottom left."""
    return Vector(((2 * u - 1) * half_w, (2 * v - 1) * half_h, -z))


def text(name, body, size, rgb, loc, parent=None, align="LEFT"):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body, cu.size, cu.align_x = body, size, align
    ob = bpy.data.objects.new(name, cu)
    m, b = mat(name, rgb, 0.8, 1.0)
    ob.data.materials.append(m)
    COLL.objects.link(ob)
    ob.parent, ob.location = parent, loc
    if parent is None:
        ob.rotation_euler = cam.rotation_euler          # face the camera
    return ob, b


hr_label, hr_bsdf = text("hr_label", "", 0.024, (0.05, 0.05, 0.05), sensor + Vector((0.035, 0.03, 0.065)))
text("caption", "Measured on 2026-12-09: belly = belt sensor, flashes and beeps = detected heartbeats,\n"
     "rates = live readings. Body and reach are staged; belly motion is scaled up to be visible.",
     0.0021, (0.12, 0.12, 0.12), screen(0.015, 0.045), cam)

# Breathing callout: pinned to the screen beside the strap so the arm never hides it.
from bpy_extras.object_utils import world_to_camera_view
strap_pt = world_to_camera_view(sc, cam, Vector((0.10, -0.456, GY_Z * MM)))   # camera side of the strap
BR_UV = (strap_pt.x - 0.30, strap_pt.y - 0.13)
br_label, _ = text("br_label", "", 0.0030, (0.05, 0.05, 0.05), screen(BR_UV[0] + 0.012, BR_UV[1] + 0.055), cam)
plate_m, _ = mat("plate", (0.97, 0.97, 0.97), 1.0, 1.0)
plate = obj("plate", "sph", plate_m, cam)
plate.data = bpy.data.meshes.new("plate")
plate.data.from_pydata([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], [], [(0, 1, 2, 3)])
plate.data.materials.append(plate_m)
plate.location = screen(BR_UV[0], BR_UV[1], HUD_Z + 0.0002)
plate.scale = (0.225 * 2 * half_w, 0.115 * 2 * half_h, 1)
line_m, _ = mat("leader", (0.15, 0.15, 0.15), 1.0, 1.0)
tip = screen(strap_pt.x, strap_pt.y, HUD_Z + 0.0001)
limb(obj("leader", "cyl", line_m, cam), screen(BR_UV[0] + 0.225, BR_UV[1] + 0.06, HUD_Z + 0.0001), tip, 0.00009)
ball(obj("leader_dot", "sph", line_m, cam), tip, 0.0004)

sc.render.image_settings.file_format = "PNG"
if hasattr(sc, "eevee"):
    sc.eevee.taa_render_samples = 16
OUT.mkdir(parents=True, exist_ok=True)
ONLY = [int(a) for a in sys.argv[sys.argv.index("--") + 2:]]     # optional frame numbers, for quick checks

# ---------- frames ----------
arrow = "▲ breathing in" if expansion[FPS // 2] > expansion[0] else "▼ breathing out"
for i, (t, e) in enumerate(zip(frames, expansion)):
    torso.scale.y = ry * (1 + BELLY_GAIN * e)
    chest.scale.y = chest_y * (1 + CHEST_GAIN * e)
    shift = ry * BELLY_GAIN * e * k                    # belly front moves this far, m
    strap.scale.y = strap_y + shift / MM
    for ob in gy:
        ob.location.y = gy_y[ob] + shift
    for ob, pts in lead_pts.items():
        for bp, co, hl, hr in pts:
            dv = Vector((0, shift, 0))
            bp.co, bp.handle_left, bp.handle_right = co + dv, hl + dv, hr + dv
    pose_arm(1, *right_hand_at(t))

    since = [t - s for s, _ in beats if s <= t]
    flash = bool(since) and since[-1] < FLASH_S
    led.default_value = 40.0 if flash else 2.0
    ring.hide_render = not (since and since[-1] < RING_S)
    if not ring.hide_render:
        u = since[-1] / RING_S
        ring.scale = (1 + 1.6 * u,) * 3
        ring_bsdf.inputs["Emission Strength"].default_value = 8.0 * (1 - u)
    shown = [b for s, b in beats if s <= t]
    if t < CONTACT_S:
        hr_label.data.body = "Place finger on sensor"
    else:
        hr_label.data.body = f"♥ {shown[-1]:.0f} bpm" if shown else "♥ reading..."
    hr_bsdf.inputs["Base Color"].default_value = (0.85, 0.05, 0.08, 1) if flash else (0.05, 0.05, 0.05, 1)
    hr_bsdf.inputs["Emission Color"].default_value = hr_bsdf.inputs["Base Color"].default_value
    j = max(0, i - FPS // 2)                           # belt direction over the last 0.5 s
    if abs(e - expansion[j]) > 0.04:
        arrow = "▲ breathing in" if e > expansion[j] else "▼ breathing out"
    r_now = [v for s, v in rate if s <= t]
    br_label.data.body = f"{arrow}\n{r_now[-1]:.1f} breaths/min"
    if ONLY and i not in ONLY:
        continue
    sc.render.filepath = str(OUT / f"frame_{i:04d}.png")
    bpy.ops.render.render(write_still=True)

# ---------- one beep per shown beat ----------
SR = 44100
pcm = [0.0] * int(DUR_S * SR)
for s, _ in beats:
    n0 = int(s * SR)
    for n in range(int(BEEP_S * SR)):
        if n0 + n < len(pcm):
            fade = min(1.0, n / 220, (BEEP_S * SR - n) / 220)   # 5 ms fade in and out, no clicks
            pcm[n0 + n] = 0.4 * fade * math.sin(2 * math.pi * BEEP_HZ * n / SR)
with wave.open(str(OUT / "beeps.wav"), "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(b"".join(struct.pack("<h", int(v * 32767)) for v in pcm))

print(f"PERSON_OK {len(frames)} frames, data {t0:.1f}-{t0 + DUR_S:.1f} s, {len(beats)} beats shown, "
      f"reach short by {reach_report['short_mm']:.1f} mm, lowest elbow z {reach_report['elbow_low'] * 1000:.0f} mm")

"""Animate the Blender model with one measured breath from data/sample_live_session.csv.

Run after build_model.py, from the repo root:
    blender -b hardware/model/breathing_trainer_hardware.blend --python hardware/model/animate_breathing.py -- <frames_dir>

The belly follows the belt reading (resp_raw) and the MAX30102 LED flashes on each
beat the firmware detected. Frames go to <frames_dir>; then make the README GIF:
    ffmpeg -framerate 12 -i <frames_dir>/frame_%04d.png -vf "scale=720:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse" -loop 0 docs/figures/breathing_animation.gif
Belly motion is scaled up to be visible: the real belly moves a few millimetres.
"""
import csv
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
CSV = ROOT / "data" / "sample_live_session.csv"
OUT = Path(sys.argv[sys.argv.index("--") + 1])
FPS = 12
START_AFTER_S = 120      # first guided inhale after this time is the clip, s
BELLY_GAIN = 0.08        # torso depth grows by up to 8% (≈ 10 mm at the belt), for visibility
SMOOTH_S = 0.5           # moving-average window on resp_raw, s
FLASH_S = 0.15           # LED flash length after each beat, s
GY_Z = -30               # belt height in mm, same as build_model.py
MM = 0.001

# ---------- one guided breath cycle from the recording ----------
with open(CSV, newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
cycle_s = float(rows[0]["inhale_s"]) + float(rows[0]["exhale_s"])
t0 = next(float(r["session_s"]) for a, r in zip(rows, rows[1:])
          if float(r["session_s"]) > START_AFTER_S and r["phase"] == "inhale" and a["phase"] != "inhale")
clip = [r for r in rows if t0 - SMOOTH_S <= float(r["session_s"]) <= t0 + cycle_s and r["resp_raw"]]
belt = [(float(r["session_s"]) - t0, float(r["resp_raw"])) for r in clip]
beats = [(float(r["session_s"]) - t0, 60000 / float(r["ibi_ms"])) for r in rows if r["beat"] == "1" and r["ibi_ms"]]


def belt_at(t):
    window = [v for s, v in belt if t - SMOOTH_S <= s <= t]
    return sum(window) / len(window)


frames = [i / FPS for i in range(round(cycle_s * FPS))]
raw = [belt_at(t) for t in frames]
# The belt reading may fall or rise on the inhale, depending on how the strap sits;
# flip it so the belly grows while the guide says inhale (first half of the cycle).
half = len(raw) // 2
if raw[half] < raw[0]:
    raw = [-v for v in raw]
lo, hi = min(raw), max(raw)
expansion = [(v - lo) / (hi - lo) for v in raw]

# ---------- scene objects from build_model.py ----------
sc = bpy.context.scene
torso = bpy.data.objects["torso"]
strap = next(ob for ob in bpy.data.objects if ob.name.startswith("strap_"))
gy = [ob for ob in bpy.data.objects if ob.name.startswith("gy6500")]
leads = [ob for ob in bpy.data.objects if ob.name.startswith("belt_lead_")]
led = bpy.data.materials["led_red"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
ry, rz, cz = torso.scale.y, torso.scale.z, torso.location.z
k = math.sqrt(1 - ((GY_Z * MM - cz) / rz) ** 2)          # ellipsoid radius factor at the belt
strap_y = strap.scale.y
gy_y = {ob: ob.location.y for ob in gy}
lead_pts = {ob: [(bp, bp.co.copy(), bp.handle_left.copy(), bp.handle_right.copy())
                 for bp in ob.data.splines[0].bezier_points[:2]] for ob in leads}

# Readout pinned to the camera: heart rate text and a dot that lights on each beat.
cam = sc.camera
cam.location = Vector((0.36, 0.12, 0.30))
cam.rotation_euler = (Vector((0.0, -0.20, -0.03)) - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.lens = 32
for ob in bpy.data.collections["Labels"].objects:
    ob.hide_render = True


def overlay(name, body, loc, size, rgb):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body, cu.size = body, size
    ob = bpy.data.objects.new(name, cu)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = b.inputs["Emission Color"].default_value = (*rgb, 1)
    b.inputs["Emission Strength"].default_value = 1.0
    ob.data.materials.append(m)
    sc.collection.objects.link(ob)
    ob.parent, ob.location = cam, loc
    return ob, b


hr_text, _ = overlay("hr_text", "", (-0.050, 0.026, -0.1), 0.0045, (0.05, 0.05, 0.05))
overlay("source_text", "Measured: 2026-12-09 session, belt + detected beats\nbelly motion scaled up to be visible",
        (-0.050, -0.028, -0.1), 0.0026, (0.15, 0.15, 0.15))
dot, dot_bsdf = overlay("beat_dot", "●", (-0.054, 0.026, -0.1), 0.0045, (0.9, 0.1, 0.15))

sc.render.resolution_x, sc.render.resolution_y = 960, 600
sc.render.image_settings.file_format = "PNG"
if hasattr(sc, "eevee"):
    sc.eevee.taa_render_samples = 16
OUT.mkdir(parents=True, exist_ok=True)

for i, (t, e) in enumerate(zip(frames, expansion)):
    torso.scale.y = ry * (1 + BELLY_GAIN * e)
    shift = ry * BELLY_GAIN * e * k                        # belly front moves this far, m
    strap.scale.y = strap_y + shift / MM
    for ob in gy:
        ob.location.y = gy_y[ob] + shift
    for ob, pts in lead_pts.items():
        for bp, co, hl, hr in pts:
            bp.co, bp.handle_left, bp.handle_right = co + Vector((0, shift, 0)), hl + Vector((0, shift, 0)), hr + Vector((0, shift, 0))
    since = [t - s for s, _ in beats if 0 <= t - s]
    flash = bool(since) and min(since) < FLASH_S
    led.default_value = 40.0 if flash else 2.0
    dot_bsdf.inputs["Emission Strength"].default_value = 6.0 if flash else 0.2
    last = [b for s, b in beats if s <= t]
    hr_text.data.body = f"   Heart rate {last[-1]:.0f} bpm" if last else "   Heart rate --"
    sc.render.filepath = str(OUT / f"frame_{i:04d}.png")
    bpy.ops.render.render(write_still=True)

print(f"ANIM_OK {len(frames)} frames, breath at {t0:.1f}-{t0 + cycle_s:.1f} s, {sum(0 <= s <= cycle_s for s, _ in beats)} beats")

# 3D model of the build

Two models of the prototype as built: a Blender scene (renders, the animation and a `.glb` export) and a SolidWorks 2026 assembly (parts, STEP export and six views). Both use the same nominal dimensions and the same assumptions. The real connections are in [hardware/wiring.md](../hardware/wiring.md).

## Blender

The ESP32 and the MAX30102 on the breadboard, and the GY-6500 on its belt at the navel, wired back on long leads.

![Overview: the GY-6500 belt on a torso, its four leads taped together and running to the breadboard with the ESP32 and the MAX30102](figures/hardware_model_overview.jpg)

| Breadboard | Belt sensor (strap hidden) |
| --- | --- |
| ![ESP32 and MAX30102 on the breadboard with the four bus wires](figures/hardware_model_breadboard.jpg) | ![GY-6500 with its header and the four leads](figures/hardware_model_belt.jpg) |

A script builds everything, so the model can be rebuilt or changed without opening Blender:

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python hardware/model/build_model.py
```

It writes the three renders above, `hardware/model/breathing_trainer_hardware.blend` (local, not committed) and [`hardware/model/breathing_trainer_hardware.glb`](../hardware/model/breathing_trainer_hardware.glb), which opens in Blender or any glTF viewer.

### Animation from a real session

Both animations are driven by the 2026-12-09 recording. The belly motion is scaled up to be visible; a real breath tilts the belt about 3–5°.

The one at the top of the [README](../README.md) (`animate_person.py`, 22 s) adds a seated figure built from simple shapes. He sits with the belt on, reaches over and puts a finger on the MAX30102. What is measured: the belly follows the belt signal for two guided breaths, each beat the firmware detected flashes the heart and the sensor LED, and the labels show the app's live heart rate and breathing rate. What is staged: the body, the reach, and when the finger lands (5.5 s in). Beats are shown from 0.8 s after the finger lands. The MP4 version beeps on each beat; it stays local because the repo holds no video.

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b hardware/model/breathing_trainer_hardware.blend --python hardware/model/animate_person.py -- frames_person
ffmpeg -framerate 12 -i frames_person/frame_%04d.png -vf "scale=720:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse" -loop 0 docs/figures/person_animation.gif
ffmpeg -framerate 12 -i frames_person/frame_%04d.png -i frames_person/beeps.wav -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest person_animation.mp4
```

The first version (`animate_breathing.py`, one guided breath on the hardware alone):

![Animated 3D model of the build: the belly rises and falls with the belt sensor, and a dot flashes on every heartbeat](figures/breathing_animation.gif)

```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b hardware/model/breathing_trainer_hardware.blend --python hardware/model/animate_breathing.py -- frames
ffmpeg -framerate 12 -i frames/frame_%04d.png -vf "scale=720:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse" -loop 0 docs/figures/breathing_animation.gif
```

### Limits

- Board and breadboard sizes are nominal vendor dimensions, not measured.
- Layout follows photos of the real build. Which wire colour carries which signal, and which way the ESP32 faces, could not be read from the photos, so they are assumed.
- The model puts the MAX30102 across the centre channel so no two of its pins share a row; on the real board it sits in the top half, with the four bus wires below it.
- The belt leads in this Blender model are drawn from footage of the first build: several jumpers joined end to end with tape. The current build and the SolidWorks model below use one 20 cm jumper per wire, as in the [wiring guide](../hardware/wiring.md).

## SolidWorks

One part per board. Here the belt is off the body, lying flat on the desk beside the breadboard, so the whole build and all four GY-6500 leads are visible.

| Overview | Top |
| --- | --- |
| ![SolidWorks assembly: belt strap on the desk with the GY-6500, four leads to the breadboard with the ESP32 and MAX30102](figures/hardware_cad_overview.jpg) | ![SolidWorks top view: strap, leads and breadboard](figures/hardware_cad_top.jpg) |

| Breadboard | ESP32 |
| --- | --- |
| ![SolidWorks: ESP32 and MAX30102 on the breadboard](figures/hardware_cad_breadboard.jpg) | ![SolidWorks: ESP32 close-up with its I2C jumpers](figures/hardware_cad_esp32.jpg) |

| GY-6500 on the strap | Belt leads into the breadboard |
| --- | --- |
| ![SolidWorks: GY-6500 with its header, DuPont housings and leads](figures/hardware_cad_belt.jpg) | ![SolidWorks: the four belt leads landing on the breadboard](figures/hardware_cad_leads.jpg) |

[`hardware/model/build_solidworks.py`](../hardware/model/build_solidworks.py) drives SolidWorks through its COM API, so it needs Windows, SolidWorks and `pywin32` in the venv (a dev tool, not an app dependency). It takes about 8 minutes:

```powershell
.\.venv\Scripts\python.exe -m pip install pywin32
.\.venv\Scripts\python.exe hardware\model\build_solidworks.py
```

It writes the parts and `breathing_trainer.SLDASM` to `hardware/model/solidworks/`, a STEP export at `hardware/model/breathing_trainer_hardware.step` and the six views above at 3000 x 1800 px.

### CAD files

The files below are generated by `build_solidworks.py` and `build_drawings.py`, and committed so you can open them without running either script. Saved in SOLIDWORKS 2026 (educational licence, so the drawing carries its watermark). The native files open in SOLIDWORKS 2026 or newer, or in the free [eDrawings Viewer](https://www.edrawingsviewer.com/download-edrawings).

| File | What it is | Open with |
| --- | --- | --- |
| [`breathing_trainer.SLDASM`](../hardware/model/solidworks/breathing_trainer.SLDASM) | The assembly: every part below in place | SOLIDWORKS or eDrawings |
| [`breathing_trainer.SLDDRW`](../hardware/model/solidworks/breathing_trainer.SLDDRW) | The two A3 drawing sheets (the PDF below is exported from it) | SOLIDWORKS or eDrawings |
| [`esp32_devkit.SLDPRT`](../hardware/model/solidworks/esp32_devkit.SLDPRT) | ESP32 DevKit board with its pin headers | SOLIDWORKS or eDrawings |
| [`max30102.SLDPRT`](../hardware/model/solidworks/max30102.SLDPRT) | MAX30102 pulse sensor board | SOLIDWORKS or eDrawings |
| [`gy6500.SLDPRT`](../hardware/model/solidworks/gy6500.SLDPRT) | GY-6500 tilt sensor (IMU) board, header and DuPont housings | SOLIDWORKS or eDrawings |
| [`breadboard.SLDPRT`](../hardware/model/solidworks/breadboard.SLDPRT) | 830-point breadboard with its hole grid | SOLIDWORKS or eDrawings |
| [`wiring.SLDPRT`](../hardware/model/solidworks/wiring.SLDPRT) | Jumpers, the four belt leads and the USB cable | SOLIDWORKS or eDrawings |
| [`belt_strap.SLDPRT`](../hardware/model/solidworks/belt_strap.SLDPRT) | Hook-and-loop belt strap | SOLIDWORKS or eDrawings |
| [`desk.SLDPRT`](../hardware/model/solidworks/desk.SLDPRT) | Desk top, for context only | SOLIDWORKS or eDrawings |
| [`breathing_trainer_hardware.step`](../hardware/model/breathing_trainer_hardware.step) | The whole assembly as a neutral STEP file | Any CAD tool (Fusion, FreeCAD, Onshape, SOLIDWORKS) |

### Engineering drawings

Two A3 sheets drawn from the assembly ([PDF](drawings/breathing_trainer_drawings.pdf)): [sheet 1](drawings/sheet1_assembly.png) has the top, front and isometric views with item balloons and the parts list, and [sheet 2](drawings/sheet2_breadboard_layout.png) has the breadboard pin layout at 1:1. Each dimension carries its source: [S] standard 2.54 mm pitch, [V] vendor listing, [E] estimate. They are nominal model dimensions, not caliper measurements. After the assembly is built, run (1 to 9 minutes in tests here):

```powershell
.\.venv\Scripts\python.exe hardware\model\build_drawings.py
```

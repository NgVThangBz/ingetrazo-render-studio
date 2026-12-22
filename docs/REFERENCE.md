# Render Studio: technical reference

For people who write code around Render Studio, or want to know exactly what a setting does. The user guide is the
[README](../README.md); the public API for other extensions is [API.md](API.md) and the preview window's host mode is
[host-api.md](host-api.md).

## Materials

### Recognised by the name


A material with no settings of its own whose name, or its picture's file name, says what it is gets
that preset, in the editor and in the render job (`materials.detect_preset` / `with_detected`):
**Water** (aigua, agua, água, water, wasser, eau, piscina, pool, mar, llac, lago, estany…),
**Clear glass** (vidre, vidrio, glass, glas, cristal, verre…), **Tall grass** (herba alta, hierba
alta, tall grass, prat, prado, meadow…), **Lawn** (gespa, césped, grass, herba, lawn, rasen,
pelouse…), **Foliage** (foliage, leaves, fulles, hojas, feuillage, Blätter…) and **Light panel** (llum, luz, LED, neon, làmpada, lámpara, emissive…). Whole words or
word starts, camel case split («WaterBlue»), short words must end there (Mar ≠ Marbre, Glas ≠
Glasur, Led ≠ Ledge). The list marks such materials ◦; the editor shows the preset with a note and
writes nothing until a setting changes (then ●). The model's transparency is left alone.


### Which controls the editor shows


The editor hides the controls that do nothing for the material as it is set
(`materials.shown_controls`, which follows what `studio_scene.py` does): Metal only for Generic;
Glow for Glowing; Ripple size for Water (whose Relief is the waves' height, with no relief map);
grass height and density for Grass (no Transparency there); the Relief slider while a texture set
gives the relief and no relief map is chosen; **Map image size** only for a map file on a material
without a picture; **Change picture…** only with a picture; Invert and contrast only for a
black-and-white map; «Picture (B/W)» can't be chosen without a picture. For Glass and Water the
texture set offers only its normal map, the only one the render uses on them. The map of a hidden
setting is not saved.


### Full texture sets (normal, roughness, AO, displacement, metalness, opacity)


IngeTrazo gives a face only its colour picture. When that picture has companion maps beside it,
the render builds the full material from them by itself (Principled BSDF), read with the picture's
own UVs (same tile size and rotation). They are found, in this order:

1. A manifest next to the picture, `<picture stem>.pbr.json` (the asset panel writes it for its
   Poly Haven and ambientCG downloads):

   ```
   {"version": 1, "color": "wood_floor_diff_1k.jpg",
    "normal_gl": "...", "normal_dx": "...", "roughness": "...", "ao": "...",
    "displacement": "...", "metalness": "...", "opacity": "...",
    "arm": "...",                 # AO / roughness / metalness packed in R / G / B
    "size_m": [w, h], "source": "polyhaven|ambientcg", "id": "<asset id>"}
   ```

   Every key but `version` and `color` is optional. Files are relative to the manifest's folder
   and must stay inside it: an absolute path, a `..` or a missing file is dropped (the rest of the
   manifest still counts). Another `version`, no `color` or bad JSON: the manifest is ignored.
2. No manifest: the libraries' own file names, in the picture's folder (any of .png/.jpg/.exr/.tif):
   **Poly Haven** `<id>_diff_<res>` → `<id>_nor_gl_<res>`, `_nor_dx_`, `_rough_`, `_ao_`,
   `_disp_`, `_metal_`, `_arm_`; **ambientCG** `<id>_<res>-JPG_Color` (or `-PNG_`) → `_NormalGL`,
   `_NormalDX`, `_Roughness`, `_AmbientOcclusion`, `_Displacement`, `_Metalness`, `_Opacity`.
3. Nothing found: the picture alone, exactly as before.

A tinted picture looks for the maps of its original. The material editor shows the set: a line lists the
maps found, and the first choice of Roughness, Metal and Relief becomes «Texture set: …» with a preview
of that map; choosing another one there replaces it. In the render:
- **Normal**: the OpenGL map; else the DirectX one with its green flipped. It replaces the
  *automatic* relief guessed from the picture; a relief source chosen in the editor stays, on top.
  Without a normal map the **displacement** map is the relief (a bump, 1 cm black to white).
  True displacement is not used: it would need the model subdivided.
- **Roughness**: the map × (the editor's Roughness / 0.5); a roughness map chosen in the editor wins.
- **Metalness**: the map, with the editor's Metal as its floor; a metal map chosen in the editor wins.
- **Ambient occlusion** multiplies the colour (75 %); **opacity** drives the alpha.
- `arm` fills in whichever of AO / roughness / metalness has no map of its own.
- Glass and water take only the normal map; the white model ignores the sets.

The job carries them as `studio.pbr = {picture file name: {"normal": abs path, "normal_flip_green":
bool, "roughness": …}}` (`render_studio/pbr.py`, no Qt, no Blender); `studio_scene.py` matches
them to the imported materials by the picture's name.



### Grass

A material of type **Grass** grows blades of grass on every face that wears it, **in the render only**
(the model stays flat). **Grass height** sets how tall they are (1–60 cm); the **Lawn** (6 cm) and
**Tall grass** (30 cm) presets start from there. In Blender they are tufts of a few bent blades
scattered by geometry nodes over the faces of that material (instanced: a lawn costs little memory),
upright, turned and sized at random; their colour is the material's picture read at each tuft's UVs,
else its colour, darker at the root. Short grass gets more tufts per m², taller grass fewer and bigger. The job carries
it in the material's settings: `{"type": "grass", "grass_height": 0.08, "grass_density": 260}`.

**Grass density** is the tufts per m², 20–2000 (Lawn preset 260, Tall grass 90). The slider is finer at the low end, where the usual values are (the value goes as the slider's position squared). The live
view grows the same grass as the render. Past 600 000 tufts in one render the
whole lawn is thinned, and Blender's log says by how much.


## Lights

| Kind | Settings |
|---|---|
| Point light | power, colour, bulb size (soft shadows), shape of the light (IES) |
| Spot | the same, beam angle and soft edge, aim |
| Area light | square, rectangle, disc or ellipse; width, length, turn, spread (Cycles), aim |
| Sun | strength in W/m², colour, disc size, direction |

- **Adding**: **+ Point / Spot / Area / Sun**, or a ready-made light (candle, bulbs, downlight, track spot,
  street lamp, floodlight, LED panel, fluorescent tube, LED strip, window fill, ceiling disc, moonlight), then a
  click in the 3D view (snapped). On a face a bulb sits 10 cm off it, and a spot or an area light shines away
  from it: a downlight clicked on a ceiling hangs under it and shines down. A sun is added at once.
- **An object of the drawing**: a new light is a component with a small figure (`light_object.py`): its place is the light's
  and its −Z where it shines, so IngeTrazo's Select, Move, Rotate, Scale (area lights), copy, hide and delete work on it.
  `group.ext["render_studio"] = {"light_object": true, "hide_in_render": true, "lights": [one]}`: the figure is left out of
  the render and of its outlines. Lights saved in `plugin_data` by earlier versions stay there, as they were, until
  **Make it an object of the drawing**. They go to a layer of their own (`light_layer` in
  `plugin_data["render_studio"]`), whose eye is the box **Show in the 3D view**: hidden, the lights still shine. On any other
  layer they go off with it. Exploding the component loses the light.
- **On another object**: with **On the object clicked** the light goes on the group or component clicked, in its
  axes (`group.ext["render_studio"]["lights"]`): moving, turning or copying the object takes it along.
  **Every copy of the component** sends a change to the light on every copy (each keeps its place unless it
  is moved inside the object). **Put on selected object** / **Free it** move a light on and off an object
  where it stands. Hidden objects and hidden tags give no light. An object that holds
  `group.ext["render_studio"]["hide_in_render"] = true` (the symbol of a light that
  `skp_dc_import` imported from a .skp) stays in the drawing and is left out of the render, while its
  lights shine.
- **Power** in lumens or Blender watts (radiant, not electrical); switching keeps the brightness. Lumens
  become watts at 381 lm/W, the figure of Blender's manual for an 800 lm bulb (2.1 W): a starting point,
  the automatic exposure still sets the picture's brightness. A spot's lumens go into its cone, because a
  Blender spot is a point light with a mask (measured: a 40° spot and a bulb of the same watts light the
  floor under them alike).
- **Shape of the light (IES)** (point lights and spots, Cycles only; the window says so): a file, or one of its own from a data
  sheet's figures (`"profile"`): beam (50 %) and field (10 %) angles, peak off the axis, light backwards and an oval beam;
  the job carries it as the text of an `.ies` (`lights.ies_text`). The profile shapes the light and the power set
  stays the total. The extension reads the `.ies` file, integrates its lumens, and scales Cycles' IES node
  by 1 / (0.070665 × mean candela): 0.070665 is what Cycles 5.3 gives per candela, measured and checked by
  `tests/test_lights_blender.py`.
- **The Render tab's lights** are listed too (dashed in the view) and rendered once; here only what that tab
  knows can change. **Make it a Render Studio light** moves one here in one undo step.
- Every change is one undo step; the preview follows the lights.


## Live view

The **live view** (the preview window's first state) keeps one Blender open with the scene and the look loaded, and
an image follows your work. Two switches in the window, remembered between sessions:

- **Follow the camera**: while the 3D view moves, small frames (320 px, 1 sample) come one after
  another as fast as Blender renders them, each showing the camera as it is when Blender is free;
  250 ms after it stops a quick image (480 px, 1 sample) comes, then the draft (960 px, 8 samples).
  Off: the live image keeps its camera.
- **Follow changes**: an edit of the model, its textures or the materials' render settings rebuilds
  the scene in the same Blender (`{"reload": job}` on its input); the model is exported again only
  when it changed. A change that comes while the previous one is still being built waits for it.
  Off: the live scene keeps the model and materials it has; the look and sliders still apply.

The live Blender (it starts when the window opens and stops when it closes) uses EEVEE with its costliest effects off (ray tracing, fast GI, fine
shadows): the panel's **Engine** and **Quality** are for **Render**. The **Interior** look is the
exception: EEVEE can't fill a room lit through a window, so its live view is **Cycles**
(persistent data, GPU denoiser; 2 samples while moving, 4 for the quick image, 32 for the draft),
and the preview looks like the render. The grass is as dense as in the render. Measured on a test machine (Blender 5.3): first start about 3 s, a camera stop to the
quick image about 0.3 s, a change of look, material or model about 0.7–1 s, and 3–4 frames a second
while the camera moves. That last figure is EEVEE's fixed cost per image (about a quarter of a second
whatever its size; saving it and the compositor barely count): a smoother motion would need an
interactive viewport, which a Blender running in the background does not have. It speaks the protocol
of IngeTrazo's own «Sync with the view» (Blender in `serve` mode), extended with `reload`. **Render**
closes the live Blender first and leaves the live view off, so the draft does not cover the final image; **Back to preview** brings it back.

**Preview engine** (Expert page, Main ▸ Quality): **Automatic** (the default), **EEVEE** or **Cycles**.
On a big model EEVEE looks nothing like the final render, so Automatic keeps EEVEE while the view follows
the camera or the changes (it must be quick) and switches to **Cycles** once both switches are off: nothing
is sent to Blender again, the scene is rebuilt in place (the model is not exported again) and the picture
is the one Render would give. "Big" is the same size as the shared export below (150 000 faces counting
every copy). The Interior look is always Cycles.

**Opening the preview** shows a small modal (a bar that fills while the model is exported, then one that
waits while Blender starts and builds the scene, with what it is doing) until the first picture comes;
Cancel stops it. **Render** says it is working at once (the window changes to Rendering before the model is
exported) and shows the export's progress.

**Open in Blender…** (under the arrow of the Render button): exports the model and
opens the scene, as Render would make it (the panel's Engine, Quality and size, full-density grass), in a Blender
with its own window and the person's own Blender settings; nothing is rendered. The file is saved first as
`scene.blend` in `render-studio/expert-<date>/` (the pictures packed in it) and the status says where; the 3D view
looks through the camera in Material Preview. The scene is then Blender's: it is not linked to the drawing, so a
change of the model needs the button again. Implemented as `"expert": true` in the job (studio_scene.py).

**Update preview** (toolbar and preview window): with Follow changes off, shows the model and materials as they are now, once.

**Lights in place**: a change of Render Studio's lights (a new one, moved, its power or colour, removed) does not
build the scene again in the live Blender: the lights are replaced in place and the exposure is measured again
(what they add moves it), neither the model nor the materials are touched. Measured with a real Blender, the picture is
the one of a scene built from scratch (0.00/255) and the change takes 0.01 s (0.2 s with auto exposure) on the test
scene. The sky, the sun, the Render tab's lights and glowing, glass or water changes still build the scene again.

**The preview's view**: with **Follow the camera** off, the preview keeps the camera it had, and that is the
view **Render**, **Render and save…** and **Open in Blender…** use. The preview
window's **New scene from this view…** saves that view as a scene of the drawing (IngeTrazo's saved view, with the
drawing's layers, section and style as they are; one undo step) to come back to it or render it later. The model and
materials a render uses are still the drawing's current ones, whatever Follow changes says.

**Quicker export of a big model**: while the model file is written, the quick path of
`fast_export.py` triangulates convex faces with plain floats (the same triangles as IngeTrazo's function,
which still takes every concave or holed face) and the cyclic garbage collector sleeps (it walked millions of
live objects for nothing). On the 588 000-face test model the export went from 33.5 s to 26.7 s.


## Proxies

A **proxy** is a light stand-in in the drawing (an envelope, a box…) for a heavy model — a tree, a sofa, a car —
whose full model is kept in an `.igz` of its own. The Components manager inserts models this way
(**As proxy**), and so does the [Proxies](https://github.com/PESI3D/ingetrazo-proxies) extension
(Create Proxies…); Render Studio reads their data (`group.ext["proxy_tool"]`) and renders the **full
models**, with nothing to do before the render:

- every proxy showing its stand-in is left out of the model file, and its original is written once
  to a `.glb` kept in a cache (`render-studio/proxies` beside Blender's work folder) and reused
  until the original file or the proxy's paint changes;
- Blender imports each original **once** and places it with a collection instance at every
  placement: a hundred trees cost one tree in memory and nothing in the export, also in the live
  view;
- the original's materials go through everything the model's do (material settings, texture sets,
  finishes, white model);
- the file is looked for relative to the drawing first (a project folder moved as a whole), then
  where it was written; a proxy whose original is missing is rendered as drawn, and the status line
  names it. Hidden proxies and proxies on hidden layers stay out, as any object; a proxy showing its
  original is rendered as the model it is.

Lights placed inside an original are not read while it is a proxy (place them on the proxy itself).

The Components manager also turns objects already in the drawing into proxies from the right-click
menu (Make proxy, Show original, Show proxy, Open original in a new tab).

## Settings in the document

The panel's settings are saved in the IngeTrazo document (a moment after each change, one undo
step per pause, and only when something changed): `scene.plugin_data["render_studio"]`, saved in
the `.igz`. Tabs and reopened files show their own; undo and redo move them. The format is
meant to be read by other tools, such as IngeTrazo's own Blender render (its Render tab does not
apply them yet: that needs a change in IngeTrazo):

```
plugin_data["render_studio"] = {
  "materials": { "<material name>": { …render settings of that material… } },
  "lights": [ { "id": "a1b2c3d4", "name": "", "type": "point",   # point spot area sun
                "on": true, "pos": [x, y, z], "dir": [dx, dy, dz], "spin": 0.0,
                "unit": "lm", "power": 800.0,                      # lm or W; a sun: W/m²
                "kelvin": 2700, "color": [r, g, b],                # kelvin null: color is its own
                "radius": 0.05, "spot_angle": 40.0, "spot_blend": 0.25,
                "shape": "square", "size": 0.6, "size_y": 0.6, "spread": 180.0,
                "sun_angle": 0.53, "shadow": true, "ies": "",
                "profile": null } ],   # or {"beam": 36, "field": 60, "peak": 0, "up": 0, "oval": 1.0} (Cycles)
  "settings": {
    "version": 1,
    "look": "clear",            # clear partly_cloudy golden_hour overcast white_model interior night
    "engine": "eevee",          # or "cycles"
    "quality": 1,               # 0 draft, 1 medium, 2 high
    "width": 1920,              # pixels; the height follows the 3D view
    "sliders": { "exposure_bias": 0.0, "clouds": 0.25, "sun_scale": 1.0,
                 "warmth": 0.0, "saturation": 1.06, "vignette": 0.16 },
    "hdri": null,               # or {"path": "...", "rotation": 0..360, "brightness": stops, "light": true}
    "backdrop": null,           # or {"path": "...", "fit": "fill"|"fit"|"stretch", "brightness": stops}
    "output": { "size": "view", # view, hd, fullhd, qhd, uhd, square, portrait45, story, a4, a4p, a3, a3p,
                                # a2, a1, custom
                "height": 1080, "dpi": 300,
                "format": "png",          # png jpeg png16 tiff16 exr
                "jpeg_quality": 92, "transparent": false }
  } }
```

Lights on an object are in that group's own data, `group.ext["render_studio"] = {"lights": [...]}`, in
the same format with `pos` and `dir` in the group's axes. `render_studio/lights.py` reads and cleans them
(no Qt, no Blender).

Settings added since that format was set (the finer ones of the Expert page) go in `settings["fine"]`, by the keys of
`render_studio/params.py`, and only when they are not at their default, so a drawing that never touches them is saved as
before. A scene of the drawing can hold its own copy of `settings` (IngeTrazo's per-scene extension data, `core/scene_extras.py`).

`render_studio/settings_store.py` reads and cleans it (unknown looks fall back, numbers are
clamped) and has no Qt dependency.


## Tests

- `tests/test_opacity_offline.py` checks the transparency in the model (reach, undo, the editor); `tests/test_opacity_e2e.py` goes IngeTrazo → GLB → real Blender and checks the floor shows through (needs `BPY_PYTHON`).
- `tests/test_water_editor_offline.py` checks the water controls of the editor.
- `tests/test_relief_bpy.py` renders a brick wall and a pool with a REAL Blender (the `bpy` module, `pip install bpy`) with and without relief and checks the height map and the difference; skipped when `bpy` is missing.
- `tests/test_cube_preview_offline.py` checks the cube preview (picture, tile, colour, polish, metal, relief, glass, glow) and its wiring in the editor.
- `tests/test_live_blender_offline.py` runs the live view with a real Blender (house on a lawn) and times the
  quick image, the draft, frames while orbiting, a material edit, edits in a row, a change of look (same Blender,
  model kept) and of the model.
- `tests/test_live_offline.py` runs the live view against a stand-in for Blender (`tests/fake_blender.py`, same protocol): first draft, camera moves, model/look changes, a final render, switching off.
- `tests/test_doc_settings_offline.py` checks the settings kept in the document.
- `tests/test_materials_list_offline.py` checks the material list (faces, groups painted whole, nested, registry).
- `tests/test_texture_swap_offline.py` changes a material's picture on loose faces, nested
  components and painted objects, and checks placement, proportions, tint, undo and save/reopen.
- `tests/test_help_offline.py` checks the help against the code.
- `tests/test_grass_sets_editor_offline.py` checks the Grass type in the editor (height and density sliders,
  presets, cube preview) and how the editor shows a picture's texture set.
- `tests/test_preview_offline.py` checks the preview window without Blender: zoom and pan (wheel, drag, double click, keys,
  kept across frames of other sizes), its three states and what each shows, the retouch sliders, and the panel's value
  labels and hints.
- `tests/test_workflow_blender_offline.py` runs the workflow with a REAL Blender: preview, Render, retouch and save, Back to
  preview, Render and save… (PNG, JPEG, cancelled dialog), Cancel, and closing the window during a render.
- `tests/test_detect_offline.py` checks the names recognised (and the look-alikes that are not), the editor's
  ◦ mark and note, and the render job.
- `tests/test_shown_controls_offline.py` checks which controls the editor shows for each type, picture and
  texture set, and the panel's check of a Blender chosen by hand.
- `tests/test_grass_blender.py` renders a lawn with a real Blender (EEVEE and Cycles): the blades grow on the lawn
  only, take its picture's colour where they stand, follow the height slider and leave the model's mesh alone.
- `tests/test_pbr_offline.py` (plain Python) finds texture sets by manifest and by the two libraries' names,
  refuses manifest entries that leave the picture's folder, and collects the model's pictures.
- `tests/test_pbr_job_offline.py` writes a job with the panel's own code and IngeTrazo's own GLB (a set on a
  loose face and one on a tinted, painted group); given `blender.exe` it renders it and checks Blender found both.
- `tests/test_pbr_blender.py` runs in Blender (`blender -b --factory-startup --python tests/test_pbr_blender.py --
  <repo> <render_scene.py> <out dir>`): two small sets (Poly Haven and ambientCG style) rendered with and without
  them in EEVEE and Cycles, the nodes checked, and a DirectX normal map shown to render like the OpenGL one.
- `tests/test_lights_offline.py` checks the lights without Blender: the format and its cleaning, lumens and
  watts, aims and axes, IES files read and integrated, lights on objects (moved, turned, copied, every copy
  edited, hidden), every edit undone and redone, the Render tab's lights edited and converted, the Lights tab
  (kinds, fields, placing on a face, presets, Supr) and the render job.
- `tests/test_light_objects_offline.py` checks the lights that are objects of the drawing: made, moved, turned, copied, deleted
  and undone with IngeTrazo's own commands, their figure out of the render, earlier drawings untouched, and the shape of the light.
- `tests/test_lights_blender.py` runs in Blender (`blender -b --factory-startup --python tests/test_lights_blender.py --
  <repo> <render_scene.py> <out dir>`, or `python` with the `bpy` module): each kind becomes the right Blender light
  with the axes the viewport draws; a spot's lumens in its cone; an IES profile keeps the power and only shapes it;
  an area light faces where it is aimed; EEVEE renders them all.
- `tests/test_proxies_blender.py` checks the proxies: the job lists each original once with its placements
  (not the hidden one; the one without its file is named and rendered as drawn), the stand-ins are out of the
  model file, the drawing is left as it was, the cached `.glb` is reused and a new paint makes a new one; with a
  Blender (`<blender.exe>` or `bpy` as the 4th argument) the picture shows the originals at both places.
- `tests/test_lights_job_offline.py` goes from IngeTrazo to the picture: a lamp post component (copied) with a spot,
  a free area light, a night look; given `blender.exe` (or `bpy`) it renders and checks where the ground is lit.
- `tests/test_sun_output_offline.py` checks the Sun tab (IngeTrazo's own date, hour, zone, place and north,
  each one undo step; the job's sun; the readout and the look's note; the preview keeps its model) and the
  Output tab (every kind of size, formats, the document, the job's final file, a transparent sky in the
  window, saving as rendered and every render).
- `tests/test_output_job_offline.py` renders with a real Blender (or `bpy`): a size of its own, a transparent
  sky (alpha, same exposure), a 16-bit PNG, a 16-bit TIFF and an OpenEXR (float, linear).
- `tests/test_offline.py` writes a job with the panel's own code and
  renders it with Blender. It then adjusts and saves the image in the image
  window, without IngeTrazo running.
- `selftest.py` runs inside a real, separate IngeTrazo. Start it with
  `RENDER_STUDIO_SELFTEST=<config.json> ingetrazo --new-window`. It
  renders every look through the Render button code, saves the pictures
  and quits without saving.


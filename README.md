# Render Studio for IngeTrazo

Photographic renders from IngeTrazo: pick a look, watch it in a live preview you can zoom and
move, press **Render**, then fine-tune the picture without rendering again.

It drives the same Blender that IngeTrazo's own Render tab uses (Blender
4.2+; tested with 5.3), with IngeTrazo's scene script plus
`blender/studio_scene.py` for the look.

When IngeTrazo finds no Blender, the panel says so at the top: a path box with **Browse…** (a
macOS `Blender.app` is fine), a link to blender.org's download page and, on Linux packages
(Flatpak, Snap), the exact install command. The chosen program is asked for its version (4.2 or
newer) and saved under IngeTrazo's own key (`render/blender_path`), so the Render tab uses it too.
**Open preview…** stays off until there is one.

Render Studio speaks every language IngeTrazo does: English, Español, Català, Português (Brasil), 简体中文, 正體中文, Italiano, Bahasa Indonesia, Français, Deutsch, Polski, Русский, Tiếng Việt, ລາວ, ไทย, 日本語, 한국어, Українська, العربية, Български and Türkçe. It follows the language chosen in IngeTrazo; a text without a translation shows in English.

## New in 0.36.0

- **Video** (Output tab): the camera glides from one ticked scene to the next, with the times of IngeTrazo's animation, and Blender renders an MP4. A cancelled video goes on where it was.
- **Water motion**: an optional gentle ripple in videos. With it on, the pauses are rendered too.
- **Time estimate**: three frames are rendered first; if more than 5 minutes remain, it says how long and asks whether to go on.
- Videos denoise on the graphics card: about three times faster at very large sizes.
- The **Grass** ground type grows blades by itself.

## New in 0.35.0

- **Aperture (f-stop)** (Expert, Main ▸ Camera): 0 is *Automatic* (the *Depth of field* amount works it out, as before); a number sets the lens's
  aperture, also with depth of field at 0. Small numbers blur more; at the distances of a building a real lens (f/1.4 and up) blurs very little, so the
  slider goes down to f/0.1.

## New in 0.34.0

- **Public API for other extensions** (`render_studio.api`, see `docs/API.md`): a versioned, documented entry point (`API_VERSION`, `capabilities()`,
  `find()`) so other extensions no longer depend on Render Studio's internals. Nothing changes for the user.

## New in 0.33.0

- **X-ray surface** (*Style ▸ Surface ▸ X-ray*) and a factory **X-ray** preset: every material turns see-through by viewing angle, so faces seen head-on
  nearly vanish while profiles and wall thickness stay visible (**Profile opacity**), with outlines on. It only changes the temporary Blender
  scene: the document's saved materials are never touched, and switching the preset off leaves everything as it was.
- **Host mode for the preview window** (API v1, see `docs/host-api.md`): another extension can open the same window with its own button instead of
  *New scene…*, *Save image…* and *Capture*, navigation locked (a padlock unlocks it) and changes undone when the window closes unsaved.

## New in 0.31.1

- **Outlines through glass.** The lines of what is behind a pane of glass are drawn too, fainter the more opaque the glass
  (**Style ▸ Outline ▸ Outlines through glass**, on by default; it is also in the Expert page).
- **Outlines in the PSD and as an SVG.** With **Output ▸ Layers ▸ Outlines** ticked, Save image… also writes an SVG of the
  outlines (vectors) beside the picture and, with the PSD, adds them as its top layer, with its own transparency, in the
  style the window's controls say. The box is off when the style draws no outlines.
- **PSD layers from the final render itself** (no second render): sky, emission, glass, direct light, bounced light and
  reflections that stack back into the picture exactly, plus, hidden, the ambient occlusion, the depth and a folder of
  masks, one per material. The layers ticked in **Output ▸ Layers** are the ones the window retouches and the PSD keeps.
- The **Light** retouch in the window reuses the PSD's own render (no render of its own) and keeps working when the
  picture has glass.
- **Line extension** is measured where the lines are, not at the middle of the model's box: a model with a long arm (a row
  of pillars to the horizon) no longer shrinks it to a few pixels.
- **Irregular stroke** is the name of that control everywhere (it said *Hand* in the picture's window and in Section).
- New texts translated into the 20 languages.

## New in 0.31.0

**Post-processing: retouch a finished picture without rendering again**

- **Distance** card in the picture's window: fog, depth of field, a sharp zone and a new sky from the render's own
  distances. A **Focus** button picks what stays sharp with one click on the picture.
- **Material** card: click a material in the picture and change its hue, saturation, exposure and warmth, only where
  it shows. Glass can be picked too.
- **Light** card: the direct light (shadows), the bounced light (Cycles) and the reflections, each from 0 to ×2.
- Everything is quick, even on big pictures: above 3000 px the extra renders and the masks are made at half size, and
  the sliders skip values when a retouch is slow.

**Export: the layers of the picture, to edit in GIMP, Krita or Photoshop**

- Output tab, new group **Post-processing layers**: tick what to keep (Distances, Materials, Light, Ambient occlusion)
  and **Save a PSD with these layers**. The PSD is 16 bits and comes from the same render as the picture, without a
  second one.
- Visible layers: sky, glass (Cycles), emission, direct light, bounced light and reflections, which stack back into the
  picture exactly. Hidden layers: ambient occlusion (Multiply), depth and a folder of masks, one per material.
- Tested with GIMP 3.2 and Blender 5.3; Krita and Photoshop have not been tried.
- **Transparent sky** now has its icon, and the 16-bit formats can save the PSD layers too.

**Camera, sky and background**

- The Camera group has a **Focus** button and an **Auto** one (the focal point back to the middle of the view); the
  focal point slider only shows once there is one. The depth of field means the same blur at any focus distance.
- The stars are now behind the clouds and are reflected in the sea; on overcast days the clouds are greyer underneath.
- **Same background as the style**: the 360° panorama of IngeTrazo's Styles (Background ▸ Panorama) and Render Studio's
  are the same one, in both directions. The «use a photo of mine as background» link of Horizon is replaced by it.
- **Get Blender with one click** (the «Blender is needed» box and a Blender group in Expert).
- Highlights and the white balance in kelvin (0.30.5.1 of the copy that comes with IngeTrazo), and the live view sends
  Blender only what changed.
- All the new texts are translated into every language of IngeTrazo (machine translation, not reviewed by native speakers).

## New in 0.30.5

- **Everything in the copy that comes with IngeTrazo 0.6.5**, so installing or updating from the extension manager takes
  nothing away: the panel is built when first needed (a quicker start), the menus under the Render and Save picture
  arrows read in the interface language, the drone photo and the base map go to Blender, the panel and the window wear
  IngeTrazo's theme, and it is shown as «Render» there. (Thanks to Marco Sumari.)
- White clouds under the new day sky, as in 0.30.4.

## New in 0.30.4

- **White clouds again.** With the next IngeTrazo (the one whose day sky lights the model differently from what the
  camera sees) the clouds came out dark grey. The same change affected the horizon haze of the ground and the
  illuminance (lux) calibration.

## New in 0.30.3

- **Integrated AMD graphics no longer hang the live view.** On a Radeon 780M, 680M, 890M, Vega... Cycles through HIP
  could crash the graphics driver and the whole desktop session. They are no longer counted as a graphics card, so
  *Automatic* picks EEVEE there, which runs fine. Discrete cards (RX, PRO, VII) are counted as before.
  `INGETRAZO_BLENDER_IGPU=1` counts the integrated card anyway. (Thanks to Marco Sumari.)

## New in 0.30.2

- **Leaves are recognised by name** (foliage, leaves, fulles, hojas, feuillage, Blätter…) and get the new
  **Foliage** preset, where the light comes through them.
- **Ready for the next IngeTrazo:** big models, exported with their copies shared, no longer trip on the new
  arguments IngeTrazo's model writer takes.

## New in 0.30.1

- **Camera from Photo scenes render with their photo.** Coming to such a scene sets the background to *Fixed
  picture* with the matched photo (once; you can change it afterwards), and the render takes the frame's own angle
  of view and shape, so the picture lines up with what the 3D view shows. This also holds for any view with a frame
  set in Camera Settings.
- **Settings per scene** (needs an IngeTrazo with per-scene extension data,
  [ingelibre/ingetrazo#1809](https://github.com/ingelibre/ingetrazo/pull/1809)): making or updating a scene keeps
  the panel's settings in it, and showing the scene puts them back. Limits: a scene made before only gets them after
  **Update**; the settings are kept for the panel as a whole (look, background, ground, output...), not for
  materials or lights, which stay shared by the drawing; sheets and video exports do not change the panel. In an
  older IngeTrazo nothing changes: one set of settings for the drawing.

## New in 0.30.0

- **Materials window redone.** The list follows the model's selection when it opens; the settings are cards, with an
  **Expert** page where every setting has an **eye** that says whether it also shows in the main page. New fine
  settings: refraction index, varnish, sheen, relief height, roughness range, occlusion strength, tone variation,
  translucency, **Break the repetition**, and a **Foliage** type.
- **Lights window redone** in the same style, with its own Expert page.
- **Rendered samples**: the chosen material on a sphere (grass grows on it) and the chosen light in a small room,
  rendered by Blender in the background (EEVEE). They have a light of their own, so they can differ from the final
  render.
- **Edit in Blender** for a material gives the same finish as the render, on a sphere with true-size UVs, with the
  camera and the live view ready.
- **Panel**: labels above the fields; a drawing opens on the Main page with the groups folded (all but the presets);
  groups work as an **accordion** (it can be switched off); the Expert search stays at the top.
- Renders are saved as `renderStudio-date-time`.
- Fixed a crash that could close IngeTrazo some time after using the extension, and the empty box of the light's
  power unit.

## New in 0.29.0

- **A simpler panel.** Every group is a card with its icon, which folds away, with flat buttons. There are no *Advanced*
  folds: the finer settings are on the **Expert** page.
- **Expert mode** (button at the top of the tray) adds a page with every setting, with a search box, a mark and a reset
  for what is not at its default, and an **eye** that says whether the setting shows in its own page. The eyes make a
  layout you can save under a name. The **+** on a card opens that group there, with Expert mode on or off.
- **Style**: **Surface** (real materials, one colour or material, none, light analysis), **Outline** and **Finish** are
  three separate choices, so they combine (a watercolour of the white model, hand-drawn lines on the real materials).
  A paper or canvas **texture** can go over the whole picture.
- **Environment**: five **light** buttons (sunny, cloudy, golden hour, night, interior); **Shadows** for every style
  (as rendered, a colour, lines, cross-hatching or dots, with an optional outline); a **transparent** background and a
  **plain colour** one, both with the floor's shadows.
- **Presets** are a gallery with thumbnails, seven built in; they are `.rspreset` files that carry their pictures.
- **Section**: the cap's material is picked from a grid of the drawing's textures; hatching and cap outline have the same
  line settings (thickness, colour, hand, ink), with a preview; the light in the cut is two large buttons.
- A **toolbar**: panel, preview, sync camera, sync changes, update, materials, lights and the Library.
- **Preview window**: move the camera with the mouse as in the 3D view, with its bar at the top (sync switches, preview
  quality, new scene, save, capture); the picture on screen can be saved or copied; a checkerboard shows transparency.
- **Automatic** engine: Cycles when Blender finds a graphics card for it, else EEVEE. **Two-point perspective** renders.
- The mouse wheel changes only a field you have clicked.

  ![Interface](docs/render_studio_cataleg.png)

  
  ![New panel. Simpler. Pretier](docs/cloud_shots.png)

  <img width="302" height="73" alt="image" src="https://github.com/user-attachments/assets/1fc39717-09a4-41f9-b33b-dd2fa048a1a0" />
  
  ![Preview window. Move inside the Rendered View](docs/top-dark-narrow.png)

  
  ![Render window. Easy post-procesing image](docs/top-final.png)

![Looks](docs/looks.png)

## Looks

| Look | What it does |
|---|---|
| Clear day | Physical sky, sun coloured by its height, a few clouds |
| Partly cloudy | More cloud, softer sun |
| Golden hour | Low warm sun (7°), long shadows, punchier contrast |
| Overcast | Soft sun through full cloud cover, low contrast |
| White model | Every material white (study model), neutral finish |
| Interior | Exposed for the room, window allowed to burn out; switches to **Cycles** (EEVEE can't fill a window-lit room) |
| Night | Moonlight kept dark, stars and moonlit clouds; the document's lamps glow (light bloom) |

Every look shares:
- **Automatic exposure.** A quarter-size pre-render is metered, with a
  centre-weighted average and highlights protected.
- **AgX** tone mapping with white balance.
- **Distance haze.** The ground fades into the horizon sky.
- **Albedo capped at 80 %.** Paper-white surfaces don't glow under a path tracer.
- **Finish.** A light saturation and vignette pass in Blender's compositor.
- **EEVEE gets a ground below the horizon in its world.** Its reflections
  and the light bounced off the ground then match Cycles.

## Materials

**Materials…**, on the panel or in the menu, opens a simple material
editor. The list shows the materials used in the model.
It opens on the material of the selected face or group.

![The materials window: a grass material, with its picture, tile size, type, roughness, grass height and density](docs/materials_grass.png)

For each material you can:
- start from a preset: matte plaster, satin paint, gloss lacquer, polished
  stone, concrete, brick, varnished or raw wood, fabric, brushed metal,
  chrome, clear or frosted glass, water, or a light panel;
- set its **type**: generic, glass, water, glowing, grass or foliage;
- adjust **Roughness**, **Metal**, **Relief** and **Glow**, each with an optional map.

Relief comes from the material's picture when it has one (mortar joints,
wood grain), otherwise from a fine grain. With the picture, the **Relief** slider is the height of the relief, up to 3 cm from black to
white, at full strength. The picture is first turned into a smooth height map (reduced to at most
1024 px, blurred, stretched to use the whole range, inverted and given contrast if asked): used
raw, its grain became noise and a joint a pixel or two wide gave only a thin outline (0.5.x to
0.7.0 did that; 0.7.1 only made it stronger). It shows where the picture changes clearly; for
gentle changes (wood grain) raise the map's contrast or use a height map. A glowing material lights what
is around it, and the exposure meter ignores it, so it doesn't darken the
picture.

### Transparency

The **Transparency** slider (0 = opaque, up to 95 %) sets how much light the material lets
through, **in the IngeTrazo model itself**: the opacity of the registry material, of every face
that wears it (nested components included) and of every object painted whole, as one undo step.
The 3D view shows it and so does the render, because the render reads the same value (a see-through
water shows the floor below, tinted by the material's colour or picture). For **Glass** the slider
is also how much the refracting glass transmits. Choosing the Water or Glass type, or their presets,
gives a transparency to start with. (Before 0.9.0 the Water type only changed the finish, and a sea
texture painted opaque stayed opaque.) With «Change picture…» these are the only controls that edit
IngeTrazo's own material; every other setting only affects the render.

### Water

For the **Water** type, **Relief** is the height of the ripples and **Ripple size** their size,
from fine to broad waves. They follow the «easiest water in Blender» recipe: a 3-D noise (detail
16, roughness 0.442, scale 108.6 at the finest) turned into a bump (distance 0.1 at the maximum
relief) on the glossy surface, laid out in world metres so a ripple has the same size everywhere.
Fine ripples read as grain from far away; the default (0.8, about 7 waves a metre) reads as water
and makes the sun glint. Relief 0 gives a flat, mirror-like water. Materials saved before 0.8.0
keep IngeTrazo's own ripples until their settings are changed here.

### Rendered sample

The material editor shows the material on a **sphere one metre across**, rendered by a Blender that stays in the
background (EEVEE), with the render's own steps: maps, finish and grass included. It has a light of its own, so
the model's light and the final engine can differ. It needs Blender.

### Change the picture, in the model

**Change picture…** in the material editor replaces the picture of the material **in the
IngeTrazo model itself**, not only in the render: every face, component and object that wears
the material changes, in the viewport too, as one undo step. Each face keeps where its texture
was placed, and a colour tint is kept over the new image. **Keep proportions** makes the tile
height follow the new image's shape. The new image is copied into IngeTrazo's texture cache and
travels with the document. It needs a material that already has a picture. This is the one
control of Render Studio that edits IngeTrazo's own material; every other setting only affects
the render.

### Maps

Each setting can vary over the surface by following a map. The setting's
slider then scales the map. A map can come from:
- **Picture (B/W)**: the material's own texture in black and white. For
  example, a wood texture's grain for its roughness and relief.
- **Image file**: a roughness, metal or height map, or a mask for where it
  glows. Relief also takes a **normal map**.

Every map can be **inverted** and given more **contrast**, and a small
preview shows what the render will read. Map files follow the picture's
own size and placement. On a material without a picture, they tile at the
**Map image size**.

![Maps](docs/maps.png)

The settings are saved in the document, one undo step per change. **Back
to automatic** returns the material to IngeTrazo's own finish. Map files
are linked by their path, not embedded in the document.

### Grass

A material of type **Grass** grows blades of grass on every face that wears it, **in the render only**
(the model stays flat). **Grass height** sets how tall they are (1–60 cm); the **Lawn** (6 cm) and
**Tall grass** (30 cm) presets start from there. In Blender they are tufts of a few bent blades
scattered by geometry nodes over the faces of that material (instanced: a lawn costs little memory),
upright, turned and sized at random; their colour is the material's picture read at each tuft's UVs,
else its colour, darker at the root. Short grass gets 260 tufts per m², taller grass fewer and bigger;
past 250 000 tufts in one render the whole lawn is thinned (the log says by how much). The job carries
it in the material's settings: `{"type": "grass", "grass_height": 0.08, "grass_density": 260}`.

**Grass density** (0.11.0) is the tufts per m², 20–2000 (800 before 0.27.0; Lawn preset 260, Tall grass 90). The slider is finer at the low end, where the usual values are (the value goes as the slider's position squared). The live
view grows the same grass as the render (before 0.11.0 it had a third of it). A material saved
without a density gets the old automatic one for its height. Past 600 000 tufts in one render the
whole lawn is thinned, and Blender's log says by how much.

### Material files (.igmat)

**Save material…** writes the chosen material to an `.igmat` file, IngeTrazo's own material file: a single ZIP with the
colour or picture, translucency, finish and tile size, and the picture itself inside, so the file can be moved, shared and
opened in any drawing. **Load material…** brings one back into the drawing under a name of its own (a name already in use
gets a number: `Brick (2)`), as one undo step; nothing is painted.

Render Studio's own settings for the material travel in the same file, under the material's `render_studio` key, and the
pictures of its maps in `rs-maps/`: type, roughness, metal, relief, glow, ripples, grass height and density, and every map.
IngeTrazo itself opens the same file from **Import…** and **My materials** in its Materials palette; it takes what it knows
(colour or picture, translucency, finish) and leaves the render settings aside, and saving it again from there drops them.

- **Load** also reads SketchUp's `.skm` material files (their colour or picture and tile size; they carry no render
  settings) and the older `.rsmat` files of Render Studio 0.26 and before (JSON with a folder of pictures beside it). A file
  with several materials brings them all. Export to `.skm` is not offered: IngeTrazo does not write that format yet.
- An IngeTrazo older than 0.6.3, which has no `.igmat`, still writes `.rsmat` (the dialogs say so).
- The same material gives the same bytes every time it is saved.

### Recognised by the name

A material with no settings of its own whose name, or its picture's file name, says what it is gets
that preset, in the editor and in the render job (`materials.detect_preset` / `with_detected`):
**Water** (aigua, agua, água, water, wasser, eau, piscina, pool, mar, llac, lago, estany…),
**Clear glass** (vidre, vidrio, glass, glas, cristal, verre…), **Tall grass** (herba alta, hierba
alta, tall grass, prat, prado, meadow…), **Lawn** (gespa, césped, grass, herba, lawn, rasen,
pelouse…) and **Light panel** (llum, luz, LED, neon, làmpada, lámpara, emissive…). Whole words or
word starts, camel case split («WaterBlue»), short words must end there (Mar ≠ Marbre, Glas ≠
Glasur, Led ≠ Ledge). The list marks such materials ◦; the editor shows the preset with a note and
writes nothing until a setting changes (then ●). The model's transparency is left alone.

### Only what matters is shown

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

![Material editor](docs/material_editor.png)

![Materials](docs/materials.png)

## Lights

The **Lights…** button of the panel (also **Render Studio lights…** in the menu) opens a window of its own, laid out like
the materials one: the list and the adding on the left; on the right a rendered sample of the chosen light (a sketch
when there is no Blender) and its basic settings in cards (name, kind, power, colour, beam or size, shadows). The
**Expert** page has every setting (bulb size, soft edge, exact place and aim, IES profile, the lights on objects),
each with an eye to show it in the main page too. *Edit in Blender…* (see [Edit in Blender](#edit-in-blender)) is for experts.
It places lights for the render, of
the four kinds Blender has, and draws them in the 3D view: a bulb, a spot's cone, an area light's outline
and the way it faces, a sun's rays; in their colour, grey when off. The Select tool picks them and Supr
deletes them.

| Kind | Settings |
|---|---|
| Point light | power, colour, bulb size (soft shadows), IES profile |
| Spot | the same, beam angle and soft edge, aim |
| Area light | square, rectangle, disc or ellipse; width, length, turn, spread (Cycles), aim |
| Sun | strength in W/m², colour, disc size, direction |

- **Adding**: **+ Point / Spot / Area / Sun**, or a ready-made light (candle, bulbs, downlight, track spot,
  street lamp, floodlight, LED panel, fluorescent tube, LED strip, window fill, ceiling disc, moonlight), then a
  click in the 3D view (snapped). On a face a bulb sits 10 cm off it, and a spot or an area light shines away
  from it: a downlight clicked on a ceiling hangs under it and shines down. A sun is added at once.
- **On an object**: with **On the object clicked** the light goes on the group or component clicked, in its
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
- **IES profiles** (point lights and spots, Cycles only): the profile shapes the light and the power set
  stays the total. The extension reads the `.ies` file, integrates its lumens, and scales Cycles' IES node
  by 1 / (0.070665 × mean candela): 0.070665 is what Cycles 5.3 gives per candela, measured and checked by
  `tests/test_lights_blender.py`.
- **The Render tab's lights** are listed too (dashed in the view) and rendered once; here only what that tab
  knows can change. **Make it a Render Studio light** moves one here in one undo step.
- Every change is one undo step; the preview follows the lights.

![Lights tab](docs/lights_tab.png)

## Sun

The **Sun** tab sets where the model is and the date and hour of the sun. Render Studio keeps no sun of
its own: it edits IngeTrazo's (the Shadows panel's `scene.shadows`, the location `scene.georef`, the north),
so the 3D view's shadows, the Render tab and Render Studio show the same sun. Each change is one undo step.

- **Latitude, longitude**, typed or chosen on a map (**Map…**): it becomes the model's location (the map and
  the terrain follow it too). **North**: where true north lies; the shadows turn, the model does not.
- **Date**, with **Spring**, **Summer**, **Autumn** and **Winter** (the equinoxes and solstices as the site lives them: summer is December in the south);
  **Hour** on a slider, with **Morning** (sunrise + 1 h), **Noon** (solar noon) and **Evening** (sunset − 1 h); the **time zone**
  (from the longitude, or a real one); **Shadows in the 3D view**.
- **The sun then**: its height, where it comes from, how long the shadows are; and what the look does with it
  (Golden hour lowers it to 7°, Overcast and Night have none, a 360° background that lights the scene brings
  its own).
- The live preview gets the new sun without exporting the model again (nor for a light's change).

![Sun tab](docs/sun_tab.png)

## Output

The **Output** tab sets the final picture's size and its file (kept in the document, `settings["output"]`).

- **Size**: the 3D view's shape from a width (as before), a ready size (HD, Full HD, QHD, 4K UHD, square,
  4:5, 9:16, A4 to A1 at the print resolution) or a size of its own, with **Keep proportions** and **⇄**
  (landscape ↔ portrait). The camera keeps the view's height; the sides follow the picture's shape, and the
  preview frames the same picture. The line under it gives pixels, megapixels, proportion and print size.
- **Format**: PNG and JPEG (its quality) keep the preview window's retouching. PNG 16 bits, TIFF 16 bits and
  OpenEXR (32-bit float, linear light) are written by Blender beside the PNG the window reads (`render-final.*`)
  and saved as they are: **Render and save…** saves that file, and **Save image…** offers it beside the
  retouched PNG and JPEG.
- **Transparent sky**: the sky is left transparent and the ground and the model stay, to put another sky
  behind. It is switched on only for the final picture, after the exposure is measured with the sky
  (measured: the same exposure as the opaque picture). The preview window shows it over a checkerboard and
  keeps it when saving a PNG; a JPEG gets white.
- **Save every render**: each final render is also saved in a folder of this computer, named from
  `{document}`, `{look}` and `{date}`.

![Output tab](docs/output_tab.png)

## Section

Render Studio renders what the drawing cuts: both the active **section plane** (the Section tool) and the active **section box**
(IngeTrazo 0.6.3: a box that cuts with its six faces), together or on their own. IngeTrazo only clips them on screen, so Render
Studio cuts the meshes in Blender, proxies included, in the live view, in the final render and in the scenes you render in bulk.
A box is six cuts one after the other, so the caps end where the box does. With no plane or box active the tab says so and the
render shows the whole model; with Section Cuts switched off in IngeTrazo nothing is cut.

The **Section** tab starts with a list of **the sections the drawing holds**, the section planes first and then the section
boxes, each as IngeTrazo keeps it:
- **Tick** the one that cuts; untick it to see the whole model. A plane and a box can cut together, but only one of each kind: ticking
  one takes the cut off the other of its kind. A plane is listed by its name and its letter (*Longitudinal (A)*), a box by its name
  or its number.
- **Rename…** (or a double click on the row) gives the chosen section a name of its own; a plane keeps its letter. An empty name goes
  back to the letter or the number.
- **Delete** takes the chosen sections out of the drawing (choose several with Ctrl or Shift).
- Each is one undo step of IngeTrazo itself (Ctrl+Z brings back a deleted section, in its place), and the 3D view, the sheets and the
  live view follow, because they are the drawing's own sections. The list follows the drawing too: a section placed with the Section
  tools joins it.
  In IngeTrazo 0.6.3.2 the 3D view can still show the model cut for one frame after a section is unticked (it shows whole as soon as
  it is repainted: fixed in [ingelibre/ingetrazo#1590](https://github.com/ingelibre/ingetrazo/pull/1590)); the render and the live view
  are not affected.

It then sets how the cut looks:
- **Close the cut with a face**: a flat cap. It can be made of a **material of the drawing** (concrete, plaster…: it takes the
  material's picture, repeated at its real size, its finish and the settings of the material editor; without a material the cap is
  plain grey), a **flat colour**, a **hatch pattern** (diagonal lines, cross hatch, grid or dots, with their colours and the spacing
  in centimetres) or **like the drawing** (the fill IngeTrazo itself gives that cut: the plane's or the box's own, else the style's
  Section fill). A material that no face of the model wears has no picture in the render: only its colour. Walls keep their holes,
  so a room shows as a room.
- **Outline of the cap**: its colour and thickness. A ruled, always straight line round every cut wall and slab, apart from the
  model's own outlines; in the finished picture it is a vector line you restyle in the side panel until you save.
- **No shadows on the cap**: it neither casts nor receives them, as a drawn section.
- **Light**: *open*, the removed part is gone and the light enters the cut; *blocked*, it stays out of the picture but still casts
  shadow and bounces light, so an interior is lit as in the real building (Cycles; EEVEE may show it).
- Meshes that are not closed get no cap (a single surface has no section to fill).
- Kept in the document under `settings["section"]`.


## What is hidden

Whatever is hidden in the drawing stays out of the render and of the preview, and out of the model
file sent to Blender (so it is smaller and exports faster): objects hidden inside other objects,
objects on a hidden tag, and faces hidden with Hide. IngeTrazo's own export only left out the
loose faces and the top-level objects.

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

![Proxies: envelopes in the drawing, full models in the render](docs/proxies.png)

## Background: 360° panorama or fixed picture

The **Background** group of the Settings tab chooses what is seen behind the model: **Sky of the look**,
a **360° panorama**, or a **Fixed picture** (one flat image that stays put when the view turns; the look keeps
lighting the model). The picture can **fill the frame** (cropping), show **whole** (the look's sky around it)
or be stretched. If the Output tab leaves the sky transparent, no background shows (the panel warns).

### 360° panorama (HDRI)

Any equirectangular image (.hdr, .exr, .jpg) as the world:
- **Lights the scene** (on): the image lights the model, and its sun casts
  the shadows. The look's sky and sun are replaced; its exposure and
  finish stay.
- **Lights the scene** (off): the look lights the model, and the image is
  only what the camera sees behind it.
- **Rotation** turns the image, and **Brightness** sets it in stops.
- A JPEG/PNG panorama only paints its sun (clipped to white), so the whole sky would light the
  scene with its blue and cast no shadow. The extension finds the brightest spot of the image and
  puts a sun there, with the spot's colour, following the rotation. An .hdr/.exr already carries
  its real sun, so it gets none; an even overcast sky gets none either.
- The ground melts into the image's horizon, and shows the image's own ground (projected as a dome would,
  from an eye in the middle of the model): **Viewpoint height** is how high above the ground the image was
  taken (a street panorama about 2.5 m; a roof or a drone, more). Without it the ground would be the
  horizon row stretched in vertical stripes. Untick **Generated ground** (Look and light) to render
  without it: the model's own terrain, or the image's ground, shows. **Shadow on the floor** (on by default
  then) keeps the model's shadow on an invisible floor at its foot, with no ground and no material, in
  Cycles and EEVEE.

Blender's own eight HDRIs (CC0, Poly Haven) are offered in the list. They
are 1K: good light, but soft behind the model. For a sharp background,
choose a 4K or larger file, for example a free one from polyhaven.com.

![HDRI](docs/hdri.png)

![Night with the document's lamps](docs/night.png)

![Interior and live adjustments](docs/interior.png)

## Edit in Blender

For experts. *Edit in Blender…*, in the lights window and in the materials window, opens a Blender window and takes
what you save (Ctrl+S) back into the drawing, one undo step.

- **Materials**: the chosen material opens on a sphere made as the render makes it (its picture, its finish, its maps for
  roughness, metal or relief, the picture's adjustments and its texture set, all as nodes) (a grass material also with a patch of
  grass and its generator, a geometry-nodes group). Change **anything**: the whole material comes back and the render
  uses it **exactly as you left it** (a small `.blend` with its node tree is kept in the drawing; for grass, also the
  group that grows it and its tuft). While a material is edited in Blender, every setting of the Materials window is
  **locked**; *Unlock (back to the basic settings)* drops the Blender material and returns to them. Pictures are kept by
  their file path (a picture made only inside Blender is not kept). This is so for every material, preset or not.
- **Lights**: Render Studio's own free lights (not those on objects, not the Render tab's). You can move, turn and resize
  them, change power and colour, delete them and add new ones. A light that gets something Render Studio's light format has no place for
  (nodes, other settings of Blender's) comes back as a **Blender light** (a proxy): it stays in the list, tagged *Blender*,
  and the render uses it exactly as you left it. Its settings are locked but for its name and its place; *Unlock (back to a
  Render Studio light)* returns to a light of this window with the numbers it came back with. What Blender does not know (a light's temperature, its
  lumens, its IES file) is kept.

## Panel

`Render Studio…` in the extensions menu (or the toolbar's first button) opens the panel. Its pages are **Main**,
**Style**, **Environment**, **Section** and **Output** ([Output](#output)), and **Expert** with Expert mode on. Each group
is a card that folds with a click on its title (it is remembered). At the bottom: **Materials…** and **Lights…**, which
open windows of their own, **Preview** and **Capture** (the final picture; its arrow has *Render and save…*, *Render the
selected scenes* and *Open in Blender…*).

- **Render** reuses the preview's Blender when it can: with the preview open and up to date, the same engine and an ordinary PNG/JPEG,
  the final picture is made in the scene the preview already has (nothing is exported or built again: about four times sooner, and
  the same picture to within a level of 255). Panoramas, a transparent sky, deeper file formats, grass (a sparser draft in the preview)
  or a scene behind the panel go the long way. The **preview quality** (Fast, Normal, High: three buttons in the preview window and in the panel) sets how big
  and how clean the preview's pictures are.
- The **Style** page: how the picture is drawn. *None*, *White*, *Model* (a maquette: every object wears one material),
  *Light* (the lux each surface receives, in false colour with a scale), *Sketch* (pencil lines on paper: irregular stroke and the line extension, in centimetres of the model: 100 % is 50 cm; a ruler goes exactly that far past a corner) and
  *Watercolour* (wetness, edges, paper); every style can have **outlines** (thickness and colour). Outlines are not Blender's: Blender renders without lines and the app draws them from the model's own geometry, seen from the same camera
  (a depth buffer and every edge walked pixel by pixel, the engine of [Croquis for IngeTrazo](https://github.com/vicc3d/croquis-ingetrazo) by Victor Crespo, GPL-3.0-or-later,
  kept in `render_studio/croquis_engine`). On a model of 670 000 triangles that is about 4 s where Freestyle took 33 s. They are laid over the picture, wash and all.
  The lux, the paper and the watercolour are made on the finished picture, so the live view shows them too (slower). The live view draws the outlines on the quick and the
  refined images, not on a big model and not while the camera moves.
- **Main**: the five **light** buttons, the gallery of **presets** and the **quality** of the final picture;
- **Style**: **Surface**, **Outline** and **Finish**, the picture's corrections (exposure, warmth, saturation) and effects
  (vignette, **depth of field**, focused on the middle of the view, and **ambient occlusion**);
- **Environment**, in the order a person decides it, with everything in view (nothing is folded under *Advanced*; what has no meaning in the
  current choice is greyed or left out):
  **Sun and sky** — the sun's **date** and **hour** as two sliders (said once); its strength, the clouds (they wait, with a line saying
  why, when the background is not the look's sky), the stars and moonlight at night; and below, always in view, the **place** (latitude and longitude,
  or the map), the **north**, the **time zone** and the shadows of the 3D view. **Background** — the look's sky, a 360° panorama or a fixed picture,
  and only the controls of the chosen one: a panorama's image, *Lights the scene*, rotation, brightness and viewpoint height; a picture's fit and
  brightness. **Ground** — a **type** (the look's own, grass, asphalt, concrete, sand, snow, wet pavement), *Generated ground*, the shadow on the
  floor, a **material** on it (the model's or any other: one that nothing is painted with is made from its picture and settings) with its *Tile size*,
  colour, roughness, *Level*, *Ground radius* (the ground's own size: the haze melts it into the horizon over its outer two thirds, so it has no visible
  edge; Automatic is a very large ground) and, with a grass material, the *Grass radius* of the circle round the model (Automatic: the model's farthest
  point plus 10 m). **Horizon** — a skyline's type, *Peak height* (degrees), distance, shape and colour. **Fog** — thickness, where it starts, and the
  *Ground haze* (how far the generated ground goes before it melts into the horizon); the mist pass is mixed into the sky's colour. When the drawing has
  its own fog on (IngeTrazo 0.6.3, Styles › Fog) that one is the render's and the preview's: the same fade along the camera's axis, from its distance
  over its thickness, in its colour; the group's sliders wait until it is off.
  The sun's **date** and **hour** are two sliders always in view (the label says the season, and the part of the day). When the sun has set at
  the place, date and hour, a day look renders as a **night** (no sun: the night sky) and the **Stars** and **Moonlight** sliders appear (the
  moon's phase and place are not worked out: it is a free setting).
  The **Horizon** group adds a distant **skyline** — mountains, hills, a distant forest or a city — that hides the line where the generated ground
  meets the sky: layers round the scene that melt into the horizon colour with distance, cast no shadow and go dark at night (its height is
  an angle above the horizon; Advanced: the distance, the shape — a seed — and a colour of your own).
- **Section**: the **list of the drawing's sections** (tick the one that cuts, rename, delete); what cuts now (the active section **plane**, IngeTrazo 0.6.3's **section box**, both or none, or Section Cuts switched off); a box is six cuts, one after the other, so its caps end where the box does; the **outline of the cap** (colour and thickness: a ruled line, always straight, round every cut wall and slab, apart from the model's outlines; in the finished picture it is a vector line you restyle in the side panel, like the other outlines, until you save), whether the cut is closed with a cap, and what the cap is made of — a material of the drawing, a **flat colour**,
  a **hatch pattern** or **like the drawing** (the fill IngeTrazo itself gives the cut: the plane's or the box's own, else the style's Section fill) (diagonal lines, cross hatch, grid, dots, with their colours and spacing in centimetres) — and
  *No shadows on the cap* (it neither casts nor receives them, as a drawn section); **Output**, in this order: **Projection** (normal, *flat panorama* — a cylindrical picture where verticals stay straight, over the
  angle you choose — or *360° panorama*, equirectangular 2:1; both from the camera's place and rendered with Cycles), **Size**,
  **File** (format, transparent sky), **What to render** (the *current view*, or the *scenes* you tick) and **Save** (one
  folder and one name — `{document}`, `{scene}`, `{look}`, `{date}` — for a single render with *Save each render* and for the
  scenes, which are always saved there; the drawing goes back to its view afterwards). The general help button (?) is beside the tabs.

### Styles

The **Style** page changes how the whole picture is drawn, in the live view and in the final render:

<table>
<tr>
<td valign="top"><img src="docs/style_white.png" width="330" alt="White style: the model in white with outlines"><br><b>White</b>: every object white, with the sun's shadows.</td>
<td valign="top"><img src="docs/style_light.png" width="330" alt="Light style: the lux each surface receives, in false colour with a scale"><br><b>Light</b>: the lux each surface receives, in false colour, with its scale.</td>
<td valign="top"><img src="docs/style_sketch.png" width="330" alt="Sketch style: pencil lines on paper"><br><b>Sketch</b>: pencil lines on paper, with the hand and the line extension you choose.</td>
</tr>
</table>

## Preview window

One window to look at the scene and to make the picture, in three states:

- **Preview**: the live view (below), which you can zoom and move. **Render** makes the final picture with
  the panel's engine, quality and width (shown beside the buttons); **Render and save…** asks for a PNG or
  JPEG file first, renders, saves the picture exactly as rendered (no retouching) and returns to the preview.
- **Rendering**: the progress bar and **Cancel**. The live Blender is closed meanwhile. Closing the window
  does not stop the render: the picture opens when it is ready.
- **Final picture**: the render with the retouch sliders (exposure in EV, contrast, saturation, warmth,
  vignette: they change the picture instantly, nothing is rendered again), **Reset retouch**, **Save image…**
  (what you see, PNG or JPEG) and **Back to preview**.

The outlines of the picture have their own controls on the right (**Outlines of the model**, their colour, **Line thickness**,
**Hand**, **Line extension** in centimetres and **Ink**, and **As rendered** to go back to what was drawn): they are vector lines,
so they change at once and stay lines until the picture is saved. *Back to preview*, *Save image…* and the retouch sliders are
always in view; the panel folds away with the handle on its edge.

![A final picture: the retouch sliders and the outlines](docs/final_picture_outlines.png)

The panel's sliders and the retouch sliders share some names but not their effect: the panel's change
the **scene** (a new preview or render), the retouch ones only the **finished picture**; each shows its
value and what it does. Zoom: the mouse wheel zooms where the cursor is, dragging moves, a double click
goes between Fit and 100 %, keys `+` `-` `0` `1`; the zoom and place stay while live frames of other sizes
arrive (`widgets.ZoomView`). The code is in `preview.py` (window), `widgets.py` (zoom view, slider rows) and
`panel.py`.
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
exception (0.11.0): EEVEE can't fill a room lit through a window, so its live view is **Cycles**
(persistent data, GPU denoiser; 2 samples while moving, 4 for the quick image, 32 for the draft),
and the preview looks like the render. The grass is as dense as in the render. Measured on a test machine (Blender 5.3): first start about 3 s, a camera stop to the
quick image about 0.3 s, a change of look, material or model about 0.7–1 s, and 3–4 frames a second
while the camera moves. That last figure is EEVEE's fixed cost per image (about a quarter of a second
whatever its size; saving it and the compositor barely count): a smoother motion would need an
interactive viewport, which a Blender running in the background does not have. It speaks the protocol
of IngeTrazo's own «Sync with the view» (Blender in `serve` mode), extended with `reload`. **Render**
closes the live Blender first and leaves the live view off, so the draft does not cover the final image; **Back to preview** brings it back.

**Preview engine** (panel, Quality group, under Advanced; 0.18.0): **Automatic** (the default), **EEVEE** or **Cycles**.
On a big model EEVEE looks nothing like the final render, so Automatic keeps EEVEE while the view follows
the camera or the changes (it must be quick) and switches to **Cycles** once both switches are off: nothing
is sent to Blender again, the scene is rebuilt in place (the model is not exported again) and the picture
is the one Render would give. "Big" is the same size as the shared export below (150 000 faces counting
every copy). The Interior look is always Cycles.

**Opening the preview** shows a small modal (a bar that fills while the model is exported, then one that
waits while Blender starts and builds the scene, with what it is doing) until the first picture comes;
Cancel stops it. **Render** says it is working at once (the window changes to Rendering before the model is
exported) and shows the export's progress.

**Expert mode: Open in Blender…** (button in the panel and in the preview window, 0.19.0): exports the model and
opens the scene, as Render would make it (the panel's Engine, Quality and size, full-density grass), in a Blender
with its own window and the person's own Blender settings; nothing is rendered. The file is saved first as
`scene.blend` in `render-studio/expert-<date>/` (the pictures packed in it) and the status says where; the 3D view
looks through the camera in Material Preview. The scene is then Blender's: it is not linked to the drawing, so a
change of the model needs the button again. Implemented as `"expert": true` in the job (studio_scene.py).

**Update preview** (preview window, 0.20.0): with Follow changes off, shows the model and materials as they are now, once.
**Save… / Load…** (material editor): a material goes to an `.igmat` file and comes back in another drawing ([Material files](#material-files-igmat)). The **Glow** slider is
finer at the low end (the value goes as the slider's position cubed: 1 is a third of the way up) and the Light panel
preset starts at 4. The **Opacity map** can use the material's own picture in black and white, as the other maps do.

**Lights in place** (0.21.0): a change of Render Studio's lights (a new one, moved, its power or colour, removed) no
longer builds the scene again in the live Blender: the lights are replaced in place and the exposure is measured again
(what they add moves it), neither the model nor the materials are touched. Measured with a real Blender, the picture is
the one of a scene built from scratch (0.00/255) and the change takes 0.01 s (0.2 s with auto exposure) on the test
scene. The sky, the sun, the Render tab's lights and glowing, glass or water changes still build the scene again.

**Edit picture…** (material editor, 0.22.0): opens the material's picture in another program (GIMP or Krita when
they are installed, the one chosen with the **…** button, or the system's own) and takes it back into the material
whenever it is saved there. It is edited as a COPY in a working folder (the original file is never touched); the folder
is watched, so File ▸ Overwrite, or Export As with another name or format, both count. Each save replaces the picture
in the model with the same reach and undo step as «Change picture…» (every face and object that wears it; the live
preview and the render follow).

**The preview's view** (0.23.1): with **Follow the camera** off, the preview keeps the camera it had, and that is the
view **Render**, **Render and save…** and **Open in Blender…** now use (they took the 3D view's before). The preview
window's **New scene from this view…** saves that view as a scene of the drawing (IngeTrazo's saved view, with the
drawing's layers, section and style as they are; one undo step) to come back to it or render it later. The model and
materials a render uses are still the drawing's current ones, whatever Follow changes says.

**Quicker export of a big model** (0.18.0): while the model file is written, the quick path of
`fast_export.py` triangulates convex faces with plain floats (the same triangles as IngeTrazo's function,
which still takes every concave or holed face) and the cyclic garbage collector sleeps (it walked millions of
live objects for nothing). On the 588 000-face test model the export went from 33.5 s to 26.7 s.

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
                "sun_angle": 0.53, "shadow": true, "ies": "" } ],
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

`render_studio/settings_store.py` reads and cleans it (unknown looks fall back, numbers are
clamped) and has no Qt dependency.

## Help

A **?** button in the panel, in the image window and in the material editor opens a help
window (with search) at the right section: how Render Studio works, every control, the looks,
the 360° background, the image adjustments, the material editor with its maps and starting
points, and a few tips.


## Companion extensions

Render Studio is one of four IngeTrazo extensions by the same author. They install independently (none imports
another, and Render Studio works on its own), and they share data stored in the drawing, so together they cover a
`.skp` file from import to picture. The other three live in
[ingetrazo-skp-dc-import](https://github.com/moominot/ingetrazo-skp-dc-import):

| Extension | What it does | How it meets Render Studio |
|---|---|---|
| **SketchUp files** (`skp_dc_import`) | Imports a `.skp` keeping its components and dynamic data; exports one back. | A light in the file (point, spot, linear, rectangular, disk) comes in as a **Render Studio light** on its component, and the component's symbol is left out of the render (`hide_in_render`, Render Studio 0.17.0 or later). |
| **Dynamic components** (`dc_tools`) | Component Options and Attributes, and the formula engine. | None directly: a component redrawn by its options is simply geometry the render sees. |
| **Render Studio Library** (`asset_manager`) | The drawing's components, your catalogs and free online assets (Poly Haven, ambientCG). | Its **HDRIs** are 360° backgrounds, its **materials** arrive with a `.pbr.json` manifest naming every map (see *Full texture sets*), its **proxies** are rendered as their full model (see *Proxies*), and a **stand-in** is left out of the render. |

## Releases

The packaged extension of each version is in `releases/` and tagged (`v0.9.1` → `releases/render_studio-0.9.1.zip`),
so the catalog can pin the exact file by tag and SHA-256. Unpack it in IngeTrazo's plugins folder, or install it from
**Extensions ▸ Manage extensions…**.

## Install

Copy the `render_studio` folder into IngeTrazo's plugins folder
(`%APPDATA%\IngeTrazo\plugins` on Windows), then restart IngeTrazo. It
requires Extension API 2 and a Blender that IngeTrazo can find (set in the
Render tab).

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

## Licence

GPL-3.0-or-later, like IngeTrazo.

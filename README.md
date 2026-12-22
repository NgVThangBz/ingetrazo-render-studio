# Render Studio for IngeTrazo

**Website of the extensions:** <https://moominot.github.io/extensions-ingetrazo/>

Photographic renders from [IngeTrazo](https://github.com/ingelibre/ingetrazo): pick a light and a style, move around a
live preview, press **Render**, then retouch the picture without rendering again.

Render Studio drives Blender (4.2 or newer; tested with 5.3), the same Blender IngeTrazo already uses, with IngeTrazo's own
scene script plus its own (`blender/studio_scene.py`). Since **IngeTrazo 0.6.5** it comes with the program and is its main
render, shown simply as **Render** (the older panel stays beside it as *Quick render*). This repository is where it is
developed: new versions are published here and in the extension catalog before the next IngeTrazo carries them.

![Render Studio in IngeTrazo: the panel and the live preview](docs/render_studio_cataleg.png)

*Version 0.38.0. What changed in each version: [CHANGELOG.md](CHANGELOG.md). Technical details:
[docs/REFERENCE.md](docs/REFERENCE.md).*

**Contents:** [Getting started](#getting-started) · [The panel](#the-panel) · [Preview window](#preview-window-and-live-view) ·
[The finished picture](#the-finished-picture) · [Materials](#materials) · [Lights](#lights) ·
[Scenes, panoramas and video](#scenes-panoramas-and-video) · [What it shares with IngeTrazo](#what-it-shares-with-ingetrazo) ·
[The family of extensions](#the-family-render-studio-library-and-360-tour) · [Install](#install) · [For developers](#for-developers)

## Getting started

1. Open the panel: **Extensions ▸ Render…** in IngeTrazo 0.6.5 or later, or **Render Studio…** with the extension
   installed, or the first button of its toolbar.
2. On the **Main** page, choose a **light** (Sunny, Cloudy, Golden hour, Night, Interior) or a **preset** from the gallery.
3. Press **Preview** to see it live, move the camera as in the 3D view, and press **Render**.

If IngeTrazo finds no Blender, the panel says so at the top: a box to choose it, a link to blender.org and, on Linux
packages (Flatpak, Snap), the install command. The chosen Blender is saved where IngeTrazo keeps it, so both renders use it.

Render Studio speaks every language IngeTrazo does (21) and follows the one chosen there; a text without a translation shows
in English.

## The panel

The panel has five pages, **Main**, **Style**, **Environment**, **Section** and **Output**, made of cards that fold
with a click on their title. By default only a short set of settings is in view; the rest is on the **Expert** page.
At the bottom: **Materials** and **Lights** (windows of their own), **Preview** and **Render** (its arrow has *Render and
save…*, *Render the selected scenes* and *Open in Blender…*).

![The Main, Style and Environment pages, every card open](docs/panel_pages_1.png)

![The Section and Output pages](docs/panel_pages_2.png)

*Screenshots made outside IngeTrazo (offscreen, test scene, no Blender), so the Preview and Render buttons are greyed.*

- **Main**: the **presets** (eight built in: Realistic, White model, Sketch, Watercolour, Plan on white, Line drawing,
  Light analysis, X-ray; your own are `.rspreset` files with their thumbnail); the five **light** buttons; the **camera**
  (parallel, perspective or two-point perspective, angle of view, depth of field with a **Focus** button that picks the
  sharp point with a click, aperture in Expert); the **quality** of the final picture (Draft, Medium, High).
- **Style**: how the picture is drawn, in three independent choices that combine. **Surface**: real materials, one colour
  or material (a study model), none (paper), light analysis (the lux each surface receives, in false colour with a scale)
  or X-ray (see-through by viewing angle). **Outline**: lines drawn from the model's own geometry, as vectors over the
  picture, with thickness, colour, irregular stroke, line extension and ink, also through glass. **Finish**: watercolour,
  and a paper or canvas texture over the whole picture. Then the **corrections**: exposure, highlights, warmth,
  saturation and white balance.
- **Environment**, in the order a person decides it: **Sun and sky** (date and hour as two sliders, the place and the
  north, sun strength, clouds; stars and moonlight at night), **Shadows** (as rendered, a colour, lines, cross-hatching
  or dots, with an outline), **Background** (the look's sky, a 360° panorama, a fixed picture, a plain colour,
  transparent or paper), **Ground** (the look's own, grass that grows by itself, asphalt, concrete, sand, snow, wet
  pavement, or any material), **Horizon** (a far skyline of mountains, hills, forest or city) and **Fog**.
- **Section**: the drawing's section planes and section boxes, ticked, renamed or deleted from a list; the cut is closed
  with a **cap** (a material of the drawing, a flat colour, a hatch or the drawing's own fill) with its **outline**, and
  the **light** either enters the cut or stays blocked as in the real building.
- **Output**: **projection** (normal, flat panorama or 360° panorama), **size** (the 3D view's shape, HD to 4K, A4 to A1
  at a print resolution, or your own), **file** (PNG, JPEG, 16-bit PNG or TIFF, OpenEXR, transparent sky),
  **post-processing layers** (what the picture keeps for retouching and for a layered PSD), **what to render** (the
  current view, the ticked scenes, or a video) and **where to save** it.

### Expert mode

**Expert mode** (top of the panel) adds the **Expert** page: every setting, in groups, with a search box. A setting that
is not at its default has a mark and a reset button, and an **eye** that says whether it also shows on its own page. The
eyes make a layout of your own, which can be saved under a name. The **+** on a card opens its group there.

### Styles

<table>
<tr>
<td valign="top"><img src="docs/style_white.png" width="330" alt="White model with outlines"><br><b>White model</b>: every object white, with the sun's shadows.</td>
<td valign="top"><img src="docs/style_light.png" width="330" alt="Light analysis in false colour with a scale"><br><b>Light analysis</b>: the lux each surface receives, with its scale.</td>
<td valign="top"><img src="docs/style_sketch.png" width="330" alt="Pencil lines on paper"><br><b>Sketch</b>: pencil lines on paper, with the stroke and line extension you choose.</td>
</tr>
</table>

### The lights, side by side

The same view of the sample pavilion with each light, rendered by Render Studio 0.36.0 with Blender 5.3 (Cycles, Medium
quality, every other setting at its default):

<table>
<tr>
<td valign="top"><img src="docs/looks/sunny.jpg" width="330" alt="Sunny"><br><b>Sunny</b></td>
<td valign="top"><img src="docs/looks/cloudy.jpg" width="330" alt="Cloudy"><br><b>Cloudy</b></td>
<td valign="top"><img src="docs/looks/golden.jpg" width="330" alt="Golden hour"><br><b>Golden hour</b>: the sun lowered to 7°.</td>
</tr>
<tr>
<td valign="top"><img src="docs/looks/night.jpg" width="330" alt="Night"><br><b>Night</b>: stars and moonlight (this model has no lamps of its own).</td>
<td valign="top"><img src="docs/looks/hdri.jpg" width="330" alt="360 degree background"><br><b>360° background</b> lighting the scene (Blender's own 1K forest panorama: a 4K one is sharper).</td>
<td valign="top"><img src="docs/looks/interior.jpg" width="330" alt="Interior"><br><b>Interior</b>: switches to Cycles.</td>
</tr>
</table>

Every light shares the same base: automatic exposure (a small pre-render is metered), AgX tone mapping with white
balance, a ground that melts into the horizon, and materials kept below 80 % white so nothing glows by accident. The
Interior light switches to Cycles, because EEVEE cannot fill a room lit through a window.

## Preview window and live view

**Preview** opens a window that keeps one Blender running with the scene loaded and follows your work. The mouse moves its
camera as in IngeTrazo's 3D view (Ctrl keeps the wheel and the drag for zooming into the picture itself). Two switches,
also on the toolbar, decide what it follows: **Follow the camera** (the 3D view's camera) and **Follow changes** (the
model, its materials and lights). With them off, **Update** brings the changes once.

![The live preview window](docs/top-dark-narrow.png)

- The bar holds the preview quality (Fast, Normal, High), **New scene from this view…**, *Save image…*, *Capture* and
  **Render**.
- While the camera moves, small quick frames come one after another; when it stops, a cleaner image follows.
- The preview uses EEVEE, which is quick. On a big model, where EEVEE looks too different from the render, it switches to
  Cycles once both switches are off, so the still preview looks like the render. The Interior light is always Cycles. A
  change of lights or of the sun updates the scene in place, without exporting the model again.
- The **Render** itself uses Cycles when Blender finds a graphics card for it, else EEVEE (*Automatic*; it can be chosen
  in Expert).
- **Render** reuses the preview's scene when it can (about four times sooner, the same picture).

## The finished picture

After **Render**, the same window shows the picture with sliders that change it at once, without rendering again:
exposure, contrast, saturation, warmth and vignette, and the **outlines**, which stay vector lines until the picture is
saved (colour, thickness, stroke, extension, ink, or *As rendered*).

![A finished picture: the retouch sliders and the outlines](docs/final_picture_outlines.png)

With **Output ▸ Post-processing layers** ticked, three more cards appear:

- **Distance**: fog, depth of field, a sharp zone and a new sky from the render's own distances; **Focus** picks what
  stays sharp with a click on the picture.
- **Material**: click a material in the picture (glass too) and change its hue, saturation, exposure and warmth, only
  where it shows.
- **Light**: the direct light (shadows), the bounced light (Cycles) and the reflections, each from 0 to ×2.

**Save a PSD with these layers** writes a 16-bit PSD from the same render: sky, glass, emission, direct and bounced
light and reflections that stack back into the picture exactly, plus, hidden, ambient occlusion, depth, a mask per
material and the outlines (also as an SVG beside it). Tested with GIMP 3.2; Krita and Photoshop have not been tried.

![Post-processing a finished picture](docs/top-final.png)

## Materials

**Materials** opens a window with the materials the model uses (it opens on the one of the selected face) and their
render settings. These settings only change the render, except the colour or picture, its size and the transparency,
which are IngeTrazo's own material and change the model too (one undo step).

![The Materials window](docs/materials_window.png)

*Screenshot made outside IngeTrazo, without Blender: with Blender the window also shows a rendered sample on top.*

- **Type**: Generic, Glass, Water, Glowing, Grass or Foliage, and a **Start from** list of presets (plaster, paint,
  lacquer, stone, concrete, brick, wood, fabric, metals, glass, pool, lake, sea, light panel, lawn…).
- **Cards**: colour and picture (change the picture, edit it in GIMP or Krita and it comes back when saved, size on the
  model), picture adjustments, variation (*Break the repetition*), relief, reflection, transparency, and the cards of the
  type: waves for water, height and density for grass, its own light for a glowing material.
- **Maps**: roughness, metal, relief, glow and opacity can follow the material's picture in black and white or an image
  file (a normal map for relief). A **texture set** downloaded with the picture (normal, roughness, AO, displacement,
  metalness, opacity: Poly Haven, ambientCG or a `.pbr.json` manifest) is found and used by itself.
- **Recognised by the name**: a material called water, glass, lawn, leaves, LED… gets that preset until you change it
  (marked ◦ in the list).
- **Rendered sample**: the material on a sphere, rendered by a Blender in the background, with its grass, relief and maps.
- **Expert mode**: every finer setting (refraction index, varnish, sheen, relief height, roughness range, tone
  variation, translucency…), each with its eye, as in the panel.
- **Save… / Load…**: an `.igmat` file, IngeTrazo's own material format, with the render settings and the map pictures
  inside. It also loads SketchUp `.skm` files, older `.rsmat` ones and the materials of a Blender `.blend`: you choose
  which, and each is kept as if it had been edited in Blender, with its pictures inside the drawing (reduced to 2048
  pixels when they are too heavy). No script in the file is run.
- **Edit in Blender…** (for experts): the material opens on a sphere in Blender; whatever you save comes back and the
  render uses it exactly as you left it. Its basic settings are then locked until you unlock them.

## Lights

**Lights** opens a window laid out like the Materials one: the list on the left, the chosen light on the right with a
sample, and its settings in cards.

![The Lights window](docs/lights_window.png)

*Screenshot made outside IngeTrazo, without Blender (the sample is a sketch).*

- Four kinds, as Blender has them: **point**, **spot**, **area** (square, rectangle, disc or ellipse) and **sun**.
  Ready-made lights: candle, bulbs, downlight, track spot, street lamp, floodlight, LED panel, fluorescent tube, LED
  strip, window fill, ceiling disc, moonlight.
- Place them with a click in the 3D view (snapped): on a ceiling a downlight hangs under it and shines down. They are
  drawn in the 3D view in their colour.
- **Power** in lumens or watts, **colour** in kelvin or any colour, soft shadows, beam and soft edge, **IES profiles**
  (Cycles).
- **On an object**: a light placed on a group or component moves, turns and copies with it, and can change on every
  copy at once. A lamp imported from a `.skp` comes in like this.
- The lights of IngeTrazo's *Quick render* are listed too, and **Make it a Render Studio light** brings one over.
- **Edit in Blender…** (for experts) moves, adds or changes the free lights in Blender and brings them back.

## Scenes, panoramas and video

- **Scenes**: *New scene from this view…* saves the preview's view as a scene of the drawing; **Output ▸ What to render
  ▸ Scenes** renders the ticked scenes one after another, each with its camera, layers, section and style. Each scene
  keeps the panel's settings of its own (look, background, ground, output…); materials and lights are shared by the
  whole drawing.
- **Panoramas**: *flat panorama* (verticals stay straight, over the angle you choose) and *360° panorama*
  (equirectangular 2:1), both with Cycles from the camera's place. The 360° Tour (below) makes them for you, point by
  point.
- **Video**: the camera glides from one ticked scene to the next with the times of IngeTrazo's animation, and Blender
  renders an MP4. Water can ripple gently. A time estimate is made first, and a cancelled video goes on where it was.
- **Proxies**: a light stand-in in the drawing for a heavy model (a tree, a car) is rendered as its full model, loaded
  once however many copies there are. Proxies are made by IngeTrazo's Components manager, the Library or the
  [Proxies](https://github.com/PESI3D/ingetrazo-proxies) extension.

![Proxies: envelopes in the drawing, full models in the render](docs/proxies.png)

## What it shares with IngeTrazo

Render Studio keeps as little of its own as it can: most of what it shows is the drawing's own data, so the 3D view,
IngeTrazo's other tools and the render always agree.

| What | In IngeTrazo | In Render Studio |
|---|---|---|
| **Blender** | The Blender chosen for rendering, and the scene script that builds the model in it | Uses the same program and the same script, and adds its look on top |
| **Model** | Its export to Blender: hidden objects and layers left out, the drone mesh, reference images, base map and terrain | Renders exactly that, cut by the section, with proxies replaced by their full models |
| **Sun and place** | The Shadows panel's date and hour, the location (Site and terrain) and the north | Edits the same values: the 3D view's shadows and the render show the same sun |
| **360° sky** | Styles ▸ Background ▸ Panorama | *Same background as the style* keeps both the same, in both directions |
| **Scenes** | Saved views with camera, layers, style, section and animation times; per-scene data for extensions | Saves new scenes, renders the ticked ones, keeps its settings per scene, makes the video |
| **Materials** | The material list, colour or picture, tile size, transparency, the `.igmat` file and the finish guessed from the name | Changes the picture and the transparency in the model itself; its render settings travel inside the `.igmat` |
| **Sections and fog** | Section planes and section boxes; Styles ▸ Fog | Cuts the render with them and fills the cut; the drawing's fog is the render's fog |
| **Lights** | The lights of *Quick render* | Lists and renders them, and converts them into its own |
| **Settings** | The `.igz` document | Its settings are saved in the document (one undo step per change), so they travel with the file |

## The family: Render Studio Library and 360 Tour

Render Studio works on its own. Other extensions by the same author build on it; each installs on its own, and they talk
through data kept in the drawing and through Render Studio's [public API](docs/API.md).

| Extension | What it does | How it meets Render Studio |
|---|---|---|
| **[Render Studio Library](https://github.com/moominot/ingetrazo-skp-dc-import)** (`asset_manager`) | A tray of **models**, **materials** and **360° backgrounds** from the drawing, your own catalog (with categories), and the free CC0 assets of Poly Haven and ambientCG. Insert by button, double click or dragging; save to the catalog; proxies | A material arrives with its texture set (`.pbr.json`), a background becomes the 360° panorama, a proxy renders as its full model, a stand-in is left out of the render. The **Library** button of the toolbar opens it, or offers to install it |
| **[Render Studio 360 Tour](https://github.com/moominot/ingetrazo-render-studio-tour)** (`visita_virtual`) | Mark viewpoints in zones, render a 360° panorama of each and export a **virtual tour in one HTML file**: maps, links between points, labels with text, pictures and videos, gyroscope, Cardboard and VR. [Open the sample tour](https://moominot.github.io/ingetrazo-render-studio-tour/docs/exemples/pavello-mies/pavello-mies.html) | Each point is a scene with Render Studio's settings; its light is set in Render Studio's own preview window, opened in *host mode* with a **Save the point's settings** button |
| **[Parametric components from .skp](https://github.com/moominot/ingetrazo-skp-dc-import)** (`skp_dc_import`) and **Dynamic components** (`dc_tools`) | Open `.skp` files keeping their components and dynamic data, and edit their options and formulas | A lamp in the file comes in as a Render Studio light on its component, and the lamp's symbol is left out of the render |

The newest versions of all of them, before the official catalog reviews them, are in
[ingetrazo-cataleg](https://github.com/moominot/ingetrazo-cataleg).

## Install

- **IngeTrazo 0.6.5 or later** already has Render Studio as its *Render*. To get a newer version, install it from
  **Extensions ▸ Manage extensions…**.
- **By hand**: each version is in `releases/` and tagged (`v0.38.0` → `releases/render_studio-0.38.0.zip`). Unpack the
  `render_studio` folder into IngeTrazo's plugins folder (`%APPDATA%\IngeTrazo\plugins` on Windows) and restart.
- It needs Extension API 2 (IngeTrazo 0.6.2.1 or later) and Blender 4.2 or later. A few features need a newer
  IngeTrazo: section boxes and `.igmat` files 0.6.3; settings per scene and *Same background as the style* 0.6.5. In an
  older one they are not available, and the rest works.
- It is Python code with the same access to your computer as IngeTrazo: install it only from a source you trust.

## For developers

- [docs/REFERENCE.md](docs/REFERENCE.md): the settings kept in the document, texture sets, lights, grass, the live view
  and the tests.
- [docs/API.md](docs/API.md): the public API for other extensions (`render_studio.api`), and
  [docs/host-api.md](docs/host-api.md): opening the preview window from another extension (host mode).
- [docs/estil/GUIA.md](docs/estil/GUIA.md): the style guide of the interface (in Catalan), shared by the extensions.
- Tests without Blender: `bash tools/run_offline_tests.sh <IngeTrazo source folder>`. Tests whose name ends in
  `_blender` or `_job` need Blender (or the `bpy` module).

## Licence and credits

GPL-3.0-or-later, like IngeTrazo. The outlines use the engine of
[Croquis for IngeTrazo](https://github.com/vicc3d/croquis-ingetrazo) by Victor Crespo (GPL-3.0-or-later), kept in
`render_studio/croquis_engine`. Blender's bundled HDRIs come from Poly Haven (CC0).

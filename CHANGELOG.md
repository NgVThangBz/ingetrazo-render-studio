# Render Studio: what changed in each version

The newest first. Versions before 0.29.0 are told in the git history and in the release notes on GitHub.

## Not published yet

- **Glass opaque from one side in the model:** a face can keep its own copy of the material on its back (imported models do), and **Transparency** did
  not reach it: the glass was clear from one side and nearly opaque from the other. It changes both now, and so does ticking **Double-sided**, which
  leaves alone a back painted with another material.
- **Double-sided glass:** a tick for the *Glass* type. A pane drawn as a single face was not the same from its two sides with Cycles: from behind, what
  is on the other side came out shrunk and, looking sideways, the pane was a mirror. Ticked, both sides are the same and nothing is bent. A material you
  make a glass from now on has it ticked; the glass you have does not, so your drawings render the same. It needs Blender 5.2 or later. Not for glass drawn with its thickness.
- **Choosing a material from the preview:** the material editor's eyedropper (**Pick**) also works with a click on the preview's picture, live or
  finished. A right click on the picture has **Edit the material**, which opens the editor with that one chosen.
- **Sliders of the materials and the lights windows:** a change is sent once the slider is let go, not while it moves: only its number follows the
  hand. The same with an arrow key or a number box's arrow held down; a number typed is taken with Enter or on leaving the box.
- **Materials with a texture set:** moving a slider no longer reads all the set's images again at each step, which made it stick.
- A change made just before choosing another material no longer lands on that other one (transparency, size of the picture).
- **Opal glass:** a *Glass* material has **Translucency** too, in the Expert tab. The glass lights up with what is behind it, keeps its shine, and
  hides what is on the other side: at 100 % nothing is seen through. It is 0 until you move it, so the glass you have renders the same.
- **Size of a material's picture:** it now reaches the faces that were moved, turned or imported too, in the model and in the render; a face
  whose texture was scaled by hand (*Texture ▸ Position*) keeps its own. The sample is made
  again with it, and *Properties ▸ Materials* and the material editor show the same size, whichever changes it.

## 0.38.0

- **The Library beside Materials and Lights:** a button opens Render Studio Library, which keeps your lights and materials for any drawing. Its
  **Lights** tab needs this version of Render Studio.
- **EEVEE outdoors:** it measures the light that bounces around the model, so what the sun does not reach is no longer lit as if nothing stood
  in between; the edge of the sun's shadow is soft. The **live view** follows the camera several times faster and, at rest, has the final picture's light.
  With Cycles, the live lawn moves faster too.
- **People walking** in a video: the walking people of the Library go straight on, the way they face. *People walking*, on the video page, turns it off.
- **Woven threads** as a relief, with the thread's true size, and the ready-made **Natural fabric (linen, cotton)**. The *Fabric* of before looks like
  velvet, and now says so.
- **A scale of colours** on the sliders that change colour.
- **Materials' right-click menu:** **Replace with ▸** another material or a file, in the whole drawing and in one undo step; where each material is used; and
  merging the copies of one.
- **Load… opens Blender files** (`.blend`) in the material editor, and so does *Replace with ▸ a file*. With several materials it asks which.
  Each is kept whole, as one edited in Blender: the render uses its nodes as they are, the editor shows the same notice, and «Edit in
  Blender…» opens it. Its pictures travel inside the drawing; when a material weighs more than 8 MB they are reduced to 2048 pixels, and it says
  so. The file is read by a Blender without a window that never opens it, so no script in it runs. IngeTrazo's own view shows its colour
  or its picture, one metre wide to start with.
- **Load… of the lights window opens Blender files** too. One light goes where you click; several, chosen from a list, keep their arrangement
  around the click, in one undo step. They come in as Render Studio's own lights (kind, power, colour, size, aim); one with nodes of its own
  is kept as Blender has it, to be edited there.
- **Size on the model** can be set for a material made in Blender too, when it has pictures: its other settings stay hidden.
- A material made in Blender with big pictures was lost on saving it to an `.igmat` and loading it again.
- **Texture sets that made a floor see-through:** some ambientCG surfaces that are solid (Asphalt012) bring an opacity map, and the render
  made holes with it. Asphalt, bricks, concrete, paving and the like now leave it out; choose «Texture set: opacity» to use it. Fences,
  leaves and decals use theirs as before.
- **One place for each map of a material:** colour, **Normals**, **Displacement**, Roughness, Metal and Transparency have one row each, all alike:
  the texture set's map, **No map** or **Image file…**, with a preview. Normals and displacement were mixed in one Relief control; now each has
  its amount and with both in use they add up. A set that brings both uses its normals; choose «Texture set: displacement» to add the other.
  *Fine grain* and *Woven threads* are shapes of the displacement. Expert has the rest: normals as **OpenGL** or **DirectX** (told by itself
  from the file's name), Invert, contrast and Ambient occlusion. Earlier materials render the same. One case changes when such a material is
  edited: a grain, weave or picture on a set with a displacement map and no normal map now replaces that map instead of adding to it.
- **Any of a material's pictures can be taken away.** The transparency's map options are open when the set has an opacity map. An opacity
  picture of your own now replaces the set's; they were multiplied.
- **The colours on the Hue and Saturation sliders of a grey or dark material:** in the material editor their scale was drawn on the picture's
  own colour, so asphalt or concrete gave a grey bar. It is now always clear, as in the main panel.
- **The sample stays in sight** in the materials' and the lights' windows: the settings scroll under it, and the grip below it changes its size
  (a double click gives the first one back). It is rendered at the size it is shown, and the size is kept.
- **Save goes to the Library:** in both windows **Save** keeps the material or the light in the Library, and its arrow also has **Save to
  disk…**; the separate *Library* button is gone. Without the Library installed it still offers the extension manager. A light saved to disk
  is a `.iglight`: one file with its settings and its `.ies` profile inside, as `.igmat` is for a material. **Load…** brings it back, and also
  opens an `.rslight` of before.
- **The lights window works as the materials one:** a search on top of the list, each light's colour and kind in it, the same buttons in the same
  places (*Load…* is new; the ready-made lights are a button), the light's name as the title, and **Default values** beside *Edit in Blender…*.
  A **right click** on a light has the quick tools: switch it off, move, aim, rename, duplicate, save, put it on an object, free it, delete. Its
  *Name* box is now in Expert.
- **Lights are objects of the drawing:** a new light has a small figure in the 3D view, so IngeTrazo's own tools select, move, turn, copy,
  hide and delete it. The figure is not in the render. The lights window follows the selection, and a **right click** on the light has
  *Light settings…*. They have a layer of their own, *Render Studio lights*: **Show in the 3D view** and that layer's eye hide the figures and
  the beams, and the lights still shine in the render. The lights of earlier drawings stay as they were; **Make it an object of the drawing** gives them their figure.
- **Shape of the light (IES), in Expert:** besides a manufacturer's file, a shape of your own with the figures of a data sheet (beam and field
  angles, peak off the axis, light backwards, oval beam) and its polar diagram. **Use the file's power and size** takes the file's figures.
  It works **only with Cycles**, and the window now says so, more so when the render is set to EEVEE.
  The window's sample shows the shape too (rendered with Cycles then), and no longer leaves the floor dark under a bulb or a panel.
- **An opacity map passed from one material to the next:** the material editor kept the last one's map options on choosing another material,
  and wrote them to it on its next change.
- **Favourite backgrounds** (Environment ▸ Background): the lists of 360° panoramas and of fixed pictures no longer keep every picture you try.
  The **star** beside the list marks a favourite, which is there in every drawing; any other picture is only in the drawings that use it (or
  one of whose scenes does). A new drawing no longer starts with another drawing's background, unless it is a favourite. The pictures the lists
  had remembered start as favourites. As before, pictures are not copied: the drawing keeps where the file is.
- **The styles with EEVEE:** *Sketch* came out blue and without its hatching, and the shadow of *Plan on white* was missing beside the walls.
  They now look as with Cycles: the light of the invisible floor reaches the walls, and the shadows are found without the bounced light.
- **Depth of field in f-numbers** (Main ▸ Camera): beside the amount, the slider says the lens's f-number that gives that blur with this camera
  and focal point («60% · f/0.69»); it changes with the angle of view, the focal point and the picture's shape. With *Aperture (f-stop)* set
  (Expert) the slider says that f-number and is greyed, since the amount does nothing then. At the distances of a building the f-numbers are
  often below f/1, which no real lens has: that is why the amount, not the f-number, is the main control.

- The ready-made materials, waters and skies have their names in the 20 languages too (they were in English outside Catalan and Spanish). All the
  new texts are in the 20 languages: automatic translations, not reviewed by native speakers.

## 0.37.0

- **Right-click menu in the material editor's list:** **Select all** selects in the model everything painted with that material, in what is being
  edited (inside an open group, that group's); a material that is only inside groups or components selects those groups. Hidden or locked things
  are left out, and the message line says how many. The menu also has **Paint**, **Duplicate**, **Save…**, **Delete** (only when nothing wears it)
  and a new **Rename…**, which carries Render Studio's settings to the new name in a single undo step.
- **Live preview:** face-me figures keep showing their face after a change to part of the model (each change turned them further away).
- Reminder: without Render Studio Library installed (`asset_manager`), the toolbar's **Library** button offers to open IngeTrazo's extension
  manager with the search already typed.
- The new texts are in the 20 languages.

## 0.36.1

- **Blender 4.2 to 4.5** again: the PSD with layers, the retouches by distance, material and light, and the picture effects come out
  (they only knew Blender 5's compositor). Anything asked for that a picture came out without is said when the render ends, also in a
  batch render: «Without: PSD, Fog…».
- **Picture effects:** ambient occlusion no longer turns the sky black; occlusion and fog work with Blender 5.0 too; the vignette follows
  the picture's shape, so it darkens the corners of landscape pictures, where it barely showed (portrait and 360° are as before).
- The Blender download link, «No Blender found» and the Expert page are translated.
- These fixes were made by Marco Sumari in IngeTrazo's included copy (ingelibre/ingetrazo aba2f65c and b8e730b3) and are now in the release.

## 0.36.0

- **Video** (Output tab): the camera glides from one ticked scene to the next, with the times of IngeTrazo's animation, and Blender renders an MP4. A cancelled video goes on where it was.
- **Water motion**: an optional gentle ripple in videos. With it on, the pauses are rendered too.
- **Time estimate**: three frames are rendered first; if more than 5 minutes remain, it says how long and asks whether to go on.
- Videos denoise on the graphics card: about three times faster at very large sizes.
- The **Grass** ground type grows blades by itself.

## 0.35.0

- **Aperture (f-stop)** (Expert, Main ▸ Camera): 0 is *Automatic* (the *Depth of field* amount works it out, as before); a number sets the lens's
  aperture, also with depth of field at 0. Small numbers blur more; at the distances of a building a real lens (f/1.4 and up) blurs very little, so the
  slider goes down to f/0.1.

## 0.34.0

- **Public API for other extensions** (`render_studio.api`, see `docs/API.md`): a versioned, documented entry point (`API_VERSION`, `capabilities()`,
  `find()`) so other extensions no longer depend on Render Studio's internals. Nothing changes for the user.

## 0.33.0

- **X-ray surface** (*Style ▸ Surface ▸ X-ray*) and a factory **X-ray** preset: every material turns see-through by viewing angle, so faces seen head-on
  nearly vanish while profiles and wall thickness stay visible (**Profile opacity**), with outlines on. It only changes the temporary Blender
  scene: the document's saved materials are never touched, and switching the preset off leaves everything as it was.
- **Host mode for the preview window** (API v1, see `docs/host-api.md`): another extension can open the same window with its own button instead of
  *New scene…*, *Save image…* and *Capture*, navigation locked (a padlock unlocks it) and changes undone when the window closes unsaved.

## 0.31.1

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

## 0.31.0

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

## 0.30.5

- **Everything in the copy that comes with IngeTrazo 0.6.5**, so installing or updating from the extension manager takes
  nothing away: the panel is built when first needed (a quicker start), the menus under the Render and Save picture
  arrows read in the interface language, the drone photo and the base map go to Blender, the panel and the window wear
  IngeTrazo's theme, and it is shown as «Render» there. (Thanks to Marco Sumari.)
- White clouds under the new day sky, as in 0.30.4.

## 0.30.4

- **White clouds again.** With the next IngeTrazo (the one whose day sky lights the model differently from what the
  camera sees) the clouds came out dark grey. The same change affected the horizon haze of the ground and the
  illuminance (lux) calibration.

## 0.30.3

- **Integrated AMD graphics no longer hang the live view.** On a Radeon 780M, 680M, 890M, Vega... Cycles through HIP
  could crash the graphics driver and the whole desktop session. They are no longer counted as a graphics card, so
  *Automatic* picks EEVEE there, which runs fine. Discrete cards (RX, PRO, VII) are counted as before.
  `INGETRAZO_BLENDER_IGPU=1` counts the integrated card anyway. (Thanks to Marco Sumari.)

## 0.30.2

- **Leaves are recognised by name** (foliage, leaves, fulles, hojas, feuillage, Blätter…) and get the new
  **Foliage** preset, where the light comes through them.
- **Ready for the next IngeTrazo:** big models, exported with their copies shared, no longer trip on the new
  arguments IngeTrazo's model writer takes.

## 0.30.1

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

## 0.30.0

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

## 0.29.0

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

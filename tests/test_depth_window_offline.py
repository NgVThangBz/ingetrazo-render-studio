"""The final picture's window with the distances a render kept (Output ▸ Keep distances): the Distance card, fog, depth of field, a new
sky and the focus, offscreen, no Blender. argv: <ingetrazo-src> <render-studio repo>"""
import os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
SRC, REPO = [os.path.abspath(a) for a in sys.argv[1:3]]
sys.path[:0] = [SRC, REPO]
from pathlib import Path
import numpy as np
from PySide6.QtWidgets import QApplication, QFileDialog
qa = QApplication.instance() or QApplication([])
from PySide6.QtCore import QCoreApplication, QSettings        # settings in a throwaway file, not the user's
_prev = (QCoreApplication.organizationName(), QCoreApplication.applicationName(), QSettings.defaultFormat())
QSettings.setDefaultFormat(QSettings.IniFormat)
QSettings.setPath(QSettings.IniFormat, QSettings.UserScope, tempfile.mkdtemp())
qa.setOrganizationName("RenderStudioTest"); qa.setApplicationName("depthwin")
from PySide6.QtGui import QImage
from render_studio import material_fx as M_fx
from render_studio import depth_fx, output as O
from render_studio.preview import ImageWindow

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w)
    if not c: fails.append(w)

tmp = Path(tempfile.mkdtemp())
H, W = 360, 640
rng = np.random.default_rng(2)
pic = np.zeros((H, W, 3), np.uint8)
pic[:120] = (110, 160, 230)                                   # the sky
pic[120:] = rng.integers(60, 200, (H - 120, W, 3), dtype=np.uint8)   # a busy ground
depth = np.full((H, W), 1e10, np.float32)
depth[120:] = np.linspace(3, 90, H - 120, dtype=np.float32)[:, None]
png = tmp / "pic.png"
def save_png(a, path):
    QImage(np.ascontiguousarray(a).data, a.shape[1], a.shape[0], 3 * a.shape[1], QImage.Format_RGB888).copy().save(str(path))
save_png(pic, png)

# --- the render's options
ok(O.clean({"distances": True})["distances"] is True, "output: Keep distances is kept for a retouchable picture")
ok(O.clean({"distances": True, "format": "exr"})["distances"] is False, "…not for a file the window does not retouch")
ok(O.clean({"distances": True, "projection": "360"})["distances"] is False, "…nor for a panorama")
ok(O.blender_settings({"distances": True})["depth"] is True and O.blender_settings({})["depth"] is False, "…and the job says so to Blender")
ok(O.clean({"materials": True})["materials"] is True and O.clean({})["materials"] is False, "output: Materials is its own choice, off by default")
ok(O.clean({"materials": True, "format": "exr"})["materials"] is False and O.clean({"materials": True, "projection": "360"})["materials"] is False, "…not for a file the window does not retouch, nor a panorama")
ok(O.clean({"light": True})["light"] is True and O.clean({"light": True, "format": "exr"})["light"] is False and O.blender_settings({"light": True})["keep_light"] is True and O.blender_settings({})["keep_light"] is False, "output: Light is its own choice too, off by default")
ok(O.clean({"layers_file": True, "format": "jpeg"})["layers_file"] is True and O.clean({"layers_file": True, "projection": "360"})["layers_file"] is False and O.blender_settings({"layers_file": True})["psd_layers"] is True and O.blender_settings({})["psd_layers"] is False, "output: Layers (PSD) is for any format with a normal view, off by default")
ok(O.blender_settings({"materials": True})["keep_materials"] is True and O.blender_settings({"distances": True})["keep_materials"] is False, "…and the job says so to Blender, apart from the distances")
ok(O.clean({"layers_file": True})["light"] is True and O.psd_parts({"layers_file": True}) == ["light"] and O.psd_parts({"light": True}) == [], "output: a PSD with nothing ticked keeps the light, the simplest; without a PSD there are no parts")
ok(O.psd_parts({"layers_file": True, "distances": True, "materials": True, "occlusion": True}) == ["depth", "materials", "occlusion"] and O.clean({"occlusion": True})["occlusion"] is False, "…the PSD has what is ticked, and the occlusion is only for it")
bs = O.blender_settings({"layers_file": True, "format": "exr", "distances": True, "light": True})
ok(bs["depth"] is False and bs["keep_light"] is False and bs["psd_parts"] == ["light", "depth"], "…a 16-bit or EXR picture has no window retouching, but its PSD has the layers")

# --- a picture without distances: nothing new
w = ImageWindow()
w.show(); w.set_image(png); qa.processEvents()
ok(w.depth is None and not w.dist_box.isVisible(), "no distances beside the picture: no Distance card")

# --- with them
np.savez_compressed(depth_fx.depth_file(png), depth=depth)
w.set_image(png); qa.processEvents()
ok(w.depth is not None and w.dist_box.isVisible(), "with them: the Distance card is there")
ok(depth_fx.depth_file(png).endswith("pic.depth.npz"), "…kept beside the picture as <name>.depth.npz")
from render_studio.widgets import value
ok(all(abs(value(w.dist[k])) < 1e-6 for k in w.dist), "…neutral at first")
base = w.shown.copy()
ok(np.array_equal(base, pic), "…the picture is as rendered")
from render_studio.widgets import set_value
set_value(w.dist["fog"], 1.0); qa.processEvents()
ok(not np.array_equal(w.shown, base), "fog changes the picture")
ok(np.array_equal(w.shown[:100], base[:100]), "…but not the sky")
far, near = w.shown[-5:].astype(float).mean(), base[-5:].astype(float).mean()
ok(far > near, "…and the far ground more than the near")
set_value(w.dist["fog"], 0.0); qa.processEvents()
ok(np.array_equal(w.shown, base), "fog back to 0: the picture as rendered")

set_value(w.dist["dof"], 1.0); qa.processEvents()
ok(w.shown[130:360].astype(float).std() < base[130:360].astype(float).std(), "depth of field blurs the busy ground")
focus_row = 250
w.focus_btn.setChecked(True); w._focus_picked(0.5, focus_row / H)
ok(abs(w.focus - float(depth[focus_row, W // 2])) < 1.0, f"Focus then a click: the distance at that point ({w.focus:.1f} m)")
rows = w.shown[focus_row - 3:focus_row + 3].astype(float).std(), w.shown[130:160].astype(float).std()
ok(rows[0] > rows[1], "…the row in focus is sharper than the one far from it")
w.focus_btn.setChecked(True); w._focus_picked(0.5, 0.1)
ok(abs(w.focus - float(depth[focus_row, W // 2])) < 1.0, "a click on the sky does not change the focus")

# --- a new sky
skyfile = tmp / "sky.png"
save_png(np.full((100, 200, 3), (250, 120, 40), np.uint8), skyfile)
QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (str(skyfile), ""))
set_value(w.dist["dof"], 0.0); qa.processEvents()
w._choose_sky(); qa.processEvents()
ok(w.sky_arr is not None and w.sky_arr.shape == (H, W, 3), "New sky…: a picture of the sky's own size")
ok(np.abs(w.shown[:100].astype(int) - (250, 120, 40)).max() <= 3, "…and it is where the sky was")
ok(np.array_equal(w.shown[150:], base[150:]), "…and the ground is untouched")
ok(w.sky_btn.text() == "Original sky", "…the button turns into Original sky")
w._original_sky(); qa.processEvents()
ok(np.array_equal(w.shown, base), "Original sky puts the render's back")

# --- saving makes the full version
w._choose_sky(); set_value(w.dist["fog"], 0.5); qa.processEvents()
out = tmp / "saved.png"
ok(w.save_to(str(out)), "Save: written")
got = QImage(str(out))
ok(got.width() == W and got.height() == H, "…at the picture's own size")
w._reset(); qa.processEvents()
ok(np.array_equal(w.shown, base) and w.sky_arr is None and w.focus is None, "Reset retouch: all back to the render")

# --- the material of a picture: click it and retouch only it
mids = np.zeros((H, W), np.int16); mids[:120] = 0; mids[120:, :W // 2] = 1; mids[120:, W // 2:] = 2
mpng = tmp / "mat.png"; save_png(pic, mpng)
np.savez_compressed(depth_fx.depth_file(mpng), depth=depth, ids=mids, names=np.array(["Grass", "Gravel"]))
w.set_image(mpng); qa.processEvents()
ok(w.mat_box.isVisible() and w.ids is not None and w.mat_names == ["Grass", "Gravel"], "with the materials kept: the Material card is there")
ok(all(not s_.isEnabled() for s_ in w.mat_sl.values()), "…its sliders wait for a material to be picked")
base = w.shown.copy()
w.mat_pick.setChecked(True); qa.processEvents()
ok(w.view.pick_mode, "Pick on: the next click chooses a material")
w.focus_btn.setChecked(True); qa.processEvents()
ok(not w.mat_pick.isChecked() and w.view.pick_mode, "…Focus and Pick take turns: only one asks at a time")
w.mat_pick.setChecked(True); qa.processEvents()
w._material_picked(0.8, 0.8); qa.processEvents()
ok(w.mat_sel == 2 and w.mat_name.text() == "Gravel" and not w.mat_pick.isChecked(), "a click on the right half: Gravel, and Pick is off again")
ok(all(s_.isEnabled() for s_ in w.mat_sl.values()), "…the sliders are ready")
set_value(w.mat_sl["exposure"], 1.5); qa.processEvents()
ok(not np.array_equal(w.shown[200:, W // 2 + 5:], base[200:, W // 2 + 5:]), "exposure: that material changes")
ok(np.array_equal(w.shown[200:, :W // 2 - 5], base[200:, :W // 2 - 5]) and np.array_equal(w.shown[:100], base[:100]), "…and nothing else does")
w.mat_pick.setChecked(True); w._material_picked(0.2, 0.8); qa.processEvents()
ok(w.mat_sel == 1 and abs(value(w.mat_sl["exposure"])) < 1e-6, "another material: its sliders start at rest")
set_value(w.mat_sl["saturation"], 0.0); qa.processEvents()
ok(sorted(w.mat_adj) == [1, 2], "…and the first one keeps its retouch")
w.mat_pick.setChecked(True); w._material_picked(0.8, 0.8); qa.processEvents()
ok(abs(value(w.mat_sl["exposure"]) - 1.5) < 0.05, "going back to the first shows what it had")
hs = w.mat_sl["hue"]
from render_studio import colour_scale as CS
own = CS.main_colour(w.original[w.ids == 2])
ok(all(isinstance(w.mat_sl[k], CS.ReferenceSlider) and w.mat_sl[k].reference == hs.reference for k in ("saturation", "warmth"))
   and isinstance(w.adj["saturation"], CS.ReferenceSlider) and isinstance(w.adj["warmth"], CS.ReferenceSlider),
   "saturation and warmth, of the material and of the whole picture, are colour scales too")
ok(isinstance(hs, CS.ReferenceSlider) and all(abs(a - b) < 1e-6 for a, b in zip(hs.reference, own)),
   "the hue's scale turns the picked material's main colour")
at0 = hs.colour_at(hs.maximum() // 2)
want = M_fx.retouched_colour(own, dict(M_fx.NEUTRAL, exposure=value(w.mat_sl["exposure"])))
ok(max(abs(a - b) for a, b in zip(at0.getRgbF()[:3], want)) < 0.02, "…with the other retouches of the card in it (the exposure)")
w.mat_pick.setChecked(True); w._material_picked(0.5, 0.1); qa.processEvents()
ok(w.mat_sel == 2 and "sky" in w.status.text().lower(), "a click on the sky picks nothing, and says so")
out = tmp / "mat_saved.png"
w.save_to(str(out))
sv = QImage(str(out))
ok(sv.width() == W, "saving keeps the material retouches")
w._reset(); qa.processEvents()
ok(np.array_equal(w.shown, base) and not w.mat_adj and w.mat_sel is None, "Reset retouch: the materials too")
np.savez_compressed(depth_fx.depth_file(mpng), depth=depth)
w.set_image(mpng); qa.processEvents()
ok(w.ids is None and not w.mat_box.isVisible(), "a render without the materials: no Material card")

# --- only the materials kept (no distances): the Material card, not the Distance one
np.savez_compressed(depth_fx.depth_file(mpng), ids=mids, names=np.array(["Grass", "Gravel"]))
w.set_image(mpng); qa.processEvents()
ok(w.ids is not None and w.mat_box.isVisible() and w.depth is None and not w.dist_box.isVisible(), "materials without distances: only the Material card")
np.savez_compressed(depth_fx.depth_file(mpng), depth=depth)
w.set_image(mpng); qa.processEvents()
ok(w.ids is None and not w.mat_box.isVisible() and w.dist_box.isVisible(), "distances without materials: only the Distance card")

# --- the light of a picture: more or less direct light and reflections
lpng = tmp / "light.png"; save_png(pic, lpng)
shares = np.zeros((H // 2, W // 2, 3), np.uint8); shares[60:, :W // 4, 0] = 255; shares[60:, W // 4:, 2] = 255
np.savez_compressed(depth_fx.depth_file(lpng), light=shares)
w.set_image(lpng); qa.processEvents()
ok(w.light is not None and w.light_box.isVisible() and not w.dist_box.isVisible() and not w.mat_box.isVisible(), "only the light kept: only the Light card")
ok(w.light_rows["direct"].isVisible() and w.light_rows["reflections"].isVisible() and not w.light_rows["bounced"].isVisible(), "…without Bounced, which EEVEE has no share of")
base = w.shown.copy()
set_value(w.light_sl["direct"], 0.0); qa.processEvents()
ok(int(w.shown[250:, :W // 2 - 8].max()) < int(base[250:, :W // 2 - 8].max()) - 20 and np.array_equal(w.shown[:100], base[:100]), "less direct light: the sunlit part darkens, the sky does not")
ok(np.array_equal(w.shown[250:, W // 2 + 8:], base[250:, W // 2 + 8:]), "…and the reflecting part is as it was")
set_value(w.light_sl["direct"], 1.0); set_value(w.light_sl["reflections"], 0.0); qa.processEvents()
ok(int(w.shown[250:, W // 2 + 8:].max()) < int(base[250:, W // 2 + 8:].max()) - 20, "no reflections: the reflecting part darkens")
w._reset(); qa.processEvents()
ok(np.array_equal(w.shown, base) and abs(value(w.light_sl["reflections"]) - 1.0) < 1e-6, "Reset retouch: the light too")
np.savez_compressed(depth_fx.depth_file(lpng), light=shares, depth=depth)
w.set_image(lpng); qa.processEvents()
ok(w.light_box.isVisible() and w.dist_box.isVisible(), "light and distances: both cards")

# --- the PSD of the layers is copied with the picture
src = tmp / "psd_src.png"; save_png(pic, src); (tmp / "psd_src.psd").write_bytes(b"8BPS-test")
w.set_image(src); qa.processEvents()
dst = tmp / "psd_dst.png"
ok(w.save_to(str(dst)) and (tmp / "psd_dst.psd").read_bytes() == b"8BPS-test", "saving a picture that has layers saves the PSD beside the copy, named as it")
src2 = tmp / "no_psd.png"; save_png(pic, src2); w.set_image(src2); qa.processEvents()
w.save_to(str(tmp / "no_psd_copy.png"))
ok(not (tmp / "no_psd_copy.psd").exists(), "a picture without layers: no PSD")

# --- the quick version for a big picture
Hb, Wb = 1200, 2000
big = np.zeros((Hb, Wb, 3), np.uint8); big[:400] = (110, 160, 230); big[400:] = rng.integers(60, 200, (Hb - 400, Wb, 3), dtype=np.uint8)
bd = np.full((Hb, Wb), 1e10, np.float32); bd[400:] = np.linspace(3, 90, Hb - 400, dtype=np.float32)[:, None]
bpng = tmp / "big.png"; save_png(big, bpng); np.savez_compressed(depth_fx.depth_file(bpng), depth=bd)
w.set_image(bpng); qa.processEvents()
set_value(w.dist["dof"], 1.0); qa.processEvents()
ok(w.shown.shape == (Hb, Wb, 3) and w._distance_pending, "a big picture: the sliders show a quick version, of the picture's size")
full = w.picture()
ok(not w._distance_pending and full.width() == Wb, "…and what is copied or saved is made at its own size")
# --- a depth that does not fit is not used
np.savez_compressed(depth_fx.depth_file(bpng), depth=bd[:10])
w.set_image(bpng); qa.processEvents()
ok(w.depth is None and not w.dist_box.isVisible(), "distances of another size are not used")

print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)

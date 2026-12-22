"""The opacity map of a texture set: a solid surface (ambientCG's Asphalt012 brings one) leaves it out by itself, a fence uses
it, and in the editor either can be changed («No map» / «Texture set: …»). argv: <ingetrazo-src> <render-studio repo>"""
import copy, os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
SRC, REPO = [os.path.abspath(a) for a in sys.argv[1:3]]
sys.path[:0] = [SRC, REPO]
from PySide6.QtWidgets import QApplication
qa = QApplication.instance() or QApplication([])
from PySide6.QtGui import QColor, QImage
from core.materials import Material
from core.scene import Scene
from render_studio import material_editor as ME, pbr

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w)
    if not c: fails.append(w)

folder = tempfile.mkdtemp()
def a_set(asset, maps=("Color", "NormalGL", "Displacement", "Roughness", "Metalness", "AmbientOcclusion", "Opacity")):
    for what in maps:
        img = QImage(8, 8, QImage.Format_RGB32); img.fill(QColor(128, 128, 128))
        img.save(os.path.join(folder, f"{asset}_1K-JPG_{what}.jpg"))
    return os.path.join(folder, f"{asset}_1K-JPG_Color.jpg")

pics = {n: a_set(n) for n in ("Asphalt012", "Fence003", "AsphaltDamage001", "RoadLines004")}
ok(pbr.find_maps(pics["Asphalt012"]).get("opacity_unused") is True, "asphalt: its opacity map is left out")
ok(pbr.find_maps(pics["Asphalt012"])["normal"].endswith("_NormalGL.jpg"), "…its normal map is not")
for n in ("Fence003", "AsphaltDamage001", "RoadLines004"):
    ok("opacity_unused" not in pbr.find_maps(pics[n]), f"{n}: its opacity map is used")
ok(pbr.solid_surface("x.jpg", {"source": "ambientcg", "id": "Asphalt012"})
   and not pbr.solid_surface("Asphalt012_1K-JPG_Color.jpg", {"source": "ambientcg", "id": "Fence003"}), "the manifest's id comes first")
ok(not pbr.solid_surface("Tiles012.jpg") and not pbr.solid_surface("x.jpg", {"source": "polyhaven", "id": "Tiles012"}),
   "a picture from anywhere else is not guessed at")

scene = Scene()
for n in ("Asphalt012", "Fence003"):
    scene.materials[n] = Material(n, texture={"path": pics[n], "sw": 1.0, "sh": 1.0})
scene.materials["Bricks001"] = Material("Bricks001", texture={"path": a_set("Bricks001", ("Color", "NormalDX")), "sw": 1.0, "sh": 1.0})
scene.materials["Plain"] = Material("Plain", color=(0.4, 0.3, 0.2))
class App:
    def __init__(self): self.scene = scene; self.viewport = None; self.data = {}
    def document_data(self, d=None): return copy.deepcopy(self.data) if self.data else d
    def set_document_data(self, v): self.data = copy.deepcopy(v)
app = App(); ed = ME.MaterialEditor(app, "en")
row = ed.maps["opacity"]
texts = lambda r=row: [r.source.itemText(i) for i in range(r.source.count())]
def source(name, key="opacity"):
    return (((app.data.get("materials") or {}).get(name) or {}).get("maps") or {}).get(key, {}).get("source")
def pick(r, i):
    r.source.setCurrentIndex(i); r._source_chosen(i); ed._flush()

ed.select("Fence003")
ok(texts()[:2] == ["Texture set: opacity", "No map"], f"a fence: the set's map, or none ({texts()})")
ok(row.uses_set() and not row.isHidden(), "…in use, with the map's options open")
ok("opacity" in ed.set_label.text(), f"…and said under the picture ({ed.set_label.text()})")
pick(row, 1)
ok(source("Fence003") == "none" and not row.uses_set(), "«No map» takes it away")
ok("opacity" not in ed.set_label.text(), "…also from the line under the picture")
ok(not row.invert.isVisibleTo(ed) and not row.contrast.isVisibleTo(ed), "…with nothing to invert")

ed.select("Asphalt012")
ok(texts()[:2] == ["No map", "Texture set: opacity"] and row.source.currentIndex() == 0, f"asphalt: no map to start ({texts()})")
ok(not row.uses_set() and "opacity" not in ed.set_label.text(), "…and the set's is not said to be used")
pick(row, 1)
ok(source("Asphalt012") == "set" and row.uses_set(), "…but it can be asked for")
ed.select("Fence003")
ok(source("Fence003") == "none" and row.source.currentText() == "No map", "the fence's choice is shown again")
ed.maps["roughness"].invert.setChecked(False); ed._set_slider("bump", 0.2); ed._changed(); ed._flush()
ok(source("Fence003") == "none", "…and stays when another setting changes")
pick(row, 0)
ok(source("Fence003") is None and row.uses_set(), "back to the set's map: nothing kept in the settings")
ed.select("Asphalt012")
ok(row.source.currentData() == "set", "the asphalt's choice is shown again")
pick(row, 0)
ok(source("Asphalt012") is None, "…and taken back")

for key in ("roughness", "metallic"):
    r = ed.maps[key]
    ok(r.source.itemData(1) == "none", f"{key}: «No map» too")
    pick(r, 1)
    ok(source("Asphalt012", key) == "none", "…kept in the settings")
ok("rough_min" not in ed.shown_controls(), "without a roughness map there is no range to set")
# relief and ambient occlusion
bump, ao = ed.maps["bump"], ed.maps["ao"]
ok(bump.uses_set() and "set_relief" in ed.shown_controls() and "normal" in ed.set_label.text(), "relief: the set's normal map to start")
i = [b[0] for b in ME._RELIEF_BUTTONS].index("none")
bump._button_chosen(i); ed._flush()
ok(source("Asphalt012", "bump") == "none" and not bump.uses_set(), "…and a button takes it away")
ok(not {"bump", "set_relief", "relief_height"} & ed.shown_controls() and "map:bump" in ed.shown_controls(), "…with nothing else to set")
ok("normal" not in ed.set_label.text() and "displacement" not in ed.set_label.text(), "…nor said to be used")
ok(ao.uses_set() and ao.isVisibleTo(ed) and texts(ao) == ["Texture set: ambient occlusion", "No map"], f"ambient occlusion ({texts(ao)})")
pick(ao, 1)
ok(source("Asphalt012", "ao") == "none" and "ao_strength" not in ed.shown_controls() and "map:ao" in ed.shown_controls(), "…taken away too")
ed.select("Fence003")
ok(bump.uses_set() and ao.uses_set(), "another material keeps its own")
ed.select("Asphalt012")
ok(bump.buttons.currentData() == "none" and ao.source.currentData() == "none", "…and the choices are shown again")
bump._button_chosen(0); pick(ao, 0)
ok(source("Asphalt012", "bump") is None and source("Asphalt012", "ao") is None, "…and taken back")
ok(all("" in [v for v, _l in s] and (k == "bump") == ("none" in [v for v, _l in s]) for k, s in ME._SOURCES.items()),
   "every setting with a picture has a way out of it")

# an image of one's own for the relief: one button, heights and normals told apart
flat = os.path.join(folder, "my_normals.png")
img = QImage(8, 8, QImage.Format_RGB32); img.fill(QColor(128, 128, 255)); img.save(flat)
heights = pics["Fence003"]
answer = [""]
ME.QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (answer[0], ""))
bump.own_file.click(); ed._flush()
ok(source("Asphalt012", "bump") is None, "cancelling the dialog changes nothing")
ok(bump.own_file.isVisibleTo(ed), "the relief offers an image file")
answer[0] = heights
bump.own_file.click(); ed._flush()
own = app.data["materials"]["Asphalt012"]
ok(own["maps"]["bump"]["source"] == "file" and own["maps"]["bump"]["path"] == heights and own["bump"] > 0, "…a grey one is heights")
ok("normal" not in ed.set_label.text() and "displacement" not in ed.set_label.text(), "…instead of the set's relief")
answer[0] = flat
bump.own_file.click(); ed._flush()
ok(source("Asphalt012", "bump") == "normal", "…a bluish one is normals")
bump._button_chosen(0); ed._flush()

# the set's displacement map: left out by its normal map, chosen with «Heights»
ok("normal" in ed.set_label.text() and "displacement" not in ed.set_label.text(), "with a normal map the displacement is not said to be used")
asked = []
ME.QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (asked.append(1), (answer[0], ""))[1])
bump._button_chosen([b[0] for b in ME._RELIEF_BUTTONS].index("file")); ed._flush()
got = app.data["materials"]["Asphalt012"]["maps"]["bump"]
ok(got["source"] == "file" and got["path"].endswith("Asphalt012_1K-JPG_Displacement.jpg"), "«Heights» takes the set's displacement without asking")
ok("displacement" in ed.set_label.text() and "normal" not in ed.set_label.text(), "…and it is said to be used, not the normal map")
press = lambda kind: (bump.buttons.button(kind).click(), ed._flush())
press("normal")
got = app.data["materials"]["Asphalt012"]["maps"]["bump"]
ok(got["source"] == "normal" and got["path"].endswith("_NormalGL.jpg") and "normal" in ed.set_label.text(), "«Normals» takes the set's normal map")
ok(not asked, "…and neither asks for a file")
press("")

# without a set: greyed, until there is an image of one's own to read one way or the other
ed.select("Plain")
usable = lambda: [bump.buttons.button(k).isEnabled() for k in ("file", "normal")]
ok(usable() == [False, False] and bump.own_file.isEnabled(), "no set: «Heights» and «Normals» greyed, «Image file…» not")
answer[0] = heights
bump.own_file.click(); ed._flush()
ok(source("Plain", "bump") == "file" and usable() == [True, True], "…with an image of one's own both can be pressed")
asked.clear(); press("normal")
got = app.data["materials"]["Plain"]["maps"]["bump"]
ok(got["source"] == "normal" and got["path"] == heights and not asked, "…the same image read as normals")
press("")
ok(source("Plain", "bump") is None and usable() == [False, False], "…and back to automatic")

# a set with only a DirectX normal map
ed.select("Bricks001")
ok(usable() == [False, True], "a set with no displacement: «Heights» greyed")
press("normal")
ok(app.data["materials"]["Bricks001"]["maps"]["bump"].get("flip_green") is True, "a DirectX normal map keeps its green turned")
press("")

ed.select("Plain")
ok(not ao.isVisibleTo(ed), "no ambient occlusion without a set")
ok(texts() == ["No map", "Picture (B/W)", "Image file…"], f"a material with no set: as before ({texts()})")

# one material's opacity picture does not pass to the next
row.set_file(pics["Fence003"]); ed._flush()
ok(source("Plain") == "file", "an opacity picture chosen for one material")
ed.select("Asphalt012"); ed._set_slider("bump", 0.3); ed._changed(); ed._flush()
ok(source("Asphalt012") is None and not row.path, "…does not pass to the next one edited")
ed.select("Plain")
ok(row.path == pics["Fence003"], "…and is still the first one's")
print("FAILED" if fails else "ALL PASSED", len(fails))
sys.exit(1 if fails else 0)

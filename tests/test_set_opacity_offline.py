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
normal, bump, ao = ed.maps["normal"], ed.maps["bump"], ed.maps["ao"]
said = lambda what: what in ed.set_label.text()
amounts = lambda: ed.shown_controls() & {"bump", "set_relief", "set_heights", "relief_height"}
ed.set_expert(True)
ok(texts(normal) == ["Texture set: normal", "No map", "Image file…"] and normal.uses_set(), f"normals: the set's to start ({texts(normal)})")
ok(texts(bump) == ["No map", "Texture set: displacement", "Fine grain", "Woven threads", "Picture (B/W)", "Image file…"]
   and not bump.uses_set() and said("normal") and not said("displacement"), f"displacement: none beside a normal map ({texts(bump)})")
ok(amounts() == {"set_relief"}, "…one amount, the normals'")
pick(bump, 1)
ok(source("Asphalt012", "bump") == "set" and said("normal") and said("displacement") and amounts() == {"set_relief", "set_heights"},
   "the set's displacement on top of its normals, each with its amount")
pick(normal, 1)
ok(source("Asphalt012", "normal") == "none" and said("displacement") and not said("normal") and amounts() == {"set_heights"}, "…or alone")
pick(bump, 0)
ok(source("Asphalt012", "bump") is None and not amounts() and not said("normal") and not said("displacement"), "…or no relief at all")
ok(ao.uses_set() and ao.isVisibleTo(ed) and texts(ao) == ["Texture set: ambient occlusion", "No map"], f"ambient occlusion ({texts(ao)})")
pick(ao, 1)
ok(source("Asphalt012", "ao") == "none" and "ao_strength" not in ed.shown_controls() and "map:ao" in ed.shown_controls(), "…taken away too")
ed.select("Fence003")
ok(normal.uses_set() and ao.uses_set(), "another material keeps its own")
ed.select("Asphalt012")
ok(normal.source.currentData() == "none" and ao.source.currentData() == "none", "…and the choices are shown again")
pick(normal, 0); pick(ao, 0)
ok(source("Asphalt012", "normal") is None and source("Asphalt012", "ao") is None, "…and taken back")
ok(all(s[0][0] == "" for s in ME._SOURCES.values()), "every setting with a picture has a way out of it")

# a file of one's own: only «Image file…» asks, once in each setting
asked, answer = [], [""]
ME.QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (asked.append(1), (answer[0], ""))[1])
for r in ed.maps.values():
    ok([v for v, _l in ME._SOURCES[r.key]].count("file") == (r.key != "ao"), f"{r.key}: one way to choose a file")
pick(normal, 2)
ok(asked and source("Asphalt012", "normal") is None, "cancelling the dialog changes nothing")
answer[0] = pics["Fence003"]
pick(normal, 2)
ok(source("Asphalt012", "normal") == "file" and not said("normal") and source("Asphalt012", "bump") is None, "one's own normals replace the set's")
pick(bump, bump.source.findData("file"))
got = app.data["materials"]["Asphalt012"]
ok(got["maps"]["bump"]["source"] == "file" and got["maps"]["normal"]["source"] == "file" and got["bump"] == 0.5, "…and one's own heights go on top")
pick(bump, 0); pick(normal, 0)

# a set with only a DirectX normal map
ed.select("Bricks001")
ok(normal.flip.isVisibleTo(ed) and normal.flip.currentData() is True and "maps" not in (app.data["materials"].get("Bricks001") or {}),
   "a DirectX set: said so, nothing kept")
ok(texts(bump)[:2] == ["No map", "Fine grain"], "…no displacement in it")
normal.flip.setCurrentIndex(0); normal._flip_chosen(0); ed._flush()
ok(app.data["materials"]["Bricks001"]["maps"]["normal"] == {"source": "set", "flip_green": False}, "…and can be told otherwise")
ed.select("Plain"); ed.select("Bricks001")
ok(normal.source.currentIndex() == 0 and normal.uses_set() and normal.flip.currentData() is False, "…shown again")
normal.flip.setCurrentIndex(1); normal._flip_chosen(1); ed._flush()
ok("maps" not in app.data["materials"]["Bricks001"], "…and taken back")

# without a set the displacement is guessed, and can be none
ed.select("Plain")
ok(texts(bump)[:2] == ["Automatic", "No map"] and texts(normal) == ["No map", "Image file…"], f"no set ({texts(bump)}, {texts(normal)})")
pick(bump, 1)
ok(source("Plain", "bump") == "none" and not amounts(), "…no displacement")
pick(bump, 0)

# what was kept when the relief was one setting
old = {"type": "generic", "roughness": 0.4, "metallic": 0.0, "bump": 0.6, "glow": 0.0,
       "maps": {"bump": {"source": "normal", "path": answer[0], "size": 1.0, "flip_green": True}}}
app.data["materials"]["Plain"] = copy.deepcopy(old)
ed.select("Fence003"); ed.select("Plain")
ok(app.data["materials"]["Plain"] == old, "an earlier material is not rewritten by looking at it")
ok(normal.source.currentData() == "file" and normal.flipped() and abs(ed._get("set_relief") - 1.2) < 1e-6
   and bump.source.currentData() == "none", "…its normal map is in Normals, with the same strength")
ed.sliders["roughness"].setValue(70); ed._flush()
got = app.data["materials"]["Plain"]
ok(set(got["maps"]) == {"normal", "bump"} and got["maps"]["normal"]["flip_green"] and got["set_relief"] == 1.2, "…and kept so once changed")
del app.data["materials"]["Plain"]
ed.select("Fence003")

ed.select("Plain")
ok(not ao.isVisibleTo(ed), "no ambient occlusion without a set")
ed.set_expert(False)
ed.select("Asphalt012")
ok(not ao.isVisibleTo(ed) and not normal.flip.isVisibleTo(ed) and not ed.set_label.isVisibleTo(ed), "the simple view: the finer ones wait in Expert")
ok(all(ed.maps[k].isVisibleTo(ed) for k in ("normal", "bump", "roughness", "metallic", "opacity")), "…and the maps are in view")
ed.select("Plain")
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

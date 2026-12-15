"""The X-ray preset through the REAL pipeline (the panel's render job, the real Blender), in EEVEE and in Cycles on the CPU, and that
turning it off leaves the picture as it was. argv: <ingetrazo-src> <render-studio repo> <out dir> <blender.exe>"""
import hashlib, json, os, subprocess, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
SRC, REPO, OUT = [os.path.abspath(a) for a in sys.argv[1:4]]
BLENDER = sys.argv[4]
sys.path[:0] = [SRC, REPO, os.path.join(REPO, "tests")]
from pathlib import Path
from PySide6.QtWidgets import QApplication
qa = QApplication.instance() or QApplication([])
from PySide6.QtGui import QImage
import reference_cases as R
from render_studio import look_model as M, params as P, preset_files

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w, flush=True)
    if not c: fails.append(w)

panel = R.panel()
Path(OUT).mkdir(parents=True, exist_ok=True)
work = Path(tempfile.mkdtemp())
xray_preset = {k: s for k, _n, s in preset_files.builtins()}["xray"]

def render(name, settings, samples=None):
    job, script, data = R.job_of(panel, settings, work / name)
    raw = json.loads(job.read_text(encoding="utf-8"))
    raw.pop("serve", None)
    raw["output"] = str(Path(OUT) / f"{name}.png")
    raw["studio"].pop("live", None)                       # the final picture's scene, not the draft's
    raw["samples"] = samples or 48
    job.write_text(json.dumps(raw), encoding="utf-8")
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", str(script), "--", str(job)], capture_output=True, text=True, timeout=900)
    log = r.stdout + r.stderr
    img = QImage(raw["output"])
    if img.isNull() or "Traceback" in log or "style failed" in log:
        print(log[-2500:])
    return img, log

def share(img, test):
    n = hit = 0
    for y in range(0, img.height(), 2):
        for x in range(0, img.width(), 2):
            c = img.pixelColor(x, y); n += 1; hit += bool(test(c.red(), c.green(), c.blue()))
    return hit / max(1, n)
orange = lambda r, g, b: r > g + 20 and r > b + 35
digest = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

def with_engine(settings, engine):
    return dict(settings, engine=engine)

real, _ = render("real_eevee", with_engine({"look": "clear"}, "eevee"))
ok(not real.isNull() and share(real, orange) > 0.05, f"to compare: real materials, orange walls ({share(real, orange):.1%})")
x_e, log = render("xray_eevee", with_engine(xray_preset, "eevee"))
ok(not x_e.isNull() and "x-ray" in log and "style failed" not in log, "EEVEE: the X-ray ran in the scene (log says so), no failure")
ok(share(x_e, orange) < share(real, orange) * 0.7, f"EEVEE: the orange walls are gone or faint ({share(x_e, orange):.1%} against {share(real, orange):.1%})")
corner = lambda img: sum(img.pixelColor(x, y).lightness() for x in range(4, 60) for y in range(200, 262)) / (56 * 62)
ok(abs(corner(x_e) - corner(real)) < 0.2 * 255, f"EEVEE: the ground stays, not transparent (lightness {corner(x_e):.0f} against {corner(real):.0f})")
x_c, log = render("xray_cycles", with_engine(xray_preset, "cycles"), samples=16)
ok(not x_c.isNull() and "x-ray" in log and "style failed" not in log, "Cycles (CPU): the X-ray ran in the scene, no failure")
ok(share(x_c, orange) < share(real, orange) * 0.7, f"Cycles: the orange walls are gone or faint ({share(x_c, orange):.1%})")
# turned off again: the same picture as the first time (the same bytes), nothing was kept anywhere
real2, _ = render("real_eevee_again", with_engine({"look": "clear"}, "eevee"))
ok(not real2.isNull() and real2 == real, "off again: every pixel of the picture is the same as before (the file bytes carry a timestamp)")
print("FAILED" if fails else "ALL OK"); sys.exit(1 if fails else 0)

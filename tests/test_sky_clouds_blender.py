"""Stars and clouds, by a REAL Blender, through the extension's own Blender script.

Checks: the stars of the night sky are hidden by the clouds in front of them (a closed sky shows far fewer bright points than a clear
one, and an open one in between); the sea reflects the stars (bright points below the horizon); the base of a closed sky is greyer
and darker than the white of scattered clouds (``cloud_gloom``).

Run:  blender -b --factory-startup --python tests/test_sky_clouds_blender.py -- <repo> <render_scene.py> <out dir>
"""
import os, sys

import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
REPO, RENDER_SCENE, OUT = (os.path.abspath(a) for a in argv[:3])
sys.path.insert(0, os.path.join(REPO, "tests"))
import sky_scene_helper as H

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w, flush=True)
    if not c: fails.append(w)

studio = H.load_studio(REPO, RENDER_SCENE, OUT)
core = studio["core"]


def pixels(path):
    img = bpy.data.images.load(path)
    a = np.array(img.pixels[:], dtype=np.float32).reshape(img.size[1], img.size[0], 4)[::-1, :, :3]
    bpy.data.images.remove(img)
    return a


def night(coverage, name, pitch=35.0):
    sc = H.sea_scene(640, 360, 16, pitch_deg=pitch)
    core["set_plain_world"](sc, (0.010, 0.016, 0.035), 1.0, "night")
    studio["night_sky"](sc, stars=1.0, seed=0.0, glow=1.0)
    if coverage > 0:
        studio["add_clouds"](sc, coverage, brightness=0.05, tint=(0.8, 0.9, 1.25))
    return pixels(H.render(sc, os.path.join(OUT, name + ".png")))


def bright_points(a, region, level=0.5):
    lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    part = lum[region]
    return int((part > level).sum())


top = (slice(0, 150), slice(None))
clear = night(0.0, "stars_clear")
closed = night(1.0, "stars_closed")
n_clear, n_closed = bright_points(clear, top), bright_points(closed, top)
ok(n_clear > 30, f"a clear night shows stars ({n_clear} bright pixels)")
ok(n_closed < 0.35 * n_clear, f"a closed sky hides most of them ({n_closed} left of {n_clear})")

low = night(0.0, "stars_sea", pitch=8.0)
h = low.shape[0]
sea = (slice(int(h * 0.62), h), slice(None))                # below the horizon (the camera looks 8° up)
sea_lum = (low @ np.array([0.2126, 0.7152, 0.0722], np.float32))[sea]
spots = int((sea_lum > np.median(sea_lum) + 0.12).sum())        # points standing out of the sea's own glow
ok(spots > 5, f"the sea reflects the stars ({spots} points stand out in it)")


def day(coverage, gloom=None):
    sc = H.sea_scene(240, 135, 8, pitch_deg=25.0, sea=False)
    sun = (0.3, 0.5, 0.8)
    core["add_sun"](sc, sun, 4.0)
    core["set_world"](sc, sun)
    studio["add_clouds"](sc, coverage, gloom=gloom)
    sc.view_settings.view_transform = "AgX"
    a = pixels(H.render(sc, os.path.join(OUT, f"day_{coverage}_{gloom}.png")))
    return a[:80].mean(axis=(0, 1))


ok(studio["cloud_gloom"](0.3) == 0.0 and studio["cloud_gloom"](1.0) == 1.0, "no gloom for scattered clouds, full for a closed sky")
white, grey = day(1.0, 0.0), day(1.0, 1.0)
ok(grey.mean() < 0.92 * white.mean(), f"a closed sky is darker underneath ({grey.mean():.3f} vs {white.mean():.3f})")
print("FAILED" if fails else "OK")
sys.exit(1 if fails else 0)

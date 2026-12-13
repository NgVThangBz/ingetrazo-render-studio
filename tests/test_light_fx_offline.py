"""Retouching the light of a finished picture (render_studio/light_fx.py): arrays only. argv: <ingetrazo-src> <render-studio repo>"""
import os, sys
sys.path[:0] = [os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.getcwd()]
import numpy as np
from render_studio import light_fx as L

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w)
    if not c: fails.append(w)

H, W = 40, 60
rgb = np.full((H, W, 3), (120, 130, 140), np.uint8)
light = np.zeros((H // 2, W // 2, 3), np.uint8)
light[:, :15, 0] = 255                            # left half: all direct light
light[:, 15:, 2] = 255                            # right half: all reflection
N = dict(L.NEUTRAL)
ok(L.apply(rgb, light, N) is rgb, "all gains at 1: the picture itself")
ok(L.apply(rgb, None, dict(N, direct=0.0)) is rgb, "no light kept: the picture itself")
ok(L.is_neutral(dict(N, direct=1.003)) and not L.is_neutral(dict(N, direct=1.2)), "a slider at rest (half a step off) is neutral")
ok(L.has(light, "direct") and L.has(light, "reflections") and not L.has(light, "bounced"), "which lights the render has")

dark = L.apply(rgb, light, dict(N, direct=0.0))
ok(int(dark[20, 5].max()) < 5 and np.array_equal(dark[20, 55], rgb[20, 55]), "no direct light: the sun side goes dark, the reflections side is as it was")
bright = L.apply(rgb, light, dict(N, direct=2.0))
ok(bright[20, 5].astype(int).sum() > rgb[20, 5].astype(int).sum() + 60 and np.array_equal(bright[20, 55], rgb[20, 55]), "double direct light: brighter there only")
refl = L.apply(rgb, light, dict(N, reflections=0.0))
ok(int(refl[20, 55].max()) < 5 and np.array_equal(refl[20, 5], rgb[20, 5]), "no reflections: the reflecting side goes dark, the other is as it was")
ok(np.array_equal(L.apply(rgb, light, dict(N, bounced=0.0)), rgb), "a light the render does not have changes nothing")
half = L.apply(rgb, light, dict(N, direct=0.5))
ok(int(half[20, 5].astype(int).sum()) < int(rgb[20, 5].astype(int).sum()) and int(half[20, 5].astype(int).sum()) > int(dark[20, 5].astype(int).sum()), "in between: in between")
mid = L.apply(rgb, light, dict(N, direct=0.0))[20, 28:32].astype(int).sum(1)
ok(mid[0] <= mid[1] <= mid[2] <= mid[3] and mid[0] < mid[3], f"the half-size shares are smoothed at the border, no step ({mid.tolist()})")
big = np.zeros((900, 1600, 3), np.uint8); bl = np.zeros((450, 800, 3), np.uint8); bl[..., 0] = 128
import time; t = time.time(); L.apply(big, bl, dict(N, direct=0.5)); dt = time.time() - t
ok(dt < 1.5, f"1600×900 is quick ({dt:.2f} s)")
print(f"\n{len(fails)} failure(s)"); sys.exit(1 if fails else 0)

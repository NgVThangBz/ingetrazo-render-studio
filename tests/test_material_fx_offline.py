"""Retouching one material of a finished picture (render_studio/material_fx.py): arrays only, no Blender, no window.
argv: <ingetrazo-src> <render-studio repo> (the first is not needed here)"""
import os, sys
sys.path[:0] = [os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.getcwd()]
import numpy as np
from render_studio import material_fx as M

fails = []
def ok(c, w):
    print(("PASS " if c else "FAIL ") + w)
    if not c: fails.append(w)

H, W = 60, 90
rgb = np.zeros((H, W, 3), np.uint8)
rgb[:] = (120, 130, 140)                                  # a wall
rgb[:, 45:] = (200, 60, 60)                               # a red door on the right half
ids = np.zeros((H, W), np.int16)
ids[:, :45] = 1
ids[:, 45:] = 2
NEUTRAL = dict(M.NEUTRAL)

ok(M.apply(rgb, ids, {}) is rgb, "nothing asked: the picture itself")
ok(M.apply(rgb, ids, {2: NEUTRAL}) is rgb, "a neutral retouch: the picture itself")
ok(M.is_neutral(NEUTRAL) and not M.is_neutral(dict(NEUTRAL, hue=10)), "neutral means every value at its resting place")
ok(M.apply(rgb, np.zeros((5, 5), np.int16), {2: dict(NEUTRAL, hue=90)}) is rgb, "ids that do not fit the picture: left alone")

out = M.apply(rgb, ids, {2: dict(NEUTRAL, exposure=1.0)})
ok(out[30, 70].astype(int).sum() > rgb[30, 70].astype(int).sum() + 60, "exposure up: the material is lighter")
ok(np.array_equal(out[:, :40], rgb[:, :40]), "…and the other material is untouched")
ok(np.array_equal(rgb[30, 70], (200, 60, 60)), "…and the picture it was given is not changed")

grey = M.apply(rgb, ids, {2: dict(NEUTRAL, saturation=0.0)})
ok(int(grey[30, 70].max()) - int(grey[30, 70].min()) <= 2, "saturation 0: the material goes grey")
ok(np.array_equal(grey[:, :40], rgb[:, :40]), "…only that one")

turned = M.apply(rgb, ids, {2: dict(NEUTRAL, hue=120)})
r, g, b = (int(v) for v in turned[30, 70])
ok(b > r and b > g, f"hue +120°: red turns towards blue ({r},{g},{b})")
back = M.apply(turned, ids, {2: dict(NEUTRAL, hue=-120)})
ok(np.abs(back[30, 70].astype(int) - rgb[30, 70].astype(int)).max() <= 15, f"…and −120° brings it back, near enough ({back[30, 70].tolist()})")
y0 = 0.299 * 200 + 0.587 * 60 + 0.114 * 60
y1 = 0.299 * r + 0.587 * g + 0.114 * b
ok(abs(y0 - y1) < 6, "hue keeps the lightness")

warm = M.apply(rgb, ids, {1: dict(NEUTRAL, warmth=1.0)})
ok(warm[30, 10, 0] > rgb[30, 10, 0] and warm[30, 10, 2] < rgb[30, 10, 2], "warmth: more red, less blue")

vals = dict(NEUTRAL, exposure=1.0)
edge = M.apply(rgb, ids, {2: vals})
full = M.retouch_region(rgb, vals)
mid = int(edge[30, 45].astype(int).sum())
ok(int(rgb[30, 45].astype(int).sum()) < mid < int(full[30, 45].astype(int).sum()), "the border between two materials is soft: a blend of the retouched and the original")
ok(np.array_equal(edge[:, :43], rgb[:, :43]), "…which spills one pixel at most onto the neighbour")

both = M.apply(rgb, ids, {1: dict(NEUTRAL, exposure=-1.0), 2: dict(NEUTRAL, exposure=1.0)})
ok(both[30, 10].astype(int).sum() < rgb[30, 10].astype(int).sum() < both[30, 70].astype(int).sum() + 200 and both[30, 10].sum() < 300, "two materials, each its own retouch")

small = np.zeros((H, W), np.int16); small[20:24, 30:35] = 3
sm = M.apply(rgb, small, {3: dict(NEUTRAL, exposure=1.0)})
changed = np.argwhere((sm != rgb).any(2))
ok(changed[:, 0].min() >= 19 and changed[:, 0].max() <= 24 and changed[:, 1].min() >= 29 and changed[:, 1].max() <= 35, "a small material: only its own place changes")
ok(M.apply(rgb, ids, {9: dict(NEUTRAL, hue=90)}).tolist() == rgb.tolist(), "a material that is not in the picture: nothing happens")

ok(M.id_at(ids, 70, 30) == 2 and M.id_at(ids, -5, 999) == 1 and M.id_at(np.zeros((3, 3), np.int16), 1, 1) == 0, "the material under a click (0 = sky), clicks outside taken at the edge")
big = np.zeros((900, 1600, 3), np.uint8); bids = np.zeros((900, 1600), np.int16); bids[100:200, 100:300] = 1
import time
t = time.time(); M.apply(big, bids, {1: dict(NEUTRAL, hue=30, exposure=0.5)}); dt = time.time() - t
ok(dt < 1.0, f"a small material on a big picture is quick ({dt:.2f} s)")

print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)

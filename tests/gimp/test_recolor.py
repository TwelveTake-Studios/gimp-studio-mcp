import pytest

pytestmark = pytest.mark.gimp

RED = (200, 30, 40, 255)
SHADE = (170, 20, 30, 255)
RED_HALF = (200, 30, 40, 128)
WHITE = (255, 255, 255, 255)
NEAR_WHITE = (248, 246, 250, 255)
CLEAR = (0, 0, 0, 0)
BLACK = (0, 0, 0, 255)
GREEN = (20, 160, 60, 255)
ROW = [RED, SHADE, RED_HALF, WHITE, NEAR_WHITE, CLEAR, BLACK, GREEN]

_BUILD = """
rows = args["rows"]
w, h = len(rows[0]), len(rows)
img = Gimp.Image.new(w, h, Gimp.ImageBaseType.RGB)
alpha = bool(args["alpha"])
kind = Gimp.ImageType.RGBA_IMAGE if alpha else Gimp.ImageType.RGB_IMAGE
layer = Gimp.Layer.new(img, "art", w, h, kind, 100, Gimp.LayerMode.NORMAL)
img.insert_layer(layer, None, 0)
fmt = "R'G'B'A u8" if alpha else "R'G'B' u8"
n = 4 if alpha else 3
data = bytes(v for row in rows for px in row for v in px[:n])
buf = layer.get_buffer()
buf.set(Gegl.Rectangle.new(0, 0, w, h), fmt, data)
buf.flush()
_result = {"image": img.get_id(), "layer": layer.get_id()}
"""

_READ = """
img = find_image(args["image"])
layer = img.get_layers()[0]
w, h = layer.get_width(), layer.get_height()
data = layer.get_buffer().get(Gegl.Rectangle.new(0, 0, w, h), 1.0, "R'G'B'A u8",
                              Gegl.AbyssPolicy.NONE)
px = [tuple(data[i:i + 4]) for i in range(0, len(data), 4)]
sel = compat.selection_bounds(img)
_result = {"rows": [px[r * w:(r + 1) * w] for r in range(h)],
           "channels": len(img.get_channels()),
           "selection": list(sel[1:]) if sel[0] else None,
           "lock": layer.get_lock_alpha()}
"""

_DELETE = """
img = Gimp.Image.get_by_id(args["i"])
if img is not None and img.is_valid():
    img.delete()
"""


@pytest.fixture
def grp(load_group):
    return load_group("color_tone")


@pytest.fixture
def make(gimp):
    made = []

    def build(rows, alpha=True):
        r = gimp.run(_BUILD, args={"rows": rows, "alpha": alpha}, undo_group=False).to_dict()
        assert r["ok"], r["error"]
        made.append(r["result"]["image"])
        return r["result"]["image"]

    yield build
    for image in made:
        gimp.run(_DELETE, args={"i": image}, undo_group=False)


def read(gimp, image):
    r = gimp.run(_READ, args={"image": image}, undo_group=False).to_dict()
    assert r["ok"], r["error"]
    result = r["result"]
    result["rows"] = [[tuple(p) for p in row] for row in result["rows"]]
    return result


def linear(v):
    c = v / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def encoded(c):
    v = c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
    return round(255 * v)


def near(a, b, tol=1):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def shifted(px, frm, to):
    return tuple(max(0, min(255, p + (t - f))) for p, f, t in zip(px[:3], frm[:3], to[:3])) + (px[3],)


def test_a_swap_keeps_shading_edges_and_transparency(gimp, grp, make):
    image = make([ROW])
    r = grp._recolor(gimp, swaps=[{"from": "#c81e28", "to": "#003cc8"}], image=image)
    assert r["ok"], r["error"]
    [row] = read(gimp, image)["rows"]
    blue = (0, 60, 200)
    assert near(row[0], (0, 60, 200, 255))
    assert near(row[1], shifted(SHADE, RED, blue))
    assert near(row[2], (0, 60, 200, 128))
    assert row[3:] == ROW[3:]
    [swap] = r["result"]["swaps"]
    assert swap["changed_pixels"] == 3
    assert swap["share_of_art"] == round(3 / 7, 4)


def test_swaps_apply_together_to_the_original_colors(gimp, grp, make):
    image = make([ROW])
    r = grp._recolor(gimp, swaps=[{"from": "#c81e28", "to": "white"},
                                  {"from": "white", "to": "black"}], image=image)
    assert r["ok"], r["error"]
    [row] = read(gimp, image)["rows"]
    assert near(row[0], WHITE)
    assert near(row[3], BLACK)
    assert near(row[4], (0, 0, 0, 255))
    assert row[5:] == ROW[5:]
    assert [s["changed_pixels"] for s in r["result"]["swaps"]] == [3, 2]


def test_keep_shading_off_paints_the_exact_color(gimp, grp, make):
    image = make([ROW])
    r = grp._recolor(gimp, swaps=[{"from": [200, 30, 40], "to": [0, 60, 200]}],
                     keep_shading=False, image=image)
    assert r["ok"], r["error"]
    [row] = read(gimp, image)["rows"]
    assert near(row[0], (0, 60, 200, 255))
    assert near(row[1], (0, 60, 200, 255))
    assert near(row[2], (0, 60, 200, 128))
    assert row[3:] == ROW[3:]


def test_to_recolors_every_visible_pixel_and_keeps_alpha(gimp, grp, make):
    image = make([ROW])
    r = grp._recolor(gimp, to="#111111", image=image)
    assert r["ok"], r["error"]
    [row] = read(gimp, image)["rows"]
    for before, after in zip(ROW, row):
        if before[3]:
            assert near(after, (17, 17, 17, before[3]))
        else:
            assert after[3] == 0
    assert r["result"]["swaps"][0]["changed_pixels"] == 7


def test_softness_fades_the_change_past_the_tolerance(gimp, grp, make):
    base = (200, 30, 40)
    row = [base + (255,)] + [(200, 30 + k, 40, 255) for k in (41, 46, 51, 56)]
    image = make([row], alpha=False)
    r = grp._recolor(gimp, swaps=[{"from": list(base), "to": [200, 30, 140]}],
                     tolerance=0.15, softness=0.05, image=image)
    assert r["ok"], r["error"]
    [out] = read(gimp, image)["rows"]
    blues = [px[2] for px in out]
    assert blues[0] == 140
    for px, k in zip(out[1:], (41, 46, 51, 56)):
        d = k / 255.0
        weight = 1.0 if d <= 0.15 else max(0.0, (0.2 - d) / 0.05)
        mixed = (1 - weight) * linear(40) + weight * linear(140)
        assert abs(px[2] - encoded(mixed)) <= 2, (k, px, encoded(mixed))
    assert blues[1] > blues[2] > blues[3] >= blues[4] == 40
    swap = r["result"]["swaps"][0]
    assert swap["changed_pixels"] == 3 and swap["partial_pixels"] == 2
    assert any("only partly changed 2 of its 3 pixels" in w for w in r["warnings"])


def test_an_active_selection_limits_the_change_and_is_kept(gimp, grp, make):
    image = make([ROW, ROW])
    sel = gimp.run("img = find_image(args['i'])\n"
                   "img.select_rectangle(Gimp.ChannelOps.REPLACE, 0, 1, 8, 1)",
                   args={"i": image}, undo_group=False).to_dict()
    assert sel["ok"], sel["error"]
    r = grp._recolor(gimp, swaps=[{"from": "#c81e28", "to": "#003cc8"}], image=image)
    assert r["ok"], r["error"]
    state = read(gimp, image)
    assert state["rows"][0] == ROW
    assert near(state["rows"][1][0], (0, 60, 200, 255))
    assert r["result"]["swaps"][0]["changed_pixels"] == 3
    assert state["selection"] == [0, 1, 8, 1]


def test_nothing_is_left_behind(gimp, grp, make):
    image = make([ROW])
    r = grp._recolor(gimp, swaps=[{"from": "#c81e28", "to": "#003cc8"}], keep_shading=False,
                     image=image)
    assert r["ok"], r["error"]
    state = read(gimp, image)
    assert state["channels"] == 0
    assert state["selection"] is None
    assert state["lock"] is False


def test_a_color_that_is_not_in_the_art_warns(gimp, grp, make):
    image = make([ROW])
    r = grp._recolor(gimp, swaps=[{"from": [90, 90, 250], "to": "white"}], image=image)
    assert r["ok"], r["error"]
    assert r["result"]["swaps"][0]["changed_pixels"] == 0
    assert any("matched no pixels" in w for w in r["warnings"])
    assert read(gimp, image)["rows"][0] == ROW


def test_close_swaps_are_kept_apart(gimp, grp, make):
    image = make([ROW])
    r = grp._recolor(gimp, swaps=[{"from": [200, 30, 40], "to": "white"},
                                  {"from": [170, 20, 30], "to": "black"}], image=image)
    assert r["ok"], r["error"]
    [row] = read(gimp, image)["rows"]
    assert near(row[0], WHITE)
    assert near(row[1], BLACK)
    assert sum("to keep them apart" in w for w in r["warnings"]) == 2
    for swap in r["result"]["swaps"]:
        assert swap["tolerance"] + swap["softness"] < 15 / 255.0


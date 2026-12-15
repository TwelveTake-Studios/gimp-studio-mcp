import os

import pytest

pytestmark = pytest.mark.gimp

DPI = 150.0

_TINY = """
w = args["w"]; h = args["h"]
img = Gimp.Image.new(w, h, Gimp.ImageBaseType.RGB)
img.set_resolution(150.0, 150.0)
layer = Gimp.Layer.new(img, "t", w, h, Gimp.ImageType.RGBA_IMAGE, 100.0, Gimp.LayerMode.NORMAL)
img.insert_layer(layer, None, 0)
layer.fill(Gimp.FillType.TRANSPARENT)
img.select_rectangle(Gimp.ChannelOps.REPLACE, 0, 0, w, h)
Gimp.context_push()
Gimp.context_set_foreground(compat.color(args["col"]))
layer.edit_fill(Gimp.FillType.FOREGROUND)
Gimp.context_pop()
Gimp.Selection.none(img)
Gimp.file_save(Gimp.RunMode.NONINTERACTIVE, img, Gio.File.new_for_path(args["path"]))
img.delete()
"""

_COUNT = "_result = len(Gimp.get_images())"

_DELETE = """
img = Gimp.Image.get_by_id(args["i"])
if img is not None and img.is_valid():
    img.delete()
"""


@pytest.fixture
def grp(load_group):
    return load_group("print_dtf")


@pytest.fixture
def tiny(gimp, tmp_path):
    def make(name, w, h, col):
        path = str(tmp_path / name)
        r = gimp.run(_TINY, args={"w": w, "h": h, "col": col, "path": path},
                     undo_group=False).to_dict()
        assert r["ok"], r["error"]
        return path
    return make


def count(gimp):
    r = gimp.run(_COUNT, undo_group=False).to_dict()
    assert r["ok"], r["error"]
    return r["result"]


def pixels(path):
    from PIL import Image
    im = Image.open(path).convert("RGBA")
    return im, im.load()


def ink_boxes(path, color):
    im, px = pixels(path)
    w, h = im.size
    seen = set()
    boxes = []
    for y in range(h):
        for x in range(w):
            if (x, y) in seen or px[x, y][:3] != color or px[x, y][3] == 0:
                continue
            stack, xs, ys = [(x, y)], [], []
            seen.add((x, y))
            while stack:
                cx, cy = stack.pop()
                xs.append(cx)
                ys.append(cy)
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen \
                            and px[nx, ny][:3] == color and px[nx, ny][3]:
                        seen.add((nx, ny))
                        stack.append((nx, ny))
            boxes.append((min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1))
    return sorted(boxes, key=lambda b: (b[1], b[0]))


def test_copies_place_each_design_that_many_times(gimp, grp, tiny, tmp_path):
    a = tiny("a.png", 60, 40, "#0000ff")
    b = tiny("b.png", 50, 30, "#00ff00")
    out = str(tmp_path / "sheet.png")
    before = count(gimp)
    r = grp._gang_sheet(gimp, [{"path": a, "copies": 3}, b], out, sheet_width_in=4.0,
                        dpi=DPI, gutter_in=0.1)
    assert r["ok"], r["error"]
    res = r["result"]
    assert res["placed"] == 4
    assert len(ink_boxes(out, (0, 0, 255))) == 3
    assert len(ink_boxes(out, (0, 255, 0))) == 1
    assert res["sheets"] == [{"path": out, "sheet_px": res["sheet_px"],
                              "length_in": round(res["sheet_px"][1] / DPI, 3), "placed": 4}]
    assert res["total_length_in"] == res["sheets"][0]["length_in"]
    assert count(gimp) == before + 1
    gimp.run(_DELETE, args={"i": res["image"]}, undo_group=False)


def test_grid_centers_designs_in_equal_cells(gimp, grp, tiny, tmp_path):
    a = tiny("a.png", 80, 60, "#0000ff")
    b = tiny("b.png", 40, 20, "#ff0000")
    out = str(tmp_path / "grid.png")
    r = grp._gang_sheet(gimp, [a, b], out, sheet_width_in=4.0, dpi=DPI, gutter_in=0.1,
                        layout="grid", columns=2)
    assert r["ok"], r["error"]
    gutter = 15
    [blue] = ink_boxes(out, (0, 0, 255))
    [red] = ink_boxes(out, (255, 0, 0))
    assert blue == (gutter, gutter, 80, 60)
    assert red == (gutter + 80 + gutter + 20, gutter + 20, 40, 20)
    assert r["result"]["columns"] == 2
    gimp.run(_DELETE, args={"i": r["result"]["image"]}, undo_group=False)


def test_a_long_order_is_split_into_numbered_sheets(gimp, grp, tiny, tmp_path):
    a = tiny("a.png", 400, 100, "#0000ff")
    out = str(tmp_path / "order.png")
    before = count(gimp)
    r = grp._gang_sheet(gimp, [{"path": a, "copies": 5}], out, sheet_width_in=4.0, dpi=DPI,
                        gutter_in=0.1, max_length_in=2.0)
    assert r["ok"], r["error"]
    res = r["result"]
    paths = [s["path"] for s in res["sheets"]]
    assert paths == [str(tmp_path / ("order-%d.png" % i)) for i in (1, 2, 3)]
    assert [s["placed"] for s in res["sheets"]] == [2, 2, 1]
    assert all(s["sheet_px"][1] <= 300 for s in res["sheets"])
    assert res["total_length_in"] == round(sum(s["sheet_px"][1] for s in res["sheets"]) / DPI, 3)
    assert "image" not in res and not os.path.exists(out)
    for path, n in zip(paths, (2, 2, 1)):
        assert len(ink_boxes(path, (0, 0, 255))) == n
        _im, _px = pixels(path)
        assert _im.info.get("dpi", (DPI,))[0] == pytest.approx(DPI, abs=0.5)
    assert count(gimp) == before


def test_a_design_longer_than_the_sheet_limit_is_skipped(gimp, grp, tiny, tmp_path):
    a = tiny("a.png", 50, 50, "#0000ff")
    tall = tiny("tall.png", 50, 400, "#ff0000")
    out = str(tmp_path / "s.png")
    r = grp._gang_sheet(gimp, [a, {"path": tall, "copies": 2}], out, sheet_width_in=4.0,
                        dpi=DPI, gutter_in=0.1, max_length_in=2.0)
    assert r["ok"], r["error"]
    [skip] = r["result"]["skipped"]
    assert skip["path"] == tall and skip["copies"] == 2
    assert "too long for the 2 in maximum sheet length" in skip["error"]
    assert any("tall.png (2 copies)" in w for w in r["warnings"])
    gimp.run(_DELETE, args={"i": r["result"]["image"]}, undo_group=False)


@pytest.mark.parametrize("style", ["corners", "lines"])
def test_cut_marks_sit_in_the_gutter_around_each_design(gimp, grp, tiny, tmp_path, style):
    a = tiny("a.png", 60, 40, "#0000ff")
    out = str(tmp_path / "marks.png")
    r = grp._gang_sheet(gimp, [{"path": a, "copies": 2}], out, sheet_width_in=4.0, dpi=DPI,
                        gutter_in=0.2, cut_marks=style, mark_color="#ff0000",
                        mark_width_pt=1.0, mark_length_in=0.1)
    assert r["ok"], r["error"]
    assert r["warnings"] == []
    mw = round(1.0 / 72 * DPI)
    designs = ink_boxes(out, (0, 0, 255))
    assert len(designs) == 2
    im, px = pixels(out)
    for x, y, w, h in designs:
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                assert px[xx, yy][:3] == (0, 0, 255)
        corner = (x - 2 * mw, y - 2 * mw)
        assert px[corner][:3] == (255, 0, 0) and px[corner][3] == 255
        arm = round(0.1 * DPI) - 1
        assert px[corner[0] + arm, corner[1]][3] == 255
        assert px[corner[0], corner[1] + arm][3] == 255
        assert px[x + w + 2 * mw - 1 - arm, y + h + 2 * mw - 1][3] == 255
        assert px[x - mw, y][3] == 0
        mid_top = (x + w // 2, y - 2 * mw)
        assert (px[mid_top][3] == 255) == (style == "lines")
    marks = ink_boxes(out, (255, 0, 0))
    assert len(marks) == (2 if style == "lines" else 8)


def test_labels_go_under_each_design_outside_its_cut_marks(gimp, grp, tiny, tmp_path):
    a = tiny("Front.png", 120, 40, "#0000ff")
    out = str(tmp_path / "labels.png")
    plain = grp._gang_sheet(gimp, [a], str(tmp_path / "plain.png"), sheet_width_in=4.0,
                            dpi=DPI, gutter_in=0.1)
    r = grp._gang_sheet(gimp, [a, {"path": a, "label": "A much longer label than the art"}],
                        out, sheet_width_in=4.0, dpi=DPI, gutter_in=0.1, cut_marks="lines",
                        mark_color="#ff0000", labels=True, label_size_pt=10,
                        label_color="#00aa00")
    assert r["ok"], r["error"]
    assert r["result"]["sheet_px"][1] > plain["result"]["sheet_px"][1]
    designs = ink_boxes(out, (0, 0, 255))
    im, px = pixels(out)
    mw = round(1.0 / 72 * DPI)
    for x, y, w, h in designs:
        below = [(xx, yy) for yy in range(y + h + 2 * mw, im.size[1])
                 for xx in range(x - 2 * mw, x + w + 2 * mw)
                 if px[xx, yy][3] and px[xx, yy][1] > 100 and px[xx, yy][0] < 100]
        assert below, "no label under the design at %s" % ((x, y),)
        inside = [(xx, yy) for yy in range(y - 2 * mw, y + h + 2 * mw)
                  for xx in range(x - 2 * mw, x + w + 2 * mw)
                  if px[xx, yy][3] and px[xx, yy][1] > 100 and px[xx, yy][0] < 100]
        assert inside == []
        assert min(yy for _xx, yy in below) >= y + h + 2 * mw
        assert all(x <= xx < x + w for xx, _yy in below)
    for gid in (plain["result"]["image"], r["result"]["image"]):
        gimp.run(_DELETE, args={"i": gid}, undo_group=False)


def test_too_many_grid_columns_is_refused_and_nothing_is_saved(gimp, grp, tiny, tmp_path):
    a = tiny("a.png", 200, 50, "#0000ff")
    out = str(tmp_path / "g.png")
    before = count(gimp)
    r = grp._gang_sheet(gimp, [a], out, sheet_width_in=4.0, dpi=DPI, gutter_in=0.1,
                        layout="grid", columns=3)
    assert r["ok"] is False
    assert "3 columns of 200 px do not fit" in r["error"]["message"]
    assert not os.path.exists(out)
    assert count(gimp) == before


def test_a_gutter_too_narrow_for_marks_warns(gimp, grp, tiny, tmp_path):
    a = tiny("a.png", 60, 40, "#0000ff")
    r = grp._gang_sheet(gimp, [{"path": a, "copies": 2}], str(tmp_path / "n.png"),
                        sheet_width_in=4.0, dpi=DPI, gutter_in=0.02, cut_marks="corners")
    assert r["ok"], r["error"]
    assert any("marks of neighboring designs may touch" in w for w in r["warnings"])
    gimp.run(_DELETE, args={"i": r["result"]["image"]}, undo_group=False)

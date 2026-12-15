from __future__ import annotations

import random

import pytest

from gimp_mcp.tools import print_dtf as pd

_NS: dict = {}
exec(pd._GANG_LAYOUT_SRC, _NS)
layout = _NS["_gang_layout"]


def items(*sizes):
    return [{"key": i, "w": w, "h": h} for i, (w, h) in enumerate(sizes)]


def places(plan):
    return [[(p["key"], p["x"], p["y"]) for p in s["places"]] for s in plan["sheets"]]


def test_rows_match_the_shelf_packer():
    plan = layout(items((80, 60), (60, 90), (100, 50)), 200, 10, "rows", None, None, 0)
    assert places(plan) == [[(0, 10, 10), (1, 100, 10), (2, 10, 110)]]
    assert plan["sheets"][0]["height"] == 170
    assert plan["skipped"] == []


def test_a_label_band_adds_height_under_each_design():
    plan = layout(items((80, 60), (60, 90)), 200, 10, "rows", None, None, 20)
    assert plan["sheets"][0]["height"] == 10 + 90 + 20 + 10


def test_a_long_order_splits_into_sheets_no_longer_than_the_limit():
    plan = layout(items(*[(85, 100)] * 7), 200, 10, "rows", None, 250, 0)
    assert [len(s["places"]) for s in plan["sheets"]] == [4, 3]
    assert all(s["height"] <= 250 for s in plan["sheets"])
    assert places(plan)[1][0] == (4, 10, 10)


def test_a_design_longer_than_the_limit_is_skipped():
    plan = layout(items((50, 50), (50, 300), (50, 50)), 200, 10, "rows", None, 200, 0)
    assert plan["skipped"] == [1]
    assert [p["key"] for p in plan["sheets"][0]["places"]] == [0, 2]


def test_grid_cells_take_the_largest_design_and_center_the_rest():
    plan = layout(items((80, 60), (40, 20), (60, 90)), 300, 10, "grid", None, None, 0)
    assert plan["columns"] == 3
    [sheet] = places(plan)
    assert sheet[0] == (0, 10, 25)
    assert sheet[1] == (1, 100 + 20, 10 + 35)
    assert sheet[2] == (2, 190 + 10, 10)
    assert plan["sheets"][0]["height"] == 10 + 90 + 10


def test_grid_columns_can_be_fixed_and_must_fit():
    plan = layout(items(*[(50, 50)] * 5), 300, 10, "grid", 2, None, 0)
    assert plan["columns"] == 2
    assert [y for _k, _x, y in places(plan)[0]] == [10, 10, 70, 70, 130]
    with pytest.raises(ValueError, match="5 columns of 60 px do not fit"):
        layout(items((60, 60)), 300, 10, "grid", 5, None, 0)


def test_grid_splits_by_whole_rows():
    plan = layout(items(*[(50, 50)] * 7), 200, 10, "grid", None, 140, 0)
    assert plan["columns"] == 3
    assert [len(s["places"]) for s in plan["sheets"]] == [6, 1]
    assert all(s["height"] <= 140 for s in plan["sheets"])


def test_nothing_fits_gives_no_sheets():
    for kind in ("rows", "grid"):
        plan = layout(items((50, 300)), 200, 10, kind, None, 100, 0)
        assert plan["sheets"] == [] and plan["skipped"] == [0]


@pytest.mark.parametrize("kind", ["rows", "grid"])
@pytest.mark.parametrize("seed", range(25))
def test_random_orders_never_overlap_or_leave_the_sheet(kind, seed):
    rng = random.Random(seed)
    gutter, band, sheet_w = rng.choice([0, 5, 12]), rng.choice([0, 15]), rng.randint(300, 700)
    max_len = rng.choice([None, rng.randint(250, 900)])
    its = items(*[(rng.randint(10, sheet_w - 2 * gutter), rng.randint(10, 240))
                  for _ in range(rng.randint(1, 40))])
    plan = layout(its, sheet_w, gutter, kind, None, max_len, band)
    seen = list(plan["skipped"])
    for sheet in plan["sheets"]:
        boxes = []
        for p in sheet["places"]:
            seen.append(p["key"])
            x0, y0 = p["x"], p["y"]
            x1, y1 = x0 + p["w"], y0 + p["h"] + band
            assert x0 >= gutter and y0 >= gutter
            assert x1 + gutter <= sheet_w
            assert y1 + gutter <= sheet["height"]
            boxes.append((x0, y0, x1, y1))
        if max_len:
            assert sheet["height"] <= max_len
        for i, a in enumerate(boxes):
            for b in boxes[i + 1:]:
                apart = (a[2] + gutter <= b[0] or b[2] + gutter <= a[0]
                         or a[3] + gutter <= b[1] or b[3] + gutter <= a[1])
                assert apart, (a, b)
    assert sorted(seen) == [it["key"] for it in its]
    if kind == "rows":
        order = [p["key"] for s in plan["sheets"] for p in s["places"]]
        assert order == sorted(order)


def gang_args(**over):
    base = dict(files=["a.png"], out_path="o.png", sheet_width_in=22.0, dpi=300.0,
                gutter_in=0.125, rotate=False, layout="rows", columns=None, max_length_in=None,
                cut_marks="none", mark_color="black", mark_width_pt=1.0, mark_length_in=0.125,
                labels=False, label_size_pt=10.0, label_color="black")
    base.update(over)
    return pd._gang_args(**base)


def test_plain_paths_become_single_copies_labeled_by_file_name():
    args = gang_args(files=["C:/art/Front Logo.png", {"path": "back.png", "copies": 3,
                                                       "label": "Smith, back"}])
    assert args["files"] == [{"path": "C:/art/Front Logo.png", "copies": 1, "label": "Front Logo"},
                             {"path": "back.png", "copies": 3, "label": "Smith, back"}]


@pytest.mark.parametrize("over, message", [
    ({"files": "a.png"}, "files must be a list"),
    ({"files": [{"copies": 2}]}, "file 1 must be a path"),
    ({"files": [{"path": "a.png", "copies": 0}]}, "copies must be a whole number"),
    ({"files": [{"path": "a.png", "copies": 2.5}]}, "copies must be a whole number"),
    ({"files": [{"path": "a.png", "label": 5}]}, "label must be text"),
    ({"layout": "nest"}, "layout must be one of rows, grid"),
    ({"columns": 3}, "columns applies to the grid layout only"),
    ({"layout": "grid", "columns": 0}, "columns must be a whole number"),
    ({"cut_marks": "crop"}, "cut_marks must be one of none, corners, lines"),
    ({"max_length_in": 0}, "max_length_in must be more than zero"),
    ({"gutter_in": -1}, "gutter_in must be zero or more"),
    ({"dpi": "300"}, "dpi must be a number"),
    ({"mark_color": ""}, "mark_color must be a color"),
    ({"label_size_pt": 0}, "label_size_pt must be more than zero"),
])
def test_bad_settings_are_refused(over, message):
    with pytest.raises(ValueError, match=message):
        gang_args(**over)


def test_bad_settings_never_reach_gimp():
    class Ctx:
        def run(self, *a, **k):
            raise AssertionError("GIMP was called")

    r = pd._gang_sheet(Ctx(), ["a.png"], "o.png", layout="nest")
    assert r["ok"] is False and r["error"]["type"] == "InvalidArgument"


def test_skipped_copies_and_notes_become_warnings():
    env = {"ok": True, "warnings": [], "result": {
        "placed": 2, "image": 1,
        "skipped": [{"path": "tall.png", "copies": 3, "error": "too long"}],
        "notes": ["marks may touch"]}}
    out = pd._gang_report(env)
    assert out["warnings"] == ["skipped tall.png (3 copies): too long", "marks may touch"]

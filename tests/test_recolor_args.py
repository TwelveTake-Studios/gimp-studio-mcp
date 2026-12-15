from __future__ import annotations

import pytest

from gimp_mcp.tools import color_tone as ct


class RecordingCtx:
    def __init__(self, result=None, ok=True):
        self.calls = []
        self.result = result
        self.ok = ok

    def run(self, code, *, args=None, image=None, undo_group=True):
        self.calls.append({"code": code, "args": args, "image": image, "undo_group": undo_group})
        from gimp_mcp.bridge.protocol import BridgeResponse
        return BridgeResponse(ok=self.ok, result=self.result)


@pytest.mark.parametrize("kwargs, message", [
    ({}, "give swaps"),
    ({"swaps": [{"from": "red", "to": "blue"}], "to": "black"}, "not both"),
    ({"to": "black", "tolerance": 1.5}, "tolerance must be"),
    ({"to": "black", "softness": -0.1}, "softness must be"),
    ({"to": "black", "tolerance": True}, "tolerance must be"),
    ({"to": ""}, "to must be"),
    ({"to": [1, 2]}, "to must be"),
    ({"swaps": "red"}, "swaps must be a list"),
    ({"swaps": [{"from": "red"}]}, "swap 1 must have"),
    ({"swaps": [{"from": "red", "to": "blue"}, {"from": [1, 2, "x"], "to": "blue"}]},
     "swap 2: from must be"),
])
def test_bad_arguments_are_refused_before_gimp_is_touched(kwargs, message):
    ctx = RecordingCtx()
    r = ct._recolor(ctx, **kwargs)
    assert r["ok"] is False
    assert r["error"]["type"] == "InvalidArgument"
    assert message in r["error"]["message"]
    assert ctx.calls == []


def test_good_arguments_reach_gimp_as_data():
    ctx = RecordingCtx(result={"art_pixels": 10, "swaps": [], "capped": []})
    ct._recolor(ctx, swaps=[{"from": "#ff0000", "to": [0, 0, 255], "extra": 1}],
                tolerance=0.2, softness=0, keep_shading=False, layer="Logo", image=3)
    [call] = ctx.calls
    assert call["code"] == ct._RECOLOR_CODE
    assert call["image"] == 3 and call["undo_group"] is True
    assert call["args"] == {"image": 3, "layer": "Logo",
                            "swaps": [{"from": "#ff0000", "to": [0, 0, 255]}], "to": None,
                            "tolerance": 0.2, "softness": 0.0, "keep_shading": False}


def report(swaps, art=100, capped=()):
    env = {"ok": True, "result": {"art_pixels": art, "swaps": swaps, "capped": list(capped)},
           "warnings": ["earlier"]}
    return ct._recolor_report(env)


def test_the_report_adds_each_swaps_share_of_the_art():
    out = report([{"from": "red", "to": "blue", "changed_pixels": 25}])
    assert out["result"]["swaps"][0]["share_of_art"] == 0.25
    assert out["warnings"] == ["earlier"]


def test_a_swap_that_matched_nothing_warns():
    out = report([{"from": "red", "to": "blue", "changed_pixels": 0}])
    assert any("swap from red matched no pixels" in w for w in out["warnings"])


def test_a_swap_that_took_nearly_all_the_art_warns():
    out = report([{"from": "red", "to": "blue", "changed_pixels": 95}])
    assert any("changed 95% of the art" in w for w in out["warnings"])
    out = report([{"from": "red", "to": "blue", "changed_pixels": 89}])
    assert out["warnings"] == ["earlier"]


def test_recoloring_the_whole_art_does_not_warn_about_taking_it_all():
    out = report([{"to": "black", "changed_pixels": 100}])
    assert out["warnings"] == ["earlier"]
    out = report([{"to": "black", "changed_pixels": 0}], art=0)
    assert any("no visible pixels" in w for w in out["warnings"])


def test_lowered_tolerances_are_reported():
    out = report([], capped=[{"from": "red", "near": "#c00", "tolerance": 0.05,
                              "softness": 0.0167}])
    assert any("swap from red is close to the swap from #c00" in w and "0.050" in w
               for w in out["warnings"])


def test_a_failed_run_is_passed_through():
    env = {"ok": False, "result": None, "error": {"type": "ValueError", "message": "x"}}
    assert ct._recolor_report(env) is env


def test_a_swap_that_mostly_tinted_pixels_warns():
    out = report([{"from": "red", "to": "green", "changed_pixels": 40, "partial_pixels": 10}])
    assert any("only partly changed 10 of its 40 pixels" in w for w in out["warnings"])
    out = report([{"from": "red", "to": "green", "changed_pixels": 40, "partial_pixels": 3}])
    assert out["warnings"] == ["earlier"]

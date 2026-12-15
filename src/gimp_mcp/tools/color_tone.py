"""Group H — Color & tone.

All ops are DESTRUCTIVE (edit pixels in place): each passes image=image AND
"image" in args, with undo_group=True so the bridge wraps it as one undo step.
Targets resolve via find_drawable(args.get("image"), args.get("layer")).

In GIMP 3.0 these became Drawable METHODS (not PDB procs); levels/curves work in
0.0-1.0 float space (see api_risks). Impl functions are module-level for testing.

Tools:
  - levels, curves, brightness_contrast
  - hue_saturation, color_balance
  - desaturate (mode), invert, posterize, threshold
  - normalize (auto stretch-contrast; keep_colors preserves hue)
  - recolor (swap ink colors, keeping edges and shading)
"""
from __future__ import annotations

from gimp_mcp.bridge.protocol import error_response

RECOLOR_MOSTLY = 0.9
RECOLOR_PARTIAL = 0.1

# Channel enum resolver, shared by levels/curves/threshold.
_CHANNEL_HELPER = """
def _channel(name):
    n = (name or "value").upper().replace("-", "_")
    try:
        return getattr(Gimp.HistogramChannel, n)
    except Exception:
        return Gimp.HistogramChannel.VALUE
"""

_LEVELS_CODE = _CHANNEL_HELPER + """
d = find_drawable(args.get("image"), args.get("layer"))
ch = _channel(args.get("channel"))
d.levels(ch,
         float(args.get("low_in", 0.0)), float(args.get("high_in", 1.0)),
         True,
         float(args.get("gamma", 1.0)),
         float(args.get("low_out", 0.0)), float(args.get("high_out", 1.0)),
         True)
_result = {"layer": d.get_id(), "image": d.get_image().get_id(), "channel": int(ch)}
"""

# curves: points is a flat [x0,y0,x1,y1,...] control-point list (0.0-1.0).
_CURVES_CODE = _CHANNEL_HELPER + """
d = find_drawable(args.get("image"), args.get("layer"))
ch = _channel(args.get("channel"))
pts = [float(v) for v in (args.get("points") or [])]
d.curves_spline(ch, pts)
_result = {"layer": d.get_id(), "image": d.get_image().get_id(), "channel": int(ch), "num_points": len(pts) // 2}
"""

_BRIGHTNESS_CONTRAST_CODE = """
d = find_drawable(args.get("image"), args.get("layer"))
d.brightness_contrast(float(args.get("brightness", 0.0)),
                      float(args.get("contrast", 0.0)))
_result = {"layer": d.get_id(), "image": d.get_image().get_id()}
"""

_HUE_SATURATION_CODE = """
d = find_drawable(args.get("image"), args.get("layer"))
rname = (args.get("range") or "all").upper().replace("-", "_")
try:
    hr = getattr(Gimp.HueRange, rname)
except Exception:
    hr = Gimp.HueRange.ALL
d.hue_saturation(hr,
                 float(args.get("hue", 0.0)),
                 float(args.get("lightness", 0.0)),
                 float(args.get("saturation", 0.0)),
                 float(args.get("overlap", 0.0)))
_result = {"layer": d.get_id(), "image": d.get_image().get_id(), "range": int(hr)}
"""

_COLOR_BALANCE_CODE = """
d = find_drawable(args.get("image"), args.get("layer"))
rname = (args.get("range") or "midtones").upper().replace("-", "_")
try:
    tm = getattr(Gimp.TransferMode, rname)
except Exception:
    tm = Gimp.TransferMode.MIDTONES
d.color_balance(tm, bool(args.get("preserve_lum", True)),
                float(args.get("cyan_red", 0.0)),
                float(args.get("magenta_green", 0.0)),
                float(args.get("yellow_blue", 0.0)))
_result = {"layer": d.get_id(), "image": d.get_image().get_id(), "range": int(tm)}
"""

_DESATURATE_CODE = """
d = find_drawable(args.get("image"), args.get("layer"))
mname = (args.get("mode") or "luminance").upper().replace("-", "_")
try:
    dm = getattr(Gimp.DesaturateMode, mname)
except Exception:
    dm = Gimp.DesaturateMode.LUMINANCE
d.desaturate(dm)
_result = {"layer": d.get_id(), "image": d.get_image().get_id(), "mode": int(dm)}
"""

_INVERT_CODE = """
d = find_drawable(args.get("image"), args.get("layer"))
try:
    d.invert(bool(args.get("linear", False)))
except TypeError:
    d.invert()
_result = {"layer": d.get_id(), "image": d.get_image().get_id()}
"""

_POSTERIZE_CODE = """
d = find_drawable(args.get("image"), args.get("layer"))
d.posterize(int(args["levels"]))
_result = {"layer": d.get_id(), "image": d.get_image().get_id(), "levels": int(args["levels"])}
"""

_THRESHOLD_CODE = """
def _channel(name):
    n = (name or "value").upper().replace("-", "_")
    try:
        return getattr(Gimp.HistogramChannel, n)
    except Exception:
        return Gimp.HistogramChannel.VALUE
d = find_drawable(args.get("image"), args.get("layer"))
ch = _channel(args.get("channel"))
d.threshold(ch, float(args.get("low", 0.5)), float(args.get("high", 1.0)))
_result = {"layer": d.get_id(), "image": d.get_image().get_id(), "channel": int(ch)}
"""

# Auto-stretch tones to fill the full range (like Colors > Auto > Stretch Contrast).
# Both modes use gegl:stretch-contrast so a flat/solid channel is a NO-OP (Drawable.
# levels_stretch() instead maps a zero-range channel to 0 — it silently blacks out a
# solid fill / white underbase, which is a footgun in a DTF workflow). keep_colors=False
# stretches each channel independently (max contrast, may shift color balance);
# keep_colors=True stretches all channels uniformly so hue is preserved.
_NORMALIZE_CODE = """
d = find_drawable(args.get("image"), args.get("layer"))
keep = bool(args.get("keep_colors", False))
filt = Gimp.DrawableFilter.new(d, "gegl:stretch-contrast", "")
cfg = filt.get_config()
cfg.set_property("keep-colors", keep)
filt.update()
d.merge_filter(filt)
_result = {"layer": d.get_id(), "image": d.get_image().get_id(),
           "keep_colors": keep, "method": "stretch-contrast"}
"""


_RECOLOR_CODE = """
d = find_drawable(args.get("image"), args.get("layer"))
img = d.get_image()
tol = float(args["tolerance"])
soft = float(args["softness"])
keep = bool(args["keep_shading"])
swaps = list(args.get("swaps") or [])
whole = args.get("to")
W, H = d.get_width(), d.get_height()
ox, oy = compat.layer_offsets(d)
IW, IH = img.get_width(), img.get_height()
x0, y0 = max(ox, 0), max(oy, 0)
x1, y1 = min(ox + W, IW), min(oy + H, IH)
if x1 <= x0 or y1 <= y0:
    raise ValueError("layer %s lies outside the canvas, so there is nothing to recolor"
                     % d.get_id())
cw, chh = x1 - x0, y1 - y0
local = Gegl.Rectangle.new(x0 - ox, y0 - oy, cw, chh)
canvas = Gegl.Rectangle.new(x0, y0, cw, chh)
full = Gegl.Rectangle.new(0, 0, cw, chh)

plan = []
for s in swaps:
    fc, tc = compat.color(s["from"]), compat.color(s["to"])
    plan.append({"from": s["from"], "to": s["to"], "fc": fc, "tc": tc,
                 "frgb": compat.rgba(fc)[:3], "tol": tol, "soft": soft})
capped = []
for i, a in enumerate(plan):
    for j, b in enumerate(plan):
        if i == j:
            continue
        gap = max(abs(x - y) for x, y in zip(a["frgb"], b["frgb"])) / 255.0
        if gap == 0:
            raise ValueError("two swaps change the same color %r; give each color once"
                             % (a["from"],))
        limit = gap / 2.0 - 0.5 / 255.0
        reach = a["tol"] + a["soft"]
        if reach > limit:
            scale = max(0.0, limit) / reach
            a["tol"] *= scale
            a["soft"] *= scale
            capped.append({"from": a["from"], "near": b["from"],
                           "tolerance": a["tol"], "softness": a["soft"]})

had_selection = not Gimp.Selection.is_empty(img)
user = Gimp.Selection.save(img) if had_selection else None
made = []
tmp = None
lock = []

def _channel(name, data):
    c = Gimp.Channel.new(img, name, IW, IH, 100.0, compat.color("black"))
    img.insert_channel(c, None, 0)
    made.append(c)
    b = c.get_buffer()
    b.set(canvas, "Y' u8", data)
    b.flush()
    return c

def _select(mask):
    if mask is None:
        Gimp.Selection.all(img)
    else:
        img.select_item(Gimp.ChannelOps.REPLACE, mask)
    if solid_ch is not None:
        img.select_item(Gimp.ChannelOps.INTERSECT, solid_ch)
    if user is not None:
        img.select_item(Gimp.ChannelOps.INTERSECT, user)
    saved = Gimp.Selection.save(img)
    data = saved.get_buffer().get(canvas, 1.0, "Y u8", Gegl.AbyssPolicy.NONE)
    img.remove_channel(saved)
    changed = len(data) - data.count(0)
    return changed, changed - data.count(255)

def _fill(color):
    if not lock:
        try:
            lock.append(d.get_lock_alpha())
            d.set_lock_alpha(True)
        except Exception:
            lock.append(None)
    Gimp.context_push()
    try:
        Gimp.context_set_foreground(color)
        d.edit_fill(Gimp.FillType.FOREGROUND)
    finally:
        Gimp.context_pop()

def _shift(fc, tc):
    f = Gimp.DrawableFilter.new(d, "gegl:color-exchange", "")
    cfg = f.get_config()
    cfg.set_property("from-color", fc)
    cfg.set_property("to-color", tc)
    for prop in ("red-threshold", "green-threshold", "blue-threshold"):
        cfg.set_property(prop, 1.0)
    f.update()
    d.merge_filter(f)

def _lut(t, s):
    out = bytearray(256)
    for v in range(256):
        dv = v / 255.0
        if dv <= t + 1e-9:
            out[v] = 255
        elif s > 0 and dv < t + s:
            out[v] = int(round(255.0 * (t + s - dv) / s))
    return bytes(out)

report = []
try:
    src = d.get_buffer()
    if d.has_alpha():
        rgba = src.get(local, 1.0, "R'G'B'A u8", Gegl.AbyssPolicy.NONE)
        alpha = rgba[3::4]
        del rgba
        solid = alpha.translate(bytes([0] + [255] * 255))
        del alpha
        art = len(solid) - solid.count(0)
        solid_ch = _channel("gimp-mcp recolor art", solid)
        del solid
    else:
        art = cw * chh
        solid_ch = None
    if not plan:
        changed, partial = _select(None)
        if changed:
            _fill(compat.color(whole))
        report.append({"to": whole, "changed_pixels": changed})
    else:
        rgb = src.get(local, 1.0, "R'G'B' u8", Gegl.AbyssPolicy.NONE)
        tmp = Gimp.Image.new(cw, chh, Gimp.ImageBaseType.RGB)
        base = Gimp.Layer.new(tmp, "art", cw, chh, Gimp.ImageType.RGB_IMAGE, 100,
                              Gimp.LayerMode.NORMAL)
        tmp.insert_layer(base, None, 0)
        bb = base.get_buffer()
        bb.set(full, "R'G'B' u8", rgb)
        bb.flush()
        del rgb
        masks = []
        for a in plan:
            top = Gimp.Layer.new(tmp, "from", cw, chh, Gimp.ImageType.RGB_IMAGE, 100,
                                 Gimp.LayerMode.DIFFERENCE_LEGACY)
            tmp.insert_layer(top, None, 0)
            Gimp.context_push()
            try:
                Gimp.context_set_foreground(a["fc"])
                top.edit_fill(Gimp.FillType.FOREGROUND)
            finally:
                Gimp.context_pop()
            vis = Gimp.Layer.new_from_visible(tmp, tmp, "distance")
            tmp.insert_layer(vis, None, 0)
            vis.desaturate(Gimp.DesaturateMode.VALUE)
            dist = vis.get_buffer().get(full, 1.0, "Y' u8", Gegl.AbyssPolicy.NONE)
            tmp.remove_layer(vis)
            tmp.remove_layer(top)
            masks.append(_channel("gimp-mcp recolor mask", dist.translate(_lut(a["tol"], a["soft"]))))
            del dist
        tmp.delete()
        tmp = None
        for a, mask in zip(plan, masks):
            changed, partial = _select(mask)
            if changed:
                if keep:
                    _shift(a["fc"], a["tc"])
                else:
                    _fill(a["tc"])
            report.append({"from": a["from"], "to": a["to"], "tolerance": round(a["tol"], 4),
                           "softness": round(a["soft"], 4), "changed_pixels": changed,
                           "partial_pixels": partial})
finally:
    if tmp is not None:
        tmp.delete()
    if lock and lock[0] is not None:
        d.set_lock_alpha(lock[0])
    if user is not None:
        img.select_item(Gimp.ChannelOps.REPLACE, user)
        img.remove_channel(user)
    else:
        Gimp.Selection.none(img)
    for c in made:
        try:
            img.remove_channel(c)
        except Exception:
            pass
    d.update(0, 0, W, H)

_result = {"image": img.get_id(), "layer": d.get_id(), "art_pixels": art,
           "keep_shading": keep, "swaps": report, "capped": capped}
"""


def _levels(ctx, layer=None, channel="value", low_in=0.0, high_in=1.0,
            gamma=1.0, low_out=0.0, high_out=1.0, image=None):
    return ctx.run(_LEVELS_CODE,
                   args={"image": image, "layer": layer, "channel": channel,
                         "low_in": low_in, "high_in": high_in, "gamma": gamma,
                         "low_out": low_out, "high_out": high_out},
                   image=image, undo_group=True).to_dict()


def _curves(ctx, points, layer=None, channel="value", image=None):
    return ctx.run(_CURVES_CODE,
                   args={"image": image, "layer": layer, "channel": channel,
                         "points": points},
                   image=image, undo_group=True).to_dict()


def _brightness_contrast(ctx, brightness=0.0, contrast=0.0, layer=None, image=None):
    return ctx.run(_BRIGHTNESS_CONTRAST_CODE,
                   args={"image": image, "layer": layer,
                         "brightness": brightness, "contrast": contrast},
                   image=image, undo_group=True).to_dict()


def _hue_saturation(ctx, layer=None, hue=0.0, lightness=0.0, saturation=0.0,
                    overlap=0.0, range="all", image=None):
    return ctx.run(_HUE_SATURATION_CODE,
                   args={"image": image, "layer": layer, "range": range,
                         "hue": hue, "lightness": lightness,
                         "saturation": saturation, "overlap": overlap},
                   image=image, undo_group=True).to_dict()


def _color_balance(ctx, layer=None, range="midtones", cyan_red=0.0,
                   magenta_green=0.0, yellow_blue=0.0, preserve_lum=True, image=None):
    return ctx.run(_COLOR_BALANCE_CODE,
                   args={"image": image, "layer": layer, "range": range,
                         "cyan_red": cyan_red, "magenta_green": magenta_green,
                         "yellow_blue": yellow_blue, "preserve_lum": preserve_lum},
                   image=image, undo_group=True).to_dict()


def _desaturate(ctx, layer=None, mode="luminance", image=None):
    return ctx.run(_DESATURATE_CODE,
                   args={"image": image, "layer": layer, "mode": mode},
                   image=image, undo_group=True).to_dict()


def _invert(ctx, layer=None, linear=False, image=None):
    return ctx.run(_INVERT_CODE,
                   args={"image": image, "layer": layer, "linear": linear},
                   image=image, undo_group=True).to_dict()


def _posterize(ctx, levels, layer=None, image=None):
    return ctx.run(_POSTERIZE_CODE,
                   args={"image": image, "layer": layer, "levels": levels},
                   image=image, undo_group=True).to_dict()


def _threshold(ctx, low=0.5, high=1.0, layer=None, channel="value", image=None):
    return ctx.run(_THRESHOLD_CODE,
                   args={"image": image, "layer": layer, "channel": channel,
                         "low": low, "high": high},
                   image=image, undo_group=True).to_dict()


def _normalize(ctx, keep_colors=False, layer=None, image=None):
    return ctx.run(_NORMALIZE_CODE,
                   args={"image": image, "layer": layer, "keep_colors": keep_colors},
                   image=image, undo_group=True).to_dict()


def _is_color(value) -> bool:
    if isinstance(value, str):
        return bool(value.strip())
    return (isinstance(value, (list, tuple)) and len(value) in (3, 4)
            and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in value))


def _recolor_args(swaps, to, tolerance, softness):
    if swaps and to is not None:
        raise ValueError("give swaps or to, not both")
    if not swaps and to is None:
        raise ValueError("give swaps (pairs of from and to colors) or to (one color for "
                         "the whole art)")
    for name, value in (("tolerance", tolerance), ("softness", softness)):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
            raise ValueError("%s must be a number from 0 to 1 (got %r)" % (name, value))
    if to is not None:
        if not _is_color(to):
            raise ValueError("to must be a color name, #hex or [r, g, b] (got %r)" % (to,))
        return []
    if not isinstance(swaps, (list, tuple)):
        raise ValueError("swaps must be a list of {from, to} pairs")
    out = []
    for i, swap in enumerate(swaps):
        if not isinstance(swap, dict) or "from" not in swap or "to" not in swap:
            raise ValueError("swap %d must have a from and a to color (got %r)" % (i + 1, swap))
        for key in ("from", "to"):
            if not _is_color(swap[key]):
                raise ValueError("swap %d: %s must be a color name, #hex or [r, g, b] (got %r)"
                                 % (i + 1, key, swap[key]))
        out.append({"from": swap["from"], "to": swap["to"]})
    return out


def _recolor_report(env: dict) -> dict:
    result = env.get("result")
    if not env.get("ok") or not isinstance(result, dict):
        return env
    out = dict(env)
    warnings = list(env.get("warnings") or [])
    art = result.get("art_pixels") or 0
    for cap in result.get("capped") or []:
        warnings.append("the swap from %s is close to the swap from %s, so its tolerance was "
                        "lowered to %.3f and its softness to %.3f to keep them apart"
                        % (cap["from"], cap["near"], cap["tolerance"], cap["softness"]))
    for swap in result.get("swaps") or []:
        changed = swap.get("changed_pixels") or 0
        swap["share_of_art"] = round(changed / art, 4) if art else 0.0
        if "from" not in swap:
            if not changed:
                warnings.append("the layer has no visible pixels to recolor")
            continue
        if not changed:
            warnings.append("the swap from %s matched no pixels; check the color with "
                            "color_at" % (swap["from"],))
        elif (swap.get("partial_pixels") or 0) >= RECOLOR_PARTIAL * changed:
            warnings.append("the swap from %s only partly changed %d of its %d pixels, which "
                            "usually means another ink is close to that color and was tinted "
                            "too; read the exact color with color_at, or lower the tolerance "
                            "and softness" % (swap["from"], swap["partial_pixels"], changed))
        elif swap["share_of_art"] >= RECOLOR_MOSTLY:
            warnings.append("the swap from %s changed %d%% of the art; if only part of it was "
                            "meant to change, lower the tolerance"
                            % (swap["from"], round(100 * swap["share_of_art"])))
    out["warnings"] = warnings
    return out


def _recolor(ctx, swaps=None, to=None, tolerance=0.15, softness=0.05, keep_shading=True,
             layer=None, image=None):
    try:
        plan = _recolor_args(swaps, to, tolerance, softness)
    except ValueError as e:
        return error_response("InvalidArgument", str(e))
    env = ctx.run(_RECOLOR_CODE,
                  args={"image": image, "layer": layer, "swaps": plan, "to": to,
                        "tolerance": float(tolerance), "softness": float(softness),
                        "keep_shading": bool(keep_shading)},
                  image=image, undo_group=True).to_dict()
    return _recolor_report(env)


def register(mcp, ctx) -> None:

    @mcp.tool(name="levels")
    def levels(layer: int | str | None = None, channel: str = "value",
               low_in: float = 0.0, high_in: float = 1.0, gamma: float = 1.0,
               low_out: float = 0.0, high_out: float = 1.0,
               image: int | str | None = None) -> dict:
        """Adjust levels on a drawable. channel: value|red|green|blue|alpha.
        Inputs/outputs are 0.0-1.0 floats in LINEAR light, not the 0-255 sRGB values
        color_at reports: a pixel color_at reads as 200 sits at about 0.58 here.
        gamma is the midtone exponent."""
        return _levels(ctx, layer, channel, low_in, high_in, gamma,
                       low_out, high_out, image)

    @mcp.tool(name="curves")
    def curves(points: list[float], layer: int | str | None = None,
               channel: str = "value", image: int | str | None = None) -> dict:
        """Apply a spline curve. `points` = flat [x0,y0,x1,y1,...] control points
        in 0.0-1.0, in LINEAR light like levels (not the sRGB values color_at
        reports). channel: value|red|green|blue|alpha."""
        return _curves(ctx, points, layer, channel, image)

    @mcp.tool(name="brightness_contrast")
    def brightness_contrast(brightness: float = 0.0, contrast: float = 0.0,
                            layer: int | str | None = None,
                            image: int | str | None = None) -> dict:
        """Adjust brightness and contrast. Each ranges -1.0..1.0 (0 = no change)."""
        return _brightness_contrast(ctx, brightness, contrast, layer, image)

    @mcp.tool(name="hue_saturation")
    def hue_saturation(layer: int | str | None = None, hue: float = 0.0,
                       lightness: float = 0.0, saturation: float = 0.0,
                       overlap: float = 0.0, range: str = "all",
                       image: int | str | None = None) -> dict:
        """Adjust hue/lightness/saturation. range: all|red|yellow|green|cyan|blue|
        magenta. hue -180..180, lightness/saturation -100..100, overlap 0..100."""
        return _hue_saturation(ctx, layer, hue, lightness, saturation,
                               overlap, range, image)

    @mcp.tool(name="color_balance")
    def color_balance(layer: int | str | None = None, range: str = "midtones",
                      cyan_red: float = 0.0, magenta_green: float = 0.0,
                      yellow_blue: float = 0.0, preserve_lum: bool = True,
                      image: int | str | None = None) -> dict:
        """Shift color balance for a tonal range: shadows|midtones|highlights.
        Each channel pair is -100..100; preserve_lum keeps luminosity."""
        return _color_balance(ctx, layer, range, cyan_red, magenta_green,
                              yellow_blue, preserve_lum, image)

    @mcp.tool(name="desaturate")
    def desaturate(layer: int | str | None = None, mode: str = "luminance",
                   image: int | str | None = None) -> dict:
        """Convert to grayscale values in place. mode: luminance|luma|lightness|
        average|value."""
        return _desaturate(ctx, layer, mode, image)

    @mcp.tool(name="invert")
    def invert(layer: int | str | None = None, linear: bool = False,
               image: int | str | None = None) -> dict:
        """Invert colors. linear=True inverts in linear light, else perceptual."""
        return _invert(ctx, layer, linear, image)

    @mcp.tool(name="posterize")
    def posterize(levels: int, layer: int | str | None = None,
                  image: int | str | None = None) -> dict:
        """Reduce each channel to `levels` discrete tones (2..255)."""
        return _posterize(ctx, levels, layer, image)

    @mcp.tool(name="threshold")
    def threshold(low: float = 0.5, high: float = 1.0,
                  layer: int | str | None = None, channel: str = "value",
                  image: int | str | None = None) -> dict:
        """Black/white threshold: pixels in [low, high] -> white, else black.
        low/high are 0.0-1.0 on the same sRGB scale as color_at (divide its 0-255
        values by 255). channel: value|red|green|blue|alpha."""
        return _threshold(ctx, low, high, layer, channel, image)

    @mcp.tool(name="normalize")
    def normalize(keep_colors: bool = False, layer: int | str | None = None,
                  image: int | str | None = None) -> dict:
        """Auto-stretch tones to fill the full 0-255 range (like Colors > Auto >
        Stretch Contrast). keep_colors=False (default) stretches each channel
        independently — maximum contrast, but may shift color balance; keep_colors=True
        stretches all channels uniformly to preserve hue (gegl:stretch-contrast)."""
        return _normalize(ctx, keep_colors, layer, image)


    @mcp.tool(name="recolor")
    def recolor(swaps: list[dict] | None = None, to: str | list[float] | None = None,
                tolerance: float = 0.15, softness: float = 0.05, keep_shading: bool = True,
                layer: int | str | None = None, image: int | str | None = None) -> dict:
        """Change ink colors in a layer, for colorways or a light-shirt version.

        swaps: [{"from": color, "to": color}, ...], applied together: every pixel is
        matched against the ORIGINAL art, so red->white plus white->black in one call
        does not turn the red black. Colors are names, #hex or [r, g, b] (0-255).
        to: with no swaps, every visible pixel becomes this color (a one-ink logo).
        tolerance (0-1): how far a pixel's color may be from `from` and still change
        fully (largest channel difference, sRGB scale of color_at / 255). Read each
        `from` with color_at: a guessed color can tint a neighboring ink, which the
        result reports in partial_pixels and a warning.
        softness (0-1): a band past the tolerance where the change fades out, so
        antialiased edges blend. Swaps whose colors are closer than
        2 x (tolerance + softness) get both lowered for that swap, with a warning.
        keep_shading=True shifts matched pixels by (to - from), keeping shading and
        highlights; False paints them exactly `to`.
        Transparency never changes; an active selection limits the change. Returns
        per-swap changed_pixels and share_of_art, and warns on a swap that matched
        nothing or changed nearly all the art."""
        return _recolor(ctx, swaps, to, tolerance, softness, keep_shading, layer, image)

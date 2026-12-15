# Changelog

All notable changes to this project are documented here.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.5.1] - 2026-12-15

No plug-in reinstall is needed: the bridge stays at version 0.5.0.

### Changed
- **A missing plug-in is reported in 15 seconds instead of 60.** When the server starts a
  background GIMP and the plug-in is in none of GIMP's profile folders, it stops waiting after
  15 seconds and says to run `gimp-mcp install-plugin`, naming the folders it checked. A plug-in
  found there keeps the full start wait. The new `GIMP_MCP_MISSING_PLUGIN_TIMEOUT` setting changes
  the 15 seconds, for a plug-in installed in another folder GIMP loads plug-ins from.
- **`gimp-mcp doctor`** shows the new wait on its timeouts line.
- **The README and the AI instructions** describe the new error and what to do about it.

## [0.5.0] - 2026-12-15

No plug-in reinstall is needed: the bridge stays at version 0.5.0, and all new code runs in the
server, not inside GIMP.

### Added
- **`recolor` changes ink colors.** It swaps one or more ink colors in a layer at once, for a
  colorway or a light-shirt version. Every pixel is matched against the original art, so swapping
  red to white and white to black in one call does not turn the red black. Matched pixels keep
  their shading and the edges blend (`tolerance` 0.15 and `softness` 0.05 by default);
  `keep_shading=False` paints the exact new color. With `to` alone, every visible pixel becomes
  that color. Transparency never changes, and an active selection limits the change. The result
  reports how much of the art each swap changed. It warns when a swap matched nothing, changed
  nearly all of the art, or only partly changed many pixels, which usually means a neighboring
  ink was tinted. The server now has 120 tools.
- **Gang sheet copies.** `files` takes entries with `copies` and a `label`, alongside plain paths.
- **Gang sheet grid.** `layout="grid"` puts designs in equal cells, centered, in `columns` columns
  or as many as fit.
- **Long orders across several sheets.** `max_length_in` starts a new sheet when the next row would
  pass it, and the sheets are saved as name-1.png, name-2.png beside `out_path`. A design longer
  than the limit is left off with a warning.
- **Cut marks and labels.** `cut_marks="corners"` or `"lines"` draws marks in the gap around each
  design; their color, width and corner length are settings. `labels=True` prints each design's
  label, by default its file name, under it and outside its marks, shrunk or shortened to the
  design's width.
- **Film length.** The result lists every sheet with its length in inches and gives
  `total_length_in`, the film to buy.

### Changed
- **`gang_sheet` keeps its old behavior by default.** Plain paths with no new settings give the
  same sheet as 0.4.1, with the same result fields.
- **The README is rebuilt:** what the server does for transfers, gang sheets and image editing,
  with screenshots, example requests, the shirt presets and a full tool reference.
- **The AI instructions** describe `recolor` and the new gang sheet settings.

### Fixed
- **`gimp_exec` works on the active image.** Code that calls `find_image()` or `find_drawable()`
  without an image now gets the image the other tools use, instead of GIMP's newest image, which
  right after a checkpoint is the checkpoint copy.
- **A relocated GIMP profile is found.** With `GIMP3_DIRECTORY` set, the server looks for the
  running GIMP in that folder, as `install-plugin`, `doctor` and the headless GIMP already did.
- **`gimp-mcp doctor` prints in any console.** Its output uses plain characters, and a character
  the console cannot show is written as an escape instead of stopping the command.
- **A half-written connection file no longer fails the start.** The server waits for the file to
  be complete, within the start timeout for a headless GIMP and the connect timeout for an open
  one.
- **A mismatched plug-in is reported.** If the plug-in in GIMP speaks a different bridge protocol,
  every call stops with an error that names `gimp-mcp install-plugin --force`.

## [0.4.1] - 2026-12-15

No plug-in reinstall is needed: the bridge stays at version 0.5.0, and its only new code runs in
the server, not inside GIMP.

### Changed
- **American spelling** in tool descriptions, messages and the AI instructions ("color", "gray").
  The `heather_gray` and `sport_gray` shirt presets now display as "Heather Gray" and "Sport
  Gray"; preset names and parameters are unchanged.

### Fixed
- **A closed GIMP no longer blocks the server.** When GIMP exits it can leave its connection file
  behind. The server used to keep trying that GIMP, so every tool call failed and no headless GIMP
  was started. The server now checks whether the GIMP named in the file is still running, and
  starts a headless GIMP when it is not. A GIMP that is running but refuses the connection is
  still reported as an error.
- **The server replaces a GIMP that goes away during a session.** If the GIMP in use closes, or
  the server's own headless GIMP stops, the next tool call starts a new headless GIMP and reports
  a warning that images and checkpoints from the old one are not in it.
- **`gimp-mcp doctor` and `gimp-mcp install-plugin` use the right GIMP folder.** A connection file
  left by a GIMP that is no longer running could point them at an older GIMP folder (3.0 instead
  of 3.2). `doctor` now says when the file it finds was left by a closed GIMP.
- **DTF guidance cleans edges after sizing.** The server's AI instructions put the edge clean
  before resizing, and resizing makes hard edges partly transparent again. The instructions and
  the `print_geometry` and `clean_for_dtf` descriptions now put `clean_for_dtf` after
  `print_geometry`. The instructions also stop describing `gang_sheet` as nesting: it lays files
  out in rows.

## [0.4.0] - 2026-10-20

This release updates the server package only. The GIMP bridge plug-in is unchanged from 0.3.4. If
you are upgrading from 0.3.3 or earlier, run `gimp-mcp install-plugin --force` and restart GIMP;
`status` and `gimp-mcp doctor` now report when this is needed.

### Added
- **Timeout settings.** Three environment variables set how long the server waits, in seconds:
  `GIMP_MCP_OPERATION_TIMEOUT` for a single GIMP operation (default 120), `GIMP_MCP_START_TIMEOUT`
  for a headless GIMP to start (default 60) and `GIMP_MCP_CONNECT_TIMEOUT` for connecting to GIMP
  (default 10). `gimp-mcp doctor` reports the values in effect, and `status` and `doctor` report
  any value that is not a usable number of seconds.
- **Bridge version check.** `status` and `gimp-mcp doctor` report a warning when GIMP is running
  an older bridge plug-in than the installed package provides, and name the command that updates
  it.
- **`gimp-mcp --version`** prints the package and bridge versions.

### Fixed
- **The first tool call after GIMP restarts now succeeds.** The server detects a closed connection
  before it sends a request and reconnects to the restarted GIMP. Previously the first call failed
  with a connection error, such as `WinError 10054` on Windows, and only the next call succeeded.
- **Connection failures return a structured error.** When GIMP is not running or cannot be
  reached, every tool, including `set_active_image` and `reset_namespace`, returns `ok: false`
  with an error that names `gimp-mcp doctor`. Previously the request failed with an MCP error
  instead of a structured result.
- **The connection handshake has a time limit.** A process that accepts the connection but never
  responds produces an error after the connect timeout. Previously the server waited indefinitely.
- **`set_active_image` now takes effect.** Tools called without `image` act on the image last
  selected with `set_active_image`, or on an image opened or created after that selection. If the
  selected image is closed, they act on GIMP's first open image. Previously the selection was
  ignored.
- **Checkpoint copies are never the active image.** Previously, after `checkpoint`, tools called
  without `image` edited the checkpoint copy instead of the working image. They now act on the
  working image, and `set_active_image` refuses a checkpoint copy.
- **`gang_sheet` skips designs that are too large for the sheet.** A design wider than the sheet's
  printable width was placed and clipped. It is now skipped and listed in `warnings`. With
  `rotate=True`, a design that fits after a 90-degree rotation is rotated.
- **`gang_sheet` refuses an empty sheet.** When no design can be placed, it saves nothing and
  returns `ok: false` with the reason for each file. If the sheet cannot be saved, the error also
  lists the reason for each skipped file. A missing design file is skipped with a reason instead
  of stopping the whole sheet.
- **`GIMP_MCP_HEADLESS=0` no longer forces headless mode.** The variable accepts `1`, `true`,
  `yes` or `on`, the same values as `GIMP_MCP_NO_EXEC`. Any other value lets the server attach to
  a running GIMP.
- **MCP clients receive the server's version.** The server reported the MCP SDK version, for
  example 1.28.0, as its own. It now reports the package version.
- **Clearer first-run errors.** When the bridge plug-in is not installed, the error names
  `gimp-mcp install-plugin` and `gimp-mcp doctor`. When GIMP's `gimp-console` executable cannot be
  found, the error names `GIMP_MCP_EXE`; it no longer refers to a `--gimp-exe` option that does
  not exist.

## [0.3.4] - 2026-09-29

**After you update, run `gimp-mcp install-plugin --force`, then restart GIMP.** The color fixes
are in the GIMP plug-in, and GIMP loads the new one when it starts.

### Fixed
- **`knockout_background` matched colored shirts to the wrong preset.** In automatic mode it read
  the shirt color and the presets on different scales. A red shirt matched maroon and got
  maroon's removal technique, which can eat reds out of the art. Gray, kelly green and royal
  shirts were also mismatched. Each shirt now matches its own preset. Black and white shirts
  weren't affected.
- **Color values came back on the wrong scale.** `color_at`, `read_region`, `set_fg`, `set_bg` and
  `knockout_background` reported linear-light values, so `#C62828` read as (144, 5, 5). They now
  report the values your hex codes use: (198, 40, 40) for that red. Colors you give as (r, g, b)
  numbers now mean those values too. Hex codes and color names were always right.
- **Saving to a folder that doesn't exist reported success.** `export_image`, `export_dtf_png`,
  `gang_sheet` and `get_bitmap` with `save_to` said the file was saved and wrote nothing. They now
  return an error that names the missing folder.
- **The tool descriptions now say which scale each color tool uses.** `histogram` no longer claims
  that GIMP's own histogram disagrees with `color_at`. `levels` and `curves` take linear-light
  values. `threshold` uses the same scale as `color_at`.

## [0.3.3] - 2026-09-28

### Added
- **Listed in the official MCP Registry** as `com.twelvetake/gimp-studio-mcp`, so MCP clients and
  directories that read the registry can find and install it. The listing is `server.json` in the
  repository.
- A `twelvetake-gimp-studio-mcp` command, the same program as `gimp-mcp`, so
  `uvx twelvetake-gimp-studio-mcp serve` works the way registry-aware clients launch a package.

## [0.3.2] - 2026-07-19

Fixes a silent-data-loss path in `knockout_background` on dark garments, and makes
the tool report what it removed instead of guessing. No tool added or removed.

### Fixed
- **`contiguous=True` was silently ignored in `subtract` mode.** The six dark
  garment presets (black, navy, charcoal, royal, maroon, forest) resolve to
  `subtract` -> `color_to_alpha`, which is global, and the subtract path never
  looked at the flag. A caller asking for interior preservation did not get it and
  got no error. `subtract` now restricts `color_to_alpha` to the border-connected
  background when `contiguous=True`, so artwork in the garment color that is
  ENCLOSED by other art survives. The selection is grown 1px first so the
  anti-aliased transition ring is still thinned -- the soft edge subtract mode
  exists to produce.
- **The border-seed ballot no longer picks a transparent pixel.** Transparent
  pixels store RGB `(0,0,0)`, so for a dark removal color an already-transparent
  border pixel scored a perfect match and won — and a contiguous select seeded on
  transparency yields an empty selection, i.e. a knockout that removed nothing
  while reporting success. Realistic input: a file whose corner was cleared by an
  earlier pass. The ballot now skips transparent pixels, the same guard the
  auto-detect path already applied.
- **`contiguous` no longer reports a removal that did not happen.** In hard mode
  the flag was recorded right after building the selection rather than after the
  clear, so an empty selection reported `contiguous: true` having cleared nothing.
- **`contiguous=True` that cannot be applied now warns.** When no usable border
  seed exists the run falls back to a GLOBAL removal — precisely what `contiguous`
  was asked to prevent — so it now says so and suggests `sample_xy=[x,y]`.
- **Interior removals are no longer silent.** A non-contiguous run now reports
  `enclosed_bbox` and a `warning` when it cleared regions of the removal color
  that are not connected to the border. This is *correct* for letter counters (the
  hole in an O) and donut holes -- background that must knock out so the garment
  shows through -- and *wrong* when those regions were interior artwork. Color
  cannot distinguish the two, so the tool measures, reports, and names the escape
  hatch rather than guessing.

### Added
- Garment presets may carry a `contiguous` hint, honored unless the caller passes
  an explicit value. **No shipped preset sets it** -- enclosed regions of the
  garment color are usually letter counters, and defaulting it on would fill the
  hole in every O, A, B, D, P, R and 0. Opt-in only, pinned by a test.
- `knockout_background` result gains `contiguous` (what was actually applied),
  `contiguous_requested`, `enclosed_bbox` and `warning`.

### Notes
- A *global* subtract from a dark key also thins the alpha of all remaining art
  toward each pixel's own brightest channel (an orange logo lands near 87% alpha).
  That is inherent to color-to-alpha and unchanged here -- but `contiguous=True`
  avoids it entirely, keeping art at full opacity.

## [0.3.1] - 2026-07-19

Honesty release: tools that can never do what they advertise now say so in `ok`,
and the docs stop selling a capability GIMP 3.x does not expose. No tool added or
removed — the surface stays at 119.

### Fixed
- **`undo` / `redo` no longer report success when nothing was rolled back.** GIMP
  3.x has no `gimp-image-undo` / `gimp-image-redo` in its PDB — undo is driven by
  the interactive GUI stack — so both tools always took their unsupported branch
  and still returned `ok: true`. A caller that checks only `ok` read that as a
  real rollback. They now return `ok: false` with an
  `error.type` of `UnsupportedOperation` pointing at `checkpoint()` / `restore()`,
  which are the working rollback primitives. The `{supported, note}` result is
  preserved, and if a future GIMP ever exposes the procs the tools succeed normally.
- **`soft_proof` / `list_profiles` likewise return `ok: false`.** Both are permanent
  capability gaps (soft-proofing is a VIEW-only display simulation in GIMP 3.x;
  libgimp cannot enumerate installed ICC profiles), and both reported `ok: true`
  while doing nothing. Their errors name the alternative that does work —
  `convert_profile` to bake a conversion, explicit `.icc` paths for profile
  assignment, `get_profile` to read an image's own profile.

### Changed
- Docstrings for the four tools above now state plainly that the operation always
  fails on GIMP 3.x and what to use instead, rather than hedging with "it may not".

### Documentation
- README no longer advertises **soft-proof** under Color Management, nor
  **undo/redo** under Safety — neither can be scripted in GIMP 3.x, so listing them
  as capabilities was misleading. The Safety row now names `checkpoint`/`restore`
  as the scriptable rollback path.
- README tool-count fixes: the shields badge said 117 (now 119, matching the prose),
  and the `GIMP_MCP_NO_EXEC=1` note said "116 structured tools" (now 118 — stale
  117-era arithmetic).

## [0.3.0] - 2026-07-18

Cutout-quality + export-safety release. Tool surface 117 → 119.

### Added
- **`cutout_color`** (masks/alpha) — a crisp HARD color knockout: add alpha →
  select-by-color → delete. The WYSIWYG counterpart to `color_to_alpha`'s soft subtract
  (no auto-mode, no defringe, no alpha-clean) — i.e. the by-hand "select by color →
  delete" as one call. Takes an explicit `color` or a `sample_xy` eyedropper, plus
  `threshold` / `contiguous` / `antialias` / `feather`.
- **`foreground_select`** (selections) — edge-aware SUBJECT selection via
  `gimp-drawable-foreground-extract` (SIOX / matting-global, headless). Give a rough hint
  (a bounding box, or the current selection); it builds a trimap
  (shrink→foreground / grow→background / the ring between→unknown), runs matting, and
  replaces the selection with the refined matte — for backgrounds that AREN'T a flat
  color, where color-select fails. See Known issues.

### Changed
- **`knockout_background`: `defringe` and `clean` now default OFF.** The always-on
  `defringe` eroded a 1px ring off the artwork (destroying thin detail) and `clean`
  hardened soft/anti-aliased edges — both degraded output. Both remain available as
  opt-in (`defringe=True` / `clean=True`).
- **`color_to_alpha`: default `transparency_threshold` 0.0 → 0.15**, and its docstring now
  presents it as the recommended SOFT black-knockout path (e.g. `#000000` at ~0.15–0.20).
- **`export_image` is now ALPHA-SAFE.** It previously always flattened, silently dropping
  transparency (ruining a transparent DTF cutout). It is now format-aware: alpha is
  preserved for formats that support it (png/tiff/webp/tga/gif) and flattened only for
  formats that can't (jpg/bmp) or on explicit `flatten=True`; a `warning` is returned
  whenever alpha had to be dropped. New `flatten: bool | None` parameter.

### Known issues
- **`foreground_select`'s bbox hint requires the subject to roughly FILL its box.** The
  shrunk-box interior is treated as definite foreground, so a subject that doesn't fill
  its box (an irregular shape, or several subjects with background between them) keeps
  that interior background — only the edge band is refined. Use a rough OUTLINE *selection*
  for irregular subjects; cutting a subject out of a busy scene (people in a crowd, etc.)
  needs an external model (rembg / u²-net) — on the roadmap, not built in.

## [0.2.0] - 2026-07-10

### Added
- **Server-level AI `instructions`.** The MCP server now ships a concise orientation
  string (surfaced to the model on connect via FastMCP's `instructions`): the session
  mental model, the DTF/print golden path, and the load-bearing gotchas — e.g.
  `print_geometry` *resamples* vs `export_dtf_png` `dpi=` only *tags*, `fill` ignores the
  active selection, and `trim_to_content` uses the full alpha bbox — pointing to each
  tool's own docstring for params. Lives in `gimp_mcp/instructions.py`; a Tier-1 test
  pins its presence and wiring.

### Changed
- **Sharper agent-facing DTF/metadata docstrings** (behavior-verified): `export_dtf_png`
  documents that an omitted `dpi` inherits the image's current resolution and that it
  only *tags* DPI (never resamples — use `print_geometry` for physical size);
  `clean_for_dtf` documents that it *binarizes* alpha (hardens soft/AA edges, drops
  low-alpha interior detail); `knockout_background` notes it auto-adds alpha on flat
  inputs; `get_metadata` enumerates its returned fields (incl. `resolution`) and how to
  inspect a file on disk.

## [0.1.1] - 2026-07-03

Bug-fix / hardening release.

### Fixed
- **Context no longer leaks into the session.** Paint operations (`bucket_fill`, `gradient`,
  `stroke_selection`, `pencil`, `paintbrush`), the color selections (`select_by_color`,
  `fuzzy_select`), and `outline_text` now set their foreground / opacity / brush / sample-threshold
  only for their own operation and restore it afterward — they no longer overwrite the persistent
  paint context (`set_fg` / `set_bg` / `set_brush` / `set_paint_opacity` remain the tools for
  intentional, persistent changes).
- **`despill`** reports `despilled: false` on the no-op fallback path (was always `true`).
- Centralized the GIMP-3 `get_offsets` / `get_resolution` 3-tuple quirk into single compat owners,
  fixing an unguarded offset read in `move_layer` and making every call site robust.

### Internal
- Root-caused and fixed a GIMP projection tile-validation race that intermittently mis-rendered a
  Tier-3 golden (via a `displays_flush` in the export path + test reruns); no product-code impact.

## [0.1.0] - 2026-07-01

First public release. A full v1 tool surface over a hybrid live/headless GIMP
bridge, verified against real GIMP **3.0.4** and **3.2.4**.

### Added
- **117 tools across 13 groups**, each behaviorally tested against a real
  (headless) GIMP: session, document, layers, masks/alpha, selections, paint,
  text, color/tone, filters/effects, print/DTF, color management, analysis,
  safety. Every tool returns the structured envelope `{ ok, result, stdout,
  warnings, error }`; the acted-on drawable is keyed canonically as
  `layer` + `image` across the whole surface.
- **`normalize`** (color/tone) — auto stretch-contrast to the full tonal range via
  `gegl:stretch-contrast` (a NO-OP on a flat/solid channel, so a solid fill / white
  underbase is never silently blacked out); `keep_colors` toggles per-channel vs
  hue-preserving.
- **`offset_content` + `seam_check`** (layers) — roll a layer's pixel content with
  optional wrap-around, for seam-checking tileable textures (distinct from
  `offset_layer`, which repositions the layer on the canvas).
- **Perceptual `histogram`.** Stats (`mean`/`std_dev`/`median`/`min`/`max`, 0-255) are
  computed from the drawable's own pixels in the same space as `color_at`/`get_bitmap`
  and that `levels`/`curves` consume; `space='gimp'` opts into GIMP's native
  gamma-encoded value axis.
- **Hybrid bridge.** A persistent GIMP extension auto-starts on launch and
  publishes a loopback endpoint; the server attaches to a running GIMP by
  default and otherwise spawns a headless `gimp -i` (`GIMP_MCP_HEADLESS` forces
  headless). Transport is loopback TCP + length-prefixed JSON + a per-session
  token. The same tools work identically in both modes.
- **Print / DTF tooling (the headline):** `white_underbase`, `edge_choke` /
  `edge_spread`, `trim_to_content`, `clean_for_dtf`, `halftone_separation`,
  `gang_sheet` (22″ @ 300 DPI default), `export_dtf_png`, `print_geometry`,
  `bleed_and_safe`, and a garment-aware `knockout_background` with
  `list_shirt_presets` (12 garment presets; picks color-to-alpha vs.
  select-and-clear from the garment).
- **Vision-first `get_bitmap`** — returns a viewable image the agent can
  actually see (region / scale), with a byte-budget auto-downscale, a `max_dim`
  clamp (≤4096), and a `save_to=<path>` escape hatch for large exports.
- **Safety:** `checkpoint` / `restore` (origin-aware — restore targets the image
  the checkpoint was taken from, so it cannot clobber a different active image),
  `undo` / `redo`, and undo-group control.
- **Compat layer** owning GIMP-3 quirks (e.g. the `Selection.bounds` 6-tuple,
  font-alias fallback) with version-aware endpoint discovery across GIMP 3.0/3.2.
- **Raw `gimp_exec` escape hatch** with full stdout capture even on error.
- **CLI** (`gimp-mcp`): `serve`, `install-plugin`, `uninstall-plugin`,
  `doctor`, `status`, `version`.
- **3-tier test suite** — Tier-1 (no GIMP: registration, protocol, envelope,
  compat, bridge purity) plus Tier-2/3 golden-image tests under `--run-gimp` —
  and a GitHub Actions CI workflow (ruff + pytest on Python 3.10–3.13).
- Packaging as `twelvetake-gimp-studio-mcp` (import package `gimp_mcp`, console
  script `gimp-mcp`); `LICENSE` (MIT) and `SECURITY.md`.

### Security
- `gimp_exec` runs arbitrary host code by design (same trust boundary as the
  local user). Set `GIMP_MCP_NO_EXEC=1` to skip registering it entirely; the
  other 116 structured tools are unaffected. The threat model — same-user trust
  boundary, loopback + token, and the prompt-injection-via-image vector — is
  documented in `SECURITY.md` and the README "Security model" section.

### Fixed
- Launcher spawns headless GIMP with `stdin=DEVNULL` (console GIMP otherwise
  blocks reading a batch script from an inherited pipe stdin, which broke `serve`
  over stdio) and scrubs `PYTHONPATH` / `PYTHONHOME` so the external venv never
  leaks into GIMP's Python.

[Unreleased]: https://github.com/TwelveTake-Studios/gimp-studio-mcp/compare/v0.5.1...HEAD
[0.5.1]: https://github.com/TwelveTake-Studios/gimp-studio-mcp/compare/v0.5.0...v0.5.1
[0.5.0]: https://github.com/TwelveTake-Studios/gimp-studio-mcp/compare/v0.4.1...v0.5.0
[0.4.1]: https://github.com/TwelveTake-Studios/gimp-studio-mcp/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/TwelveTake-Studios/gimp-studio-mcp/compare/v0.3.4...v0.4.0
[0.3.4]: https://github.com/TwelveTake-Studios/gimp-studio-mcp/compare/v0.3.3...v0.3.4
[0.3.3]: https://github.com/TwelveTake-Studios/gimp-studio-mcp/compare/v0.3.2...v0.3.3
[0.3.2]: https://github.com/TwelveTake-Studios/gimp-studio-mcp/compare/v0.3.1...v0.3.2
[0.3.1]: https://github.com/TwelveTake-Studios/gimp-studio-mcp/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/TwelveTake-Studios/gimp-studio-mcp/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/TwelveTake-Studios/gimp-studio-mcp/compare/v0.1.1...v0.2.0
[0.1.1]: https://github.com/TwelveTake-Studios/gimp-studio-mcp/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/TwelveTake-Studios/gimp-studio-mcp/releases/tag/v0.1.0

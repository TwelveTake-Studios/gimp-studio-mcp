# GIMP Studio MCP

A [TwelveTake Studios](https://twelvetake.com) product.

[![PyPI](https://img.shields.io/pypi/v/twelvetake-gimp-studio-mcp)](https://pypi.org/project/twelvetake-gimp-studio-mcp/)
[![CI](https://github.com/TwelveTake-Studios/gimp-studio-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/TwelveTake-Studios/gimp-studio-mcp/actions/workflows/ci.yml)
[![Python](https://img.shields.io/pypi/pyversions/twelvetake-gimp-studio-mcp)](https://pypi.org/project/twelvetake-gimp-studio-mcp/)
[![Tools](https://img.shields.io/badge/tools-120-blue)](#tool-reference)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-support-yellow)](https://buymeacoffee.com/twelvetake)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-support-ff5e5b)](https://ko-fi.com/twelvetake)

**[Setup guide, examples and FAQ: twelvetake.com/tools/gimp-studio-mcp](https://twelvetake.com/tools/gimp-studio-mcp/)**

Listed in the [MCP Registry](https://registry.modelcontextprotocol.io/) as `mcp-name: com.twelvetake/gimp-studio-mcp`.

GIMP Studio MCP lets your AI assistant do your image work in GIMP 3, from print-ready shirt
transfers and gang sheets to any other edit. Ask in your own words, such as "get this logo ready for
a shirt," or name the exact tolerance, size and resolution you want. You direct the work, and your
assistant carries it out in GIMP, in the window you have open or in a GIMP it starts in the
background.

**Version:** 0.5.1 (beta)

![GIMP with a finished 6-inch Trail Club transfer on a transparent background](https://raw.githubusercontent.com/TwelveTake-Studios/gimp-studio-mcp/main/images/hero.png)

## One Request

> "Take this logo, remove the white background but keep the white inside the badge, make it 6
> inches wide, and save a print-ready transparent PNG."

What the assistant did in GIMP:

1. Opened the logo, a 2400-pixel image at 72 DPI, and saved a checkpoint of the original.
2. Removed only the white around the badge (`knockout_background`, edge-connected), so the white
   inside it stayed.
3. Trimmed the empty margin (`trim_to_content`) and sized the art to 6 inches wide at 300 DPI
   (`print_geometry`).
4. Made every edge pixel fully solid or fully clear (`clean_for_dtf`).
5. Saved the transparent PNG (`export_dtf_png`).
6. Reopened the saved file and confirmed it: 1800 x 1800 pixels, 300 DPI, the background clear,
   the white inside kept and no partly transparent pixels.

## Why This Server

### Print Work in a Single Request

Beyond direct control of GIMP, the server has tools that finish whole steps of transfer and print
preparation in one call:

| Tool | What it does for you |
|------|----------------------|
| `knockout_background()` | Removes the background or the shirt color, with a removal method tuned to each of 12 shirt colors. Keeps enclosed parts of the art in that color when asked, and reports any enclosed area it did remove |
| `clean_for_dtf()` | Makes every pixel fully solid or fully clear, so no faint halo or dust prints |
| `trim_to_content()` | Crops the canvas to the artwork, with optional padding |
| `print_geometry()` | Sizes the art in real inches at the resolution you choose, and warns when that means enlarging it |
| `export_dtf_png()` | Saves a transparent PNG marked with its print resolution, from a copy, with the layers merged and the transparency kept |
| `gang_sheet()` | Lays finished files out on sheets 22 inches wide, in rows or a grid, with any number of copies, cut marks and labels; splits a long order across sheets and reports the film length to buy |
| `recolor()` | Changes ink colors for a colorway or a light-shirt version, several at once, keeping shading and smooth edges |
| `get_bitmap(background=...)` | Shows the design over a shirt color, so you can see it before it prints |
| `checkpoint()` / `restore()` | Saves a copy of the image before a risky change and brings it back on request |

### Works the Way You Do

- **With GIMP open,** your assistant works in that window. You watch each change on the canvas, and
  each change is one step in GIMP's own Undo history.
- **With GIMP closed,** your assistant starts its own GIMP in the background. Nothing has to be
  started by hand.
- **If GIMP closes while you work,** your assistant starts a new one and tells you that images open
  in the old one are not in it.
- **Ask as plainly or as precisely as you like.** "Make the background clear" and "knock out
  #FFFFFF, edge-connected, tolerance 0.15" both work.

### 120 Tools Covering Real Image Work

- **Background removal three ways:** the shirt-aware knockout, a soft color-to-alpha that grades the
  edges, and a hard cutout of one exact color, each with tolerance and edge-connected options
- **Subject selection** for backgrounds that are not a flat color (`foreground_select`); results vary
  on busy photos
- **Edge work:** pull the edge in, spread it out, reduce color spill left by a knockout, and make
  the edge crisp for film
- **Print sizing:** real inches at any resolution, a warning when enlarging, and bleed and safe-area
  margins
- **Layers:** create, duplicate, reorder, move, group, rename, blend modes, opacity, merge, flatten,
  load a file as a layer, and a seam check for tileable textures
- **Selections:** rectangle, ellipse, by color, magic wand, from transparency or a path; grow,
  shrink, feather, border, invert, and save to a channel
- **Text:** text layers in any installed font, later edits to text and style, outlines, and a check
  that the fonts a design needs are installed
- **Color and tone:** ink recolor that keeps shading, levels, curves, brightness and contrast, hue
  and saturation, color balance, desaturate, posterize, invert, threshold and auto-normalize
- **Filters:** Gaussian blur, unsharp mask, drop shadow, and any of GIMP's GEGL filters by name
- **Color management:** assign or convert ICC profiles, and switch between grayscale and RGB
- **Seeing the work:** previews of the whole image or a region, scaled or over a color; exact pixel
  values; and histograms
- **Safety:** checkpoints you can restore, and undo groups that make a series of edits one Undo step
- **Anything else** through GIMP's own scripting (`gimp_exec`), which a setting can turn off

## Transfer Preparation

Your assistant removes the background from your artwork, or the color that should let the shirt
show through. When you ask, it keeps the parts of the art that match the removed color, such as the
white inside a badge, and it tells you about any enclosed area it does remove. It trims the empty
margin, sizes the art in real inches at 300 DPI and saves a transparent PNG marked with its print
resolution. When the art would have to be enlarged to reach the print size, your assistant tells
you; it cannot add detail that is not in the original.

![The logo as supplied on white, left, and the saved transfer file on a transparent checkerboard, right](https://raw.githubusercontent.com/TwelveTake-Studios/gimp-studio-mcp/main/images/transfer.png)

- **Asked plainly:** "Get this logo ready to print on a shirt, about 6 inches wide, and keep the
  white inside the badge."
- **Asked precisely:** "Knock out #FFFFFF, edge-connected only, tolerance 0.15. Trim to content,
  scale to 6.0 in wide at 300 DPI, binarize the alpha at 50%, and export a transparent PNG tagged
  300 DPI."

The file does not need a white underbase: the printer's RIP software builds the white layer from
the transparency. If your printer asks for one in the file, `white_underbase` adds it.

For a light shirt, or a different colorway, your assistant changes the ink colors in place. It can
swap several colors at once, keeping the shading and smooth edges, or turn a one-color logo into any
ink. Transparency is never changed.

## Gang Sheets

Your assistant lays finished transfers out on a sheet 22 inches wide, in rows or in a grid of
equal cells, with as many copies of each design as you ask for. You can change the width, gap and
resolution. The sheet grows as long as the designs need; set a maximum length and a long order is
split across numbered sheets. Corner marks or a cut box around each design, and a label under it,
are there when you want them. Each sheet is saved as one transparent file, and your assistant tells
you the length of film to buy. A design that fits only sideways is turned to fit, and a design too
large for the sheet is left off with the reason. Each design goes on at the size it was saved.

![Eleven transfers in rows on a 22-inch sheet with a half-inch gap](https://raw.githubusercontent.com/TwelveTake-Studios/gimp-studio-mcp/main/images/gang-sheet.png)

- **Asked plainly:** "Put five of the small badges, three of the big ones and three wordmarks on a
  gang sheet."
- **Asked precisely:** "Gang sheet 22 in wide at 300 DPI with a 0.5 in gap: 24 of front.png and
  24 of back.png, no sheet longer than 60 in, corner marks and a label under each design."

## Image Editing

Your assistant works across GIMP 3's editing tools: layers, selections, masks, text, painting and
gradients, color and tone, blur, sharpening, shadows, GIMP's filters and color profiles. It exports
to common formats with transparency kept, and can give each layer a clear name so the file stays easy to work on.

![GIMP with a flyer built from a gradient, the badge with a drop shadow and two text layers](https://raw.githubusercontent.com/TwelveTake-Studios/gimp-studio-mcp/main/images/editor.png)

- **Asked plainly:** "Make a letter-size flyer for Saturday's hike with our badge at the top."
- **Asked precisely:** "New 2550 x 3300 px image at 300 DPI; vertical linear gradient #1F2A44 to
  #3B5A6E. Place badge.png at 375, 260 with a drop shadow: 24 px down, 40 px blur, 60% opacity.
  Headline in Anton 220 px white; details line in Bebas Neue 110 px #F2A33A, both centered."

## Requirements

- **GIMP 3** on Windows, tested on GIMP 3.2.4. Releases up to 0.3.3 were also tested on GIMP 3.0.4.
  GIMP 2.10 is not supported. macOS and Linux are not yet tested.
- **Python 3.10 or newer** (3.10 to 3.13 are tested).
- **An AI app that supports MCP servers.**

## Installation

### 1. Ask Your AI App

If your AI app can run commands on your computer, give it this request:

```text
Install GIMP Studio MCP for me: the Python package
twelvetake-gimp-studio-mcp (needs Python 3.10 or newer).
Install it with pipx, run gimp-mcp install-plugin to add its
bridge to GIMP, run gimp-mcp doctor to check everything, then
add gimp-mcp serve as an MCP server in this app. Tell me when
to restart GIMP.
```

### 2. Or Install by Hand

1. **Install the package:**

   ```bash
   pipx install twelvetake-gimp-studio-mcp
   ```

2. **Add the bridge to GIMP.** This copies a small plug-in into GIMP's plug-ins folder:

   ```bash
   gimp-mcp install-plugin
   ```

3. **Add the server to your AI app's MCP configuration:**

   ```json
   {
     "mcpServers": {
       "gimp": {
         "command": "gimp-mcp",
         "args": ["serve"]
       }
     }
   }
   ```

   Registry clients launch the same server with `uvx twelvetake-gimp-studio-mcp serve`.

4. **Restart GIMP and your AI app.** The bridge starts with GIMP from then on.

### 3. Verify

```bash
gimp-mcp doctor
```

A working setup ends with `OK`:

```text
plug-ins dir : C:\Users\you\AppData\Roaming\GIMP\3.2\plug-ins
bridge       : INSTALLED (C:\Users\you\AppData\Roaming\GIMP\3.2\plug-ins\gimp-mcp-bridge\gimp-mcp-bridge.py) v0.5.0
gimp-console : C:\Program Files\GIMP 3\bin\gimp-console-3.exe
timeouts     : operation 120 s, start 60 s (15 s with no plug-in found), connect 10 s
live bridge  : none (no endpoint at C:\Users\you\AppData\Roaming\GIMP\3.2\mcp-bridge.json - start GIMP to test live)

OK
```

With GIMP open, `live bridge` reports the running GIMP. Add `--headless` to also start a
background GIMP and test a full round trip.

### Updating

```bash
pipx upgrade twelvetake-gimp-studio-mcp
```

Then restart your AI app. If `gimp-mcp doctor` reports that GIMP is running an older bridge, run
`gimp-mcp install-plugin --force` and restart GIMP. The release notes say when that is needed.

### Run From Source

```bash
git clone https://github.com/TwelveTake-Studios/gimp-studio-mcp
cd gimp-studio-mcp
pip install -e .[dev]
gimp-mcp install-plugin
pytest tests/
pytest tests/gimp --run-gimp
```

The first test command needs no GIMP. The second starts one background GIMP 3 and checks the tools
against it.

## How It Connects

A bridge plug-in runs inside GIMP. When GIMP starts, the bridge listens on `127.0.0.1` on a free
port and writes that port and a session token to an endpoint file. The server reads the file,
connects, and sends each request with the token.

```
MCP Server                              GIMP (bridge plug-in)
    │                                         │
    ├── reads the endpoint file (port, token) │
    ├── connects to 127.0.0.1:<port> ────────►│
    ├── request with token ──────────────────►│ runs the operation in GIMP
    │◄──────────────── { ok, result, stdout, warnings, error }
```

**Endpoint file:** `mcp-bridge.json` in GIMP's profile folder for the 3.x release in use:

| Platform | Folder |
|----------|--------|
| Windows | `%APPDATA%\GIMP\3.x` |
| macOS | `~/Library/Application Support/GIMP/3.x` |
| Linux | `~/.config/GIMP/3.x` (or `$XDG_CONFIG_HOME/GIMP/3.x`) |

- **GIMP open:** the server attaches to it. A file left behind by a GIMP that is no longer running
  is ignored.
- **GIMP not open:** the server starts `gimp-console` with the same bridge and a private endpoint
  file, and stops it when the server exits.
- **GIMP goes away mid-session:** the next call starts a new background GIMP and returns a warning.

Every tool returns `{ ok, result, stdout, warnings, error }`, and keeps the output even when a call
fails. The server makes no internet connections; the bridge listens only on `127.0.0.1`.

## Control and Privacy

- Before a big change, your assistant can save a checkpoint and return to it whenever you ask.
  Checkpoints last while GIMP stays open.
- In a GIMP window you can see, each change your assistant makes is one step in GIMP's own Undo
  history.
- Files are saved from a copy, so saving never alters the image you have open.
- GIMP Studio MCP makes no internet connections. It talks to GIMP only on your own computer, over a
  link protected by a token that changes each session.
- Your full-resolution files are never uploaded. Your AI app sends its AI service your requests,
  the results of each action, such as sizes, colors and layer names, and a scaled-down preview
  whenever your assistant looks at the image (1024 pixels on the long side by default).

### Limiting What the Assistant Can Reach

`gimp_exec` runs any Python it is given inside GIMP, with your user account's permissions. Set
`GIMP_MCP_NO_EXEC=1` in your AI app's configuration for this server to leave it out; the other 118
tools still work:

```json
"env": {
  "GIMP_MCP_NO_EXEC": "1"
}
```

Do this whenever your assistant works on images or files from sources you do not trust, since
instructions hidden in them could reach it. The tools that open and save files accept any path your
user account can reach; there is no folder limit.

## Quick Start Examples

### Transfer Preparation
```
"Remove the white background from logo.png but keep the white inside the badge"
"Knock out the black shirt color behind this artwork"
"This goes on a heather gray shirt; remove the background"
"Clean up the edges so nothing prints as a halo"
"Make it 11 inches wide at 300 DPI and save a transparent PNG"
```

### Checking a File
```
"How big will this print at 300 DPI?"
"Is the background of this PNG really transparent?"
"Show me the design on a navy shirt"
"What color is the pixel at 400, 120?"
```

### Gang Sheets
```
"Put 12 copies of left-chest.png on a 22-inch gang sheet"
"Gang these four designs with a half-inch gap and turn any that only fit sideways"
"40 of front.png in a grid, no sheet longer than 5 feet, with corner marks"
"Label each design with its file name"
```

### Layers and Text
```
"Add the text 'Est. 2026' under the logo in Bebas Neue"
"Put a 12-pixel white outline around the text"
"Group the text layers and set their opacity to 80%"
"Load photo.jpg as a new layer behind the logo"
```

### Color and Tone
```
"Change the red in this logo to navy"
"Make a black version of this white logo for light shirts"
"Brighten the photo a little and add contrast"
"Make this black and white"
"Reduce it to four colors"
"Shift the highlights warmer"
```

### Selections and Cutouts
```
"Cut out the exact red #C8102E from the background"
"Select the subject and remove the background"
"Grow the selection by 4 pixels and stroke it in white"
```

### Looking and Going Back
```
"Show me the current canvas"
"Save a checkpoint before you change anything"
"Go back to the checkpoint"
```

## Shirt Presets

Use these names with `knockout_background(shirt=...)`. A dark shirt uses a soft removal that keeps
the art's edges smooth over the shirt; a light or mid-tone shirt uses a hard removal so the art's
own colors are not eaten.

| Name | Shirt | Color | Removal | Tolerance |
|------|-------|-------|---------|:---------:|
| `black` | Black | `#1c1c1c` | soft | 0.18 |
| `white` | White | `#ffffff` | hard | 0.10 |
| `navy` | Navy | `#1f2937` | soft | 0.18 |
| `charcoal` | Charcoal | `#3a3f44` | soft | 0.18 |
| `heather_gray` | Heather Gray | `#b3b6b8` | hard | 0.26 |
| `sport_gray` | Sport Gray | `#b0b3b5` | hard | 0.22 |
| `royal` | Royal Blue | `#1e3a8a` | soft | 0.20 |
| `red` | Red | `#b21f35` | hard | 0.20 |
| `maroon` | Maroon | `#4c1622` | soft | 0.20 |
| `forest` | Forest Green | `#1f3d2b` | soft | 0.20 |
| `kelly` | Kelly Green | `#1f7a3d` | hard | 0.22 |
| `sand` | Sand / Natural | `#d9cbb0` | hard | 0.16 |

A color you give by name or hex, or one sampled from the image, is matched to the nearest preset to
choose the removal. Heathered shirts are blends of two threads, so check the result.

## Tool Reference

Parameters marked `=` are optional. Most tools take `image` and `layer` (by id or name) and use the
active image and layer when they are left out.

### Session (5 tools)

| Tool | Description |
|------|-------------|
| `status()` | GIMP and bridge versions, mode, open image count, and warnings about an older bridge or an unusable setting |
| `list_images()` | Open images with id, name, size and whether they have unsaved changes |
| `set_active_image(image)` | Choose the image that tools use when `image` is left out |
| `gimp_exec(code, undo_group=)` | Run Python inside GIMP and return its result and output; left out when `GIMP_MCP_NO_EXEC` is set |
| `reset_namespace(scope=)` | Clear the scripting namespace; `scope="scratch"` also removes the server's own scratch images |

### Document (4 tools)

| Tool | Description |
|------|-------------|
| `new_image(width, height, fill=, name=)` | Create an image filled white, transparent, or with the background or foreground color |
| `open_image(path)` | Open any file GIMP can read |
| `get_metadata(image=)` | Size, resolution, type, file path, unsaved changes, and each layer's size, opacity and visibility |
| `export_image(path, image=, flatten=)` | Save to the format named by the extension, from a copy, keeping transparency where the format allows |

### Layers (18 tools)

| Tool | Description |
|------|-------------|
| `create_layer(name, width=, height=, opacity=, parent=, position=)` | Add a transparent layer |
| `layer_from_file(path, name=, parent=, position=)` | Add an image file as a new layer |
| `duplicate_layer(layer=, name=)` | Copy a layer, placed just above the original |
| `delete_layer(layer=)` | Remove a layer |
| `reorder_layer(layer=, position=, parent=)` | Move a layer up or down the stack, or into a group |
| `set_opacity(opacity, layer=)` | Set a layer's opacity, 0 to 100 |
| `set_blend_mode(mode, layer=)` | Set a layer's blend mode, such as multiply or screen |
| `set_visible(visible, layer=)` | Show or hide a layer |
| `rename_layer(name, layer=)` | Rename a layer |
| `merge_down(layer=)` | Merge a layer into the one below it |
| `flatten(image=)` | Flatten the image to one layer |
| `group_create(name=, parent=, position=)` | Add an empty layer group |
| `group_add(layer=, group=, position=)` | Move a layer into a group |
| `group_ungroup(group=)` | Dissolve a group, keeping its layers |
| `move_layer(x, y, layer=)` | Move a layer to a position on the canvas |
| `offset_layer(dx=, dy=, layer=)` | Move a layer by a distance |
| `offset_content(dx=, dy=, wrap=, fill=, color=, layer=)` | Shift the pixels inside a layer, wrapping around or filling the gap |
| `seam_check(axis=, layer=)` | Shift a tileable texture by half its size so its seams show in the middle |

### Masks and Alpha (9 tools)

| Tool | Description |
|------|-------------|
| `add_mask(layer=, mask_type=, channel=)` | Add a layer mask: white, black, from transparency, from the selection, a copy of the layer, or a channel |
| `apply_mask(layer=)` | Merge the mask into the layer's transparency |
| `remove_mask(layer=)` | Discard the mask |
| `add_alpha(layer=)` | Give a layer transparency |
| `lock_alpha(locked=, layer=)` | Lock transparency so painting recolors without changing the shape |
| `luminance_to_alpha(invert=, layer=)` | Make dark pixels transparent, or bright pixels with `invert=True` |
| `color_to_alpha(color=, transparency_threshold=, opacity_threshold=, layer=)` | Soft removal of a color, with graded edges |
| `cutout_color(color=, sample_xy=, threshold=, contiguous=, antialias=, feather=, layer=)` | Hard removal of one exact color, by value or sampled from the image |
| `threshold_alpha(value=, layer=)` | Make every pixel fully solid or fully clear at a cutoff |

### Selections (15 tools)

| Tool | Description |
|------|-------------|
| `select_rect(x, y, w, h, op=)` | Rectangle; `op` replaces, adds, subtracts or intersects |
| `select_ellipse(x, y, w, h, op=)` | Ellipse inside a box |
| `select_by_color(color, threshold=, op=, layer=)` | Every pixel near a color |
| `fuzzy_select(x, y, threshold=, op=, layer=)` | Connected area around a point, like the magic wand |
| `select_all(image=)` | Select the whole canvas |
| `select_none(image=)` | Clear the selection |
| `select_invert(image=)` | Invert the selection |
| `select_grow(steps)` | Grow the selection by a number of pixels |
| `select_shrink(steps)` | Shrink the selection by a number of pixels |
| `select_feather(radius)` | Soften the selection's edge |
| `select_border(radius)` | Turn the selection into a band along its edge |
| `selection_to_channel(name=)` | Save the selection as a channel |
| `select_from_alpha(layer=, op=)` | Select a layer's solid pixels |
| `select_from_path(path=, op=)` | Select the area inside a path |
| `foreground_select(x=, y=, w=, h=, band=, layer=)` | Select a subject from a rough box, for backgrounds that are not a flat color |

### Paint (10 tools)

| Tool | Description |
|------|-------------|
| `set_fg(color)` | Set the foreground color |
| `set_bg(color)` | Set the background color |
| `set_brush(name)` | Choose a brush |
| `set_paint_opacity(opacity)` | Set painting opacity, 0 to 100 |
| `fill(fill_type=, layer=)` | Fill the whole layer (it ignores the selection; use `bucket_fill` for a selected area) |
| `bucket_fill(x, y, color=, opacity=, mode=, layer=)` | Flood-fill from a point |
| `gradient(x1, y1, x2, y2, gradient=, gradient_type=, layer=)` | Draw a gradient: linear, radial and other shapes |
| `stroke_selection(line_width=, color=, layer=)` | Draw a line along the selection's edge |
| `pencil(points, color=, layer=)` | Draw a hard-edged line through points |
| `paintbrush(points, brush=, size=, color=, layer=)` | Paint a soft stroke through points |

### Text (5 tools)

| Tool | Description |
|------|-------------|
| `create_text_layer(text, font=, size=, color=, x=, y=, justify=, line_spacing=, letter_spacing=)` | Add a text layer |
| `set_text_props(layer, text=, font=, size=, color=, justify=, line_spacing=, letter_spacing=, x=, y=)` | Change any of a text layer's properties |
| `outline_text(layer, radius=, color=)` | Add an outline under a text layer, on its own layer |
| `check_fonts(fonts)` | Report which of a list of fonts are installed |
| `substitute_font(old, new)` | Report whether a missing font's replacement is installed |

### Color and Tone (11 tools)

| Tool | Description |
|------|-------------|
| `levels(layer=, channel=, low_in=, high_in=, gamma=, low_out=, high_out=)` | Adjust levels |
| `curves(points, layer=, channel=)` | Apply a curve through control points |
| `brightness_contrast(brightness=, contrast=, layer=)` | Adjust brightness and contrast |
| `hue_saturation(layer=, hue=, lightness=, saturation=, overlap=, range=)` | Adjust hue, lightness and saturation, overall or for one color range |
| `color_balance(layer=, range=, cyan_red=, magenta_green=, yellow_blue=, preserve_lum=)` | Shift the colors of the shadows, midtones or highlights |
| `desaturate(layer=, mode=)` | Remove color |
| `invert(layer=, linear=)` | Invert colors |
| `posterize(levels, layer=)` | Reduce each channel to a number of tones |
| `threshold(low=, high=, layer=, channel=)` | Turn the image black and white at a cutoff |
| `normalize(keep_colors=, layer=)` | Stretch the tones to the full range |
| `recolor(swaps=, to=, tolerance=, softness=, keep_shading=, layer=)` | Change ink colors, several at once, keeping shading and edges; or make the whole art one color |

### Filters and Effects (4 tools)

| Tool | Description |
|------|-------------|
| `gaussian_blur(std_dev_x=, std_dev_y=, layer=)` | Blur |
| `unsharp_mask(std_dev=, scale=, layer=)` | Sharpen |
| `drop_shadow(x=, y=, blur=, color=, opacity=, grow=, layer=)` | Add a drop shadow (the layer grows to hold it) |
| `apply_filter(op, params=, layer=)` | Apply any GEGL filter by name, such as `gegl:pixelize`, with its settings |

### Print and DTF (13 tools)

| Tool | Description |
|------|-------------|
| `knockout_background(color=, shirt=, sample_xy=, mode=, tolerance=, contiguous=, feather=, defringe=, clean=, layer=)` | Remove the background or shirt color (see [Shirt Presets](#shirt-presets)) |
| `list_shirt_presets()` | List the shirt presets |
| `clean_for_dtf(threshold=, layer=)` | Make every pixel fully solid or fully clear; run it after sizing |
| `trim_to_content(padding=, layer=)` | Crop to the artwork |
| `print_geometry(dpi=, width_in=, height_in=)` | Set the resolution and size in inches; warns when enlarging |
| `export_dtf_png(path, dpi=)` | Save a transparent PNG marked with its print resolution |
| `gang_sheet(files, out_path, sheet_width_in=, dpi=, gutter_in=, rotate=, layout=, columns=, max_length_in=, cut_marks=, mark_color=, mark_width_pt=, mark_length_in=, labels=, label_size_pt=, label_color=)` | Lay files out on transparent sheets, in rows or a grid, with copies, cut marks and labels; split long orders across sheets |
| `edge_choke(pixels=, layer=)` | Pull the art's edge in |
| `edge_spread(pixels=, layer=)` | Push the art's edge out, carrying its edge color |
| `despill(color=, amount=, layer=)` | Reduce color left on the edges by a knockout (approximate) |
| `white_underbase(choke=, opacity=, layer=)` | Add a white layer under the art, for printers that ask for one in the file |
| `bleed_and_safe(bleed_in=, safe_in=)` | Add a bleed margin and report the safe area |
| `halftone_separation(cell_size=, angle=, layer=)` | A halftone look, for preview only; not film separations |

### Color Management (7 tools)

| Tool | Description |
|------|-------------|
| `get_profile(image=)` | Read the image's ICC profile |
| `assign_profile(icc_path)` | Tag the image with a profile without changing pixels |
| `convert_profile(icc_path, intent=, bpc=)` | Convert the pixels to a profile |
| `to_grayscale(image=)` | Convert to grayscale |
| `to_rgb(image=)` | Convert to RGB |
| `soft_proof(icc_path=, intent=)` | Not available: GIMP 3 does not allow soft-proofing from scripts. Returns "not supported" |
| `list_profiles()` | Not available: GIMP 3 does not list installed profiles to scripts. Returns "not supported" |

### Analysis (12 tools)

| Tool | Description |
|------|-------------|
| `get_bitmap(max_dim=, region=, background=, fmt=, save_to=, max_bytes=)` | A preview the assistant can see: scaled, cropped, or over a color |
| `read_region(x, y, w, h, layer=)` | Exact color values for a small area |
| `color_at(x, y, layer=)` | Exact color of one pixel |
| `histogram(channel=, layer=, space=)` | Tone statistics for a channel |
| `list_gegl_ops(filter=)` | GEGL filter names |
| `describe_op(op)` | A GEGL filter's description and settings |
| `list_procedures(filter=)` | GIMP procedure names |
| `list_fonts(filter=)` | Installed fonts |
| `list_brushes(filter=)` | Brushes |
| `list_patterns(filter=)` | Patterns |
| `list_gradients(filter=)` | Gradients |
| `list_palettes(filter=)` | Palettes |

### Safety (7 tools)

| Tool | Description |
|------|-------------|
| `checkpoint(image=, label=)` | Save a copy of the image to return to |
| `restore(checkpoint_id, image=)` | Return the image to a checkpoint; the checkpoint stays usable |
| `list_checkpoints()` | List checkpoints and whether each is still available |
| `undo_group_begin(image=)` | Start collecting edits into one Undo step |
| `undo_group_end(image=)` | Finish that Undo step |
| `undo(image=)` | Not available: GIMP 3 does not allow undo from scripts. Returns "not supported"; use `restore` |
| `redo(image=)` | Not available, as for `undo` |

## Troubleshooting

### "Cannot connect to bridge" or the assistant cannot reach GIMP
1. Run `gimp-mcp doctor`. It names what is wrong.
2. If the bridge is not installed, run `gimp-mcp install-plugin`, then restart GIMP.
3. After installing or updating, restart your AI app.
4. If GIMP is open but stuck, close it and open it again.

### Changes do not appear in the GIMP window
Your assistant is using a background GIMP. That happens when the bridge is not loaded in your GIMP,
or when GIMP was not open when your AI app started the server. Install the bridge if needed,
restart GIMP, then restart your AI app with GIMP open.

### "GIMP is running bridge X, older than the bridge Y this package ships"
Run `gimp-mcp install-plugin --force`, then restart GIMP.

### "the GIMP plug-in speaks bridge protocol X and this server speaks Y"
The plug-in in GIMP and the server do not match. Run `gimp-mcp install-plugin --force`, then
restart GIMP.

### "the GIMP plug-in is not installed in ..."
The server started a background GIMP but found the plug-in in none of GIMP's profile folders, so it
stopped waiting after 15 seconds. Run `gimp-mcp install-plugin`, restart GIMP if it is open, then
try again. If you installed the plug-in in another folder that GIMP loads plug-ins from, raise
`GIMP_MCP_MISSING_PLUGIN_TIMEOUT` so GIMP has time to start.

### The first request is slow
With GIMP closed, the server starts a background GIMP on the first request. That can take up to a
minute (`GIMP_MCP_START_TIMEOUT`, default 60 seconds). When the plug-in is not installed, the
server stops after 15 seconds instead and says how to install it.

### "operation exceeded 120.0s"
A very large image or filter took longer than the limit. Raise `GIMP_MCP_OPERATION_TIMEOUT`.

### The print size is wrong after trimming
`trim_to_content` keeps every pixel that is even faintly visible, so dust or a soft glow at the edge
makes the crop too large. Ask for the edges to be cleaned first, then trim and size.

### A fill covered the whole layer
`fill` ignores the selection. Ask for a bucket fill, or a fill of the selection.

### "could not locate gimp-console"
GIMP is installed somewhere the server does not look. Set `GIMP_MCP_EXE` to the path of GIMP's
`gimp-console` executable.

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `GIMP_MCP_HEADLESS` | unset | `1`, `true`, `yes` or `on` always starts a background GIMP instead of attaching to an open one |
| `GIMP_MCP_NO_EXEC` | unset | `1`, `true`, `yes` or `on` leaves out `gimp_exec`. See [Limiting What the Assistant Can Reach](#limiting-what-the-assistant-can-reach) |
| `GIMP_MCP_OPERATION_TIMEOUT` | `120` | Seconds one GIMP operation may run before it returns a timeout error |
| `GIMP_MCP_START_TIMEOUT` | `60` | Seconds to wait for a background GIMP to start |
| `GIMP_MCP_MISSING_PLUGIN_TIMEOUT` | `15` | Seconds to wait for a background GIMP to start when the plug-in is in none of GIMP's profile folders |
| `GIMP_MCP_CONNECT_TIMEOUT` | `10` | Seconds to wait when connecting to GIMP |
| `GIMP_MCP_EXE` | found automatically | Path to GIMP's `gimp-console` executable |
| `GIMP3_DIRECTORY` | GIMP's default | GIMP's own setting for a non-default profile folder; the server, `install-plugin` and `doctor` use it |
| `GIMP_MCP_ENDPOINT_FILE` | GIMP's profile folder | Path of the bridge's endpoint file |
| `GIMP_MCP_PORT` | a free port | A fixed port for the bridge |
| `GIMP_MCP_DISABLED` | unset | The bridge inside GIMP acknowledges requests and does not serve them |

## Security Model

The server runs with your user account's permissions and is meant for a single-user computer; it is
not a sandbox. The bridge listens only on `127.0.0.1` and requires the session token. `gimp_exec`
can do anything your account can, and instructions hidden in an image or file could reach it through
your assistant, so attach only AI apps you trust and set `GIMP_MCP_NO_EXEC=1` when working with
untrusted content. Details and how to report a vulnerability are in [SECURITY.md](SECURITY.md).

## Support

- For help, problems and requests, use the TwelveTake Studios helpdesk:
  [GIMP Studio MCP support](https://help.twelvetake.com/new?product=gimp-studio-mcp).
- For problems in the code and for contributions, use
  [GitHub Issues](https://github.com/TwelveTake-Studios/gimp-studio-mcp/issues).
- Release notes are in [CHANGELOG.md](CHANGELOG.md).

A support request is answered fastest when it includes:

- What you asked your assistant, and what happened: the reply or the error message, copied as text.
- Whether GIMP was open on screen at the time.
- The output of `gimp-mcp doctor`. Run it in Command Prompt or ask your assistant to run it, then
  attach the output as a .txt file or paste it into the message.
- The GIMP Studio MCP version: `gimp-mcp --version` prints the version and the bridge.
- The GIMP version, from Help > About GIMP.
- Your AI app and its version.
- Your operating system. In Windows: Settings > System > About.

## License

MIT License. See [LICENSE](LICENSE).

GIMP is a trademark of its owner. GIMP Studio MCP is a product of TwelveTake Studios and is not
affiliated with or endorsed by the GIMP project.

---

**TwelveTake Studios LLC**
Website: [twelvetake.com](https://twelvetake.com)
Contact: contact@twelvetake.com

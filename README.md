# pixel-me

**Pixel art you can read, diff and hand to an AI.** pixel-me is a browser pixel-art studio that saves every drawing as plain JSON: one character per pixel, a palette that maps characters to colours. Draw it by hand, paste it to an AI and get JSON back, or render it with a tiny Python script.

**Open it:** https://whyranoh.github.io/pixel-me/ · **Guide:** [English](https://whyranoh.github.io/pixel-me/guide/en.html) · [한국어](https://whyranoh.github.io/pixel-me/guide/) · [README 한국어](README.ko.md)

![Sprite editor with layers and the shading helper](guide/img/screens/sprite.png)

```json
{"format": "pixel-json/1",
 "palette": {"o": "#523c3c", "g": "#86c46e", "G": "#5ea05e", "l": "#b6e08e", "b": "#7a5a4c"},
 "sprites": {"leaf": {"w": 16, "h": 16, "rows": [
   "..............o.", "..........oooogo", ".......ooolgggo.", "......olllggGgo.", "..."]}}}
```

## What it does

- **Draw with AI**: copy a prompt with your drawing as JSON, paste any chat AI's answer straight back. See the [tutorial](https://whyranoh.github.io/pixel-me/guide/en.html#s3).
- **Gallery** with folders and projects, like a drawing app: drag artworks onto folders or onto each other, and open any artwork in a zoomable detail view. Everything is kept in your browser; export a full backup to move it.
- **Sprites** with layers and animation frames: pen (size, pixel-perfect, alpha lock, dither), eraser, fill, eyedropper, line, rectangle, ellipse, selection with move and flip, mirror drawing, onion skin, playback with FPS, layer lock and opacity (for sprites and maps).
- **Shading helper** for people who are not sure how to shade:
  - *ramp maker*: one base colour becomes darker and lighter steps, with shadows turning toward blue-violet and lights toward yellow,
  - *shade brush*: rub a painted area to step it one shade darker or lighter, following your ramps,
  - *auto shade*: pick the light direction; *volume* mode shades shapes round like a ball (with reflected light), *edge* mode puts shadows and a lit rim on the edges; previewed live.
- **iPad ready**: Apple Pencil, pinch to zoom, two-finger pan, two-finger tap to undo; every shortcut also has a button.
- **Two kinds of palette**: drawing palettes (sets of colours to pick from, several per project) and the JSON palette (character → colour) with **themes** for palette swaps, such as day and night.
- **Palette library** shared by all projects: load `.hex` (Lospec), `.gpl` (GIMP), `.pal`, Paint.NET `.txt`, `.json` or a `.png`; save or copy as `.hex` / `.gpl`. Ships with Endesga 32, Sweetie 16, PICO-8 and Pastel Farm 28.
- **Copy and paste** sprites, maps, layers and pixels, also between projects; colours travel as hex.
- **Tilemaps**: any sprite of the tile size becomes a tile; stamp, fill, rectangle and eyedropper on map layers.
- **Photo to pixels**: crop any area of a photo; the output size follows the area's own ratio so nothing stretches; colours reduced by median cut + k-means, or snapped to your palette.
- **AI prompt export**: copies the sprite as compact JSON with the exact rules an AI needs to answer in the same format. Paste the answer back (code fences are fine); wrong row lengths and unknown characters are listed.
- **PNG** export of a sprite strip, a sheet of all sprites, or a whole map.

## Example art

`examples/farm.json` is a free 16×16 farm set: ground tiles, fence, wheat, cabbage and eggplant in four growth stages, items, props, a sheep, and a farm map with day and dusk themes. Import it as a new project, or see it in the [guide](https://whyranoh.github.io/pixel-me/guide/en.html). `examples/fruits.json` and `examples/field.json` are the projects the editor opens with.

![The farm map from examples/farm.json](guide/img/farm/farm_map.png)

## Use it locally

Download or clone the repository and open `index.html`. No build step, no server, no install. The page works offline except for one web font used in the JSON boxes.

```sh
git clone https://github.com/whyraNoh/pixel-me.git
# open pixel-me/index.html in a browser
```

### Command-line tool

`tools/pixeljson.py` (Python 3, standard library only) previews JSON without a browser:

```sh
python tools/pixeljson.py render examples/farm.json --scale 8 --grid     # PNG per sprite and per tilemap, _sheet.png, index.html
python tools/pixeljson.py check  answer.txt                              # row lengths, unknown characters
python tools/pixeljson.py fromimg drawing.png --cell 32x32 --key "#ff00ff"  # PNG -> JSON
```

## The format: pixel-json/1

| Key | Meaning |
|---|---|
| `palette` | one character → one colour. `.` is always transparent |
| `sprites.<name>.rows` | one string per pixel row, all the same length |
| `sprites.<name>.frames` | animation: a list of `rows` |
| `w`, `h`, `fps` | size and playback speed |
| `layers` | `[{"name", "visible", "frames": [[rows], ...]}]`, bottom first. `rows`/`frames` always hold the flattened picture, so tools that ignore layers still draw it right |
| `tint`, `gold` | `x` takes the tint colour, `X` a 30% darker tint; `gold: true` maps every non-`o` colour onto a gold ramp |
| `tilemaps.<name>` | `{"tw", "th", "cols", "rows", "layers": [{"name", "data": [[sprite name or null, ...], ...]}]}` |
| `themes`, `theme` | palette themes: the same characters with other colours; `palette` is always the active theme |
| `drawPalettes`, `ramps` | the project's drawing palettes and shade ramps (dark → light) |
| `project` | project name |

A whole-gallery backup is `{"format": "pixel-json-gallery/1", "folders": [...], "projects": [{"name", "folder", "data"}]}`.

### Asking an AI for art

In the export window, write what you want under *ask the AI* and press *copy AI prompt*. The prompt contains the active palette and flattened rows only, which keeps it small. A 32×32 sprite is about 1 KB of text. Ask for 16×16 first if a model keeps miscounting 32-character rows, then scale it up in the import window.

## Development

```sh
python tools/build.py   # draws the example art (examples/*.json) and builds index.html from src/index.template.html
python tools/test.py    # runs the browser tests in headless Chrome or Edge (two screen widths)
```

`index.html` is generated: edit `src/index.template.html` and run the build.

## Licence and credits

- Code and example art: [MIT](LICENSE).
- [Galmuri11](https://github.com/quiple/galmuri) font by Lee Minseo (quiple), SIL Open Font License, see `fonts/Galmuri-OFL.md`.
- Built-in palettes: Endesga 32 by ENDESGA, Sweetie 16 by GrafxKid, PICO-8 by Lexaloffle, found on [Lospec](https://lospec.com/palette-list).
- The earlier pixel-me (text-to-pixel and emoji tools) is kept at the tag `legacy-v1`.

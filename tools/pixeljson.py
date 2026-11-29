#!/usr/bin/env python3
"""pixeljson: pixel art kept as JSON, previewed as PNG / SVG.

No dependencies beyond the Python standard library.

    python pixeljson.py render  art.json [-o out] [--scale 8] [--grid] [--svg] [--bg #fcd8a8]
    python pixeljson.py check   art.json
    python pixeljson.py fromimg drawing.png [-o art.json] [--cell 32x32] [--palette pal.json] [--key #ff00ff]

Format (pixel-json/1), see README.md:
    {"format": "pixel-json/1",
     "palette": {"o": "#523c3c", "k": "#f08a2a"},
     "sprites": {"carrot": {"rows": ["..o..", ".oko."]},
                 "carrot_grow": {"frames": [["..."], ["..."]]}}}
'.' is always transparent. A sprite may carry its own "palette" (merged over the
file's), "tint" (colour for 'x', 'X' = tint darkened 30%) and "gold": true.
Also reads a single sprite ({"palette", "rows"}), the editor's project files (layers, tilemaps and
themes are ignored; the flattened rows/frames are drawn), and JSON wrapped in ``` fences.
"""
import argparse, json, math, os, re, struct, sys, zlib

DEFAULT_TINT = '#4aa04a'
DEFAULT_GOLD = ['#a8741a', '#e0a82a', '#f6d24a', '#fff2a0']
CHAR_POOL = 'oabcdefghijklmnpqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789#$%&*+-=?@^~'


# ---- colour helpers ------------------------------------------------------------------------
def hex_rgba(h):
    """'#rgb', '#rrggbb' or '#rrggbbaa' -> (r, g, b, a)."""
    h = h.strip().lstrip('#')
    if len(h) == 3: h = ''.join(c * 2 for c in h)
    if len(h) == 6: h += 'ff'
    if len(h) != 8: raise ValueError('bad colour: #' + h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4, 6))

def rgba_hex(c):
    return '#%02x%02x%02x' % c[:3] + ('' if c[3] == 255 else '%02x' % c[3])

def shade(c, f):
    return (round(c[0] * f), round(c[1] * f), round(c[2] * f), c[3])

def gold_of(c, ramp):
    lum = (c[0] * 0.3 + c[1] * 0.59 + c[2] * 0.11) / 255
    return ramp[min(len(ramp) - 1, int(lum * len(ramp)))]


# ---- PNG read / write (stdlib only) --------------------------------------------------------
def write_png(path, w, h, px):
    """px: list of rows, each a list of (r, g, b, a)."""
    raw = b''.join(b'\x00' + bytes(v for p in row for v in p) for row in px)
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    data = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) \
        + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b'')
    with open(path, 'wb') as f: f.write(data)

def read_png(path):
    """8-bit greyscale, RGB, palette, grey+alpha or RGBA, non-interlaced -> (w, h, rows of rgba)."""
    with open(path, 'rb') as f: data = f.read()
    if data[:8] != b'\x89PNG\r\n\x1a\n': raise SystemExit(path + ': not a PNG')
    pos, idat, plte, trns = 8, b'', None, None
    while pos < len(data):
        n, t = struct.unpack('>I4s', data[pos:pos + 8]); d = data[pos + 8:pos + 8 + n]; pos += 12 + n
        if t == b'IHDR': w, h, depth, ctype, _, _, inter = struct.unpack('>IIBBBBB', d)
        elif t == b'PLTE': plte = [tuple(d[i:i + 3]) for i in range(0, len(d), 3)]
        elif t == b'tRNS': trns = d
        elif t == b'IDAT': idat += d
    if depth != 8 or inter: raise SystemExit(path + ': only 8-bit non-interlaced PNG (re-export as 8-bit RGBA)')
    bpp = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    raw, stride, prev, rows, i = zlib.decompress(idat), w * bpp, bytearray(w * bpp), [], 0
    for _ in range(h):
        ft, line = raw[i], bytearray(raw[i + 1:i + 1 + stride]); i += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0; b = prev[x]; c = prev[x - bpp] if x >= bpp else 0
            if ft == 1: line[x] = (line[x] + a) & 255
            elif ft == 2: line[x] = (line[x] + b) & 255
            elif ft == 3: line[x] = (line[x] + (a + b) // 2) & 255
            elif ft == 4:
                p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        prev = line; row = []
        for x in range(w):
            s = line[x * bpp:(x + 1) * bpp]
            if ctype == 6: row.append(tuple(s))
            elif ctype == 2: row.append((*s, 255))
            elif ctype == 0: row.append((s[0], s[0], s[0], 255))
            elif ctype == 4: row.append((s[0], s[0], s[0], s[1]))
            else: row.append((*plte[s[0]], trns[s[0]] if trns and s[0] < len(trns) else 255))
        rows.append(row)
    return w, h, rows


# ---- loading any of the accepted JSON shapes -----------------------------------------------
def load_json(path):
    text = open(path, encoding='utf-8-sig').read()
    m = re.search(r'```(?:json)?\s*(.*?)```', text, re.S)  # pasted AI answer with a code fence
    if m: text = m.group(1)
    a, b = text.find('{'), text.rfind('}')
    if a >= 0 and b > a: text = text[a:b + 1]
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return json.loads(loose_json(text))


def loose_json(s):
    """AI answers are often not strict JSON: drop /* */ and // comments outside strings, and trailing commas."""
    out, i, in_str = [], 0, False
    while i < len(s):
        c = s[i]
        if in_str:
            out.append(c)
            if c == '\\':
                out.append(s[i + 1:i + 2]); i += 2; continue
            if c == '"': in_str = False
            i += 1; continue
        if c == '"':
            in_str = True; out.append(c); i += 1; continue
        if s.startswith('/*', i):
            e = s.find('*/', i + 2); i = len(s) if e < 0 else e + 2; continue
        if s.startswith('//', i):
            e = s.find('\n', i); i = len(s) if e < 0 else e; continue
        out.append(c); i += 1
    return re.sub(r',(\s*[}\]])', r'\1', ''.join(out))

def normalize(J):
    """-> (palette, sprites) where sprites = {name: {'frames': [[rows]], 'palette', 'tint', 'gold', 'ramp'}}."""
    pal = {}
    for k, v in (J.get('palette') or {}).items():  # "transparent"/"none" makes that character see-through; other non-colours are dropped
        if k == '.': continue
        if re.fullmatch(r'#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})', str(v).strip()): pal[k] = v
        elif re.search(r'transparent|none|clear|empty', str(v), re.I): pal[k] = '#00000000'
    ramp = J.get('gold_ramp') or J.get('gold_ramp_dark_to_light') or DEFAULT_GOLD
    out = {}
    def add(name, s, extra_pal=None):
        if isinstance(s, list):  # bare rows, or a list of frames
            s = {'frames': s} if s and isinstance(s[0], list) else {'rows': s}
        frames = s.get('frames') or [s.get('rows') or []]
        p = dict(pal); p.update(extra_pal or {}); p.update(s.get('palette') or {})
        out[name] = {'frames': frames, 'palette': p, 'tint': s.get('tint'), 'gold': bool(s.get('gold')),
                     'ramp': s.get('gold_ramp') or ramp}
    if 'rows' in J or 'frames' in J:  # a single sprite
        add(J.get('name', 'sprite'), J)
    for k, s in (J.get('sprites') or {}).items(): add(k, s)
    g = J.get("growth_stages")  # older growth-stage exports: {"crops": {name: [frames]}}
    if g:
        for k, fr in (g.get('crops') or {}).items(): add('grow_' + k, {'frames': fr}, J.get('growth_extra_palette'))
    if not out: raise SystemExit('no sprites found (expected "sprites", "rows" or "frames")')
    return pal, out

def frame_pixels(rows, s):
    """rows of chars -> rows of rgba, plus a list of problems."""
    pal, probs, cache = s['palette'], [], {}
    tint = hex_rgba(s['tint'] or DEFAULT_TINT)
    ramp = [hex_rgba(c) for c in s['ramp']]
    w = max((len(r) for r in rows), default=0)
    px = []
    for j, r in enumerate(rows):
        if len(r) != w: probs.append('row %d is %d wide, expected %d' % (j, len(r), w))
        line = []
        for ch in r.ljust(w, '.'):
            if ch not in cache:
                if ch in '. ': c = (0, 0, 0, 0)
                elif ch in pal: c = hex_rgba(pal[ch])
                elif ch == 'x': c = tint
                elif ch == 'X': c = shade(tint, 0.7)
                else: c = (255, 0, 255, 255); probs.append('unknown char %r (drawn magenta)' % ch)
                if s['gold'] and ch not in '. o' and c[3]: c = gold_of(c, ramp)
                cache[ch] = c
            line.append(cache[ch])
        px.append(line)
    return px, probs

def sprite_strip(s):
    """all frames side by side -> (w, h, rgba rows, problems)."""
    frames = [frame_pixels(f, s) for f in s['frames']]
    fw = max((len(p[0]) if p else 0) for p, _ in frames); fh = max(len(p) for p, _ in frames)
    W, rows = fw * len(frames), [[(0, 0, 0, 0)] * (fw * len(frames)) for _ in range(fh)]
    probs = []
    for n, (p, pr) in enumerate(frames):
        probs += ['frame %d: %s' % (n, x) for x in pr] if len(frames) > 1 else pr
        for j, r in enumerate(p):
            rows[j][n * fw:n * fw + len(r)] = r
    return W, fh, rows, probs, fw


# ---- rendering -----------------------------------------------------------------------------
def scaled(w, h, px, k, bg=None, grid=False, fw=None):
    out = []
    grid_c, frame_c = (0, 0, 0, 40), (255, 0, 0, 120)
    for j in range(h * k):
        y = j // k; row = []
        for i in range(w * k):
            c = px[y][i // k]
            if bg and c[3] < 255: c = bg
            if grid and k >= 4 and (i % k == 0 or j % k == 0):
                g = frame_c if fw and i % (fw * k) == 0 and i else grid_c
                a = g[3] / 255; base = c if c[3] else (255, 255, 255, 255) if not bg else bg
                c = (round(base[0] * (1 - a) + g[0] * a), round(base[1] * (1 - a) + g[1] * a), round(base[2] * (1 - a) + g[2] * a), 255)
            row.append(c)
        out.append(row)
    return out

def write_svg(path, w, h, px):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" shape-rendering="crispEdges">' % (w, h, w * 8, h * 8)]
    for y, r in enumerate(px):
        x = 0
        while x < w:
            c = r[x]
            if c[3] == 0: x += 1; continue
            e = x
            while e + 1 < w and r[e + 1] == c: e += 1
            op = '' if c[3] == 255 else ' fill-opacity="%.3f"' % (c[3] / 255)
            parts.append('<rect x="%d" y="%d" width="%d" height="1" fill="%s"%s/>' % (x, y, e - x + 1, rgba_hex(c)[:7], op))
            x = e + 1
    parts.append('</svg>')
    open(path, 'w', encoding='utf-8').write('\n'.join(parts))

def safe(name): return re.sub(r'[^\w.-]+', '_', name)

def render_maps(J, sprites, out, k, bg):
    """tilemaps -> <name>_map.png: every visible layer, each cell drawn with frame 0 of its sprite"""
    names = []
    for mname, m in (J.get('tilemaps') or {}).items():
        tw, th, cols, rws = m['tw'], m['th'], m['cols'], m['rows']
        W, H = cols * tw, rws * th
        px = [[(0, 0, 0, 0)] * W for _ in range(H)]
        cache = {}
        for layer in m.get('layers', []):
            if layer.get('visible') is False: continue
            for cy, row in enumerate(layer.get('data', [])[:rws]):
                for cx, name in enumerate(row[:cols]):
                    if not name: continue
                    if name not in cache:
                        s = sprites.get(name)
                        cache[name] = frame_pixels(s['frames'][0], s)[0] if s else [[(255, 0, 255, 255)] * tw for _ in range(th)]
                    for y, r in enumerate(cache[name][:th]):
                        for x, c in enumerate(r[:tw]):
                            if c[3]: px[cy * th + y][cx * tw + x] = c
        fn = safe(mname) + '_map'
        write_png(os.path.join(out, fn + '.png'), W * k, H * k, scaled(W, H, px, k, bg))
        names.append((mname, fn, W, H))
    return names


def cmd_render(a):
    J = load_json(a.json)
    _, sprites = normalize(J)
    out = a.out or os.path.splitext(a.json)[0] + '_preview'
    os.makedirs(out, exist_ok=True)
    bg = hex_rgba(a.bg) if a.bg else None
    items, problems = [], 0
    for name, s in sprites.items():
        w, h, px, probs, fw = sprite_strip(s)
        if not w or not h: print('skip %s: empty' % name); continue
        for p in probs: print('%s: %s' % (name, p))
        problems += len(probs)
        fn = safe(name)
        write_png(os.path.join(out, fn + '.png'), w * a.scale, h * a.scale, scaled(w, h, px, a.scale, bg, a.grid, fw if len(s['frames']) > 1 else None))
        if a.svg: write_svg(os.path.join(out, fn + '.svg'), w, h, px)
        items.append((name, fn, w, h, px))
    # one sheet with every sprite, shelf-packed, 1px gap at sprite scale
    k, gap, maxw = a.scale, 2, max(1200, max(i[2] for i in items) * a.scale)
    x = y = shelf = 0; place = []
    for it in items:
        iw, ih = it[2] * k, it[3] * k
        if x and x + iw > maxw: x, y, shelf = 0, y + shelf + gap * k, 0
        place.append((x, y)); x += iw + gap * k; shelf = max(shelf, ih)
    SW, SH = maxw, y + shelf
    sheet_bg = bg or (0, 0, 0, 0)
    sheet = [[sheet_bg] * SW for _ in range(SH)]
    for (name, fn, w, h, px), (ox, oy) in zip(items, place):
        for j, row in enumerate(scaled(w, h, px, k, bg)):
            sheet[oy + j][ox:ox + len(row)] = row
    write_png(os.path.join(out, '_sheet.png'), SW, SH, sheet)
    maps = render_maps(J, sprites, out, a.scale, bg)
    cells = ''.join('<figure><img src="%s.png"><figcaption>%s <small>%dx%d</small></figcaption></figure>' % (fn, n, w, h) for n, fn, w, h, _ in items)
    cells += ''.join('<figure><img src="%s.png"><figcaption>map %s <small>%dx%d px</small></figcaption></figure>' % (fn, n, w, h) for n, fn, w, h in maps)
    open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(
        '<!doctype html><meta charset="utf-8"><title>%s</title><style>body{font:13px sans-serif;background:%s;margin:16px}'
        'figure{display:inline-block;margin:8px;text-align:center;vertical-align:top}img{image-rendering:pixelated;'
        'background:repeating-conic-gradient(#ddd 0 25%%,#fff 0 50%%) 0 0/16px 16px}small{color:#888}</style><h3>%s · %d sprites</h3>%s'
        % (os.path.basename(a.json), a.bg or '#f4f4f4', os.path.basename(a.json), len(items), cells))
    print('%d sprites%s -> %s (%s problem%s)' % (len(items), ', %d map%s' % (len(maps), '' if len(maps) == 1 else 's') if maps else '', out, problems or 'no', '' if problems == 1 else 's'))
    print('open %s' % os.path.join(out, 'index.html'))

def cmd_check(a):
    _, sprites = normalize(load_json(a.json))
    total = 0
    for name, s in sprites.items():
        w, h, px, probs, fw = sprite_strip(s)
        cols = {c for r in px for c in r if c[3]}
        print('%-24s %3dx%-3d frames %d  colours %d%s' % (name, fw, h, len(s['frames']), len(cols), '' if not probs else '  !' + str(len(probs))))
        for p in probs: print('    ' + p)
        total += len(probs)
    print('%d sprites, %d problem%s' % (len(sprites), total, '' if total == 1 else 's'))

def cmd_fromimg(a):
    w, h, px = read_png(a.png)
    key, tol = (hex_rgba(a.key), a.key_tol) if a.key else (None, 0)
    pal = {}
    if a.palette: pal = dict(load_json(a.palette).get('palette') or {})
    lookup = {hex_rgba(v)[:3]: k for k, v in pal.items()}
    snapped = 0
    def char_of(c):
        nonlocal snapped
        if c[3] < 128: return '.'
        if key and sum(abs(c[i] - key[i]) for i in range(3)) <= tol: return '.'
        rgb = c[:3]
        if rgb in lookup: return lookup[rgb]
        if a.palette and not a.add_colours:
            best = min(lookup, key=lambda q: sum((q[i] - rgb[i]) ** 2 for i in range(3)))
            snapped += 1; return lookup[best]
        ch = next(ch for ch in CHAR_POOL if ch not in pal)
        pal[ch] = rgba_hex((*rgb, 255)); lookup[rgb] = ch; return ch
    grid = [''.join(char_of(c) for c in row) for row in px]
    name = a.name or safe(os.path.splitext(os.path.basename(a.png))[0])
    sprites = {}
    if a.cell:
        cw, ch_ = (int(v) for v in a.cell.lower().split('x'))
        for r in range(h // ch_):
            for c in range(w // cw):
                rows = [line[c * cw:(c + 1) * cw] for line in grid[r * ch_:(r + 1) * ch_]]
                if any(set(x) - {'.'} for x in rows): sprites['%s_r%d_c%d' % (name, r, c)] = {'rows': rows}
    else:
        sprites[name] = {'rows': grid}
    used = {ch for s in sprites.values() for r in s['rows'] for ch in r}
    pal = {k: v for k, v in pal.items() if k in used}  # keep only colours in use: fewer tokens
    out = a.out or os.path.splitext(a.png)[0] + '.json'
    J = {'format': 'pixel-json/1', 'palette': pal, 'sprites': sprites}
    with open(out, 'w', encoding='utf-8') as f: f.write(dump(J))
    print('%s: %dx%d, %d sprite%s, %d colours -> %s' % (a.png, w, h, len(sprites), '' if len(sprites) == 1 else 's', len(pal), out))
    if snapped: print('%d pixels snapped to the nearest palette colour (use --add-colours to keep them)' % snapped)

def dump(J):
    """JSON with one sprite row per line: readable, and cheap to send to an AI."""
    return json.dumps(J, ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser(description='pixel art as JSON <-> PNG/SVG previews')
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('render', help='JSON -> PNG per sprite, _sheet.png, index.html (and SVG)')
    r.add_argument('json'); r.add_argument('-o', '--out'); r.add_argument('--scale', type=int, default=8)
    r.add_argument('--grid', action='store_true', help='pixel grid lines (red line between frames)')
    r.add_argument('--svg', action='store_true'); r.add_argument('--bg', help='background colour, e.g. #fcd8a8')
    c = sub.add_parser('check', help='size, frames, colours and problems of each sprite')
    c.add_argument('json')
    f = sub.add_parser('fromimg', help='PNG -> JSON (send this to the AI instead of the image)')
    f.add_argument('png'); f.add_argument('-o', '--out'); f.add_argument('--name')
    f.add_argument('--cell', help='slice a sheet into cells, e.g. 32x32 (empty cells skipped)')
    f.add_argument('--palette', help='JSON whose "palette" is used; other colours snap to the nearest one')
    f.add_argument('--add-colours', action='store_true', help='with --palette: add new colours instead of snapping')
    f.add_argument('--key', help='background colour to treat as transparent, e.g. #ff00ff')
    f.add_argument('--key-tol', type=int, default=60, help='how close to --key counts (sum of RGB differences)')
    a = ap.parse_args()
    {'render': cmd_render, 'check': cmd_check, 'fromimg': cmd_fromimg}[a.cmd](a)

if __name__ == '__main__':
    main()

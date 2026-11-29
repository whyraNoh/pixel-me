#!/usr/bin/env python3
"""Build pixel-me: draw the example projects, write them to examples/, and bake them into index.html.

    python tools/build.py

Standard library only. The examples are drawn here in code so they are reproducible and free to reuse:
  examples/fruits.json  leaf, apple (two layers), slime (4-frame bounce), coin (4-frame spin)
  examples/field.json   five 16x16 tiles and a 12x8 tilemap, with a day and a night palette theme
"""
import json, math, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PAL = {  # Pastel Farm colours
    'o': '#523c3c',                                              # outline
    'k': '#d54a5c', 'r': '#b8404e', 'R': '#8e2f45', 'p': '#fbb4ac',  # red ramp
    'w': '#fbf0e2',                                              # cream / shine
    'g': '#86c46e', 'G': '#5ea05e', 'l': '#b6e08e',              # leaf ramp
    'b': '#7a5a4c', 'n': '#a07a66',                              # brown
    'y': '#f2c24e', 'Y': '#d99a2a', 'h': '#fde6a0',              # gold ramp
    'a': '#78b878', 'q': '#9cd49a', 'A': '#5a9a5e',              # grass
    'c': '#cfa888', 'C': '#a07a66',                              # soil
    't': '#ebd8c0', 'T': '#c8a890',                              # path
    'u': '#6a9cc8', 'U': '#9cc8e8', 'i': '#d4ecf8',              # water
    'f': '#f0b8cc', 'F': '#d494b5',                              # flower
}
PASTEL = ['#523c3c', '#353c4a', '#5e4660', '#78b878', '#9cd49a', '#c6ecbc', '#5ea05e', '#86c46e', '#b6e08e', '#ebcfb0', '#cfa888', '#a07a66', '#7a5a4c', '#c8a890', '#ebd8c0', '#fbf0e2', '#6a9cc8', '#9cc8e8', '#d4ecf8', '#b8404e', '#d54a5c', '#fbb4ac', '#d99a2a', '#f2c24e', '#fde6a0', '#d494b5', '#f0b8cc', '#fbe0ea']
PICO8 = ['#000000', '#1d2b53', '#7e2553', '#008751', '#ab5236', '#5f574f', '#c2c3c7', '#fff1e8', '#ff004d', '#ffa300', '#ffec27', '#00e436', '#29adff', '#83769c', '#ff77a8', '#ffccaa']


def grid(w, h):
    return [['.'] * w for _ in range(h)]


def rows(g):
    return [''.join(r) for r in g]


def outline(g, ch='o'):
    """put an outline around every filled pixel (4-neighbours)"""
    h, w = len(g), len(g[0])
    src = [r[:] for r in g]
    for y in range(h):
        for x in range(w):
            if src[y][x] == '.' and any(0 <= x + dx < w and 0 <= y + dy < h and src[y + dy][x + dx] != '.' for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                g[y][x] = ch
    return g


def blob(w, h, cx, cy, rx, ry, ramp, shine=None):
    """a shaded ellipse lit from the top-left: ramp = (darker, dark, base, light)"""
    g = grid(w, h)
    for y in range(h):
        for x in range(w):
            nx, ny = (x + .5 - cx) / rx, (y + .5 - cy) / ry
            if nx * nx + ny * ny <= 1:
                v = nx + ny  # -1.4 lit .. +1.4 shadow
                g[y][x] = ramp[0] if v > .95 else ramp[1] if v > .45 else ramp[3] if v < -.85 else ramp[2]
    if shine:
        sx, sy = int(cx - rx * .45), int(cy - ry * .45)
        if 0 <= sy < h and 0 <= sx < w and g[sy][sx] != '.':
            g[sy][sx] = shine
    return g


def flatten(layers):
    out = [r[:] for r in layers[0]]
    for L in layers[1:]:
        for y, r in enumerate(L):
            for x, c in enumerate(r):
                if c != '.':
                    out[y][x] = c
    return out


def used(*grids):
    s = set()
    for g in grids:
        for r in g:
            s.update(r)
    return s


def palette_for(chars):
    return {k: v for k, v in PAL.items() if k in chars}


# ---------------------------------------------------------------------------------- fruits
def fruits():
    # leaf icon: one layer, one frame
    leaf = grid(16, 16)
    for y in range(1, 15):
        for x in range(1, 15):
            u, v = x, 15 - y          # leaf runs from bottom-left to top-right
            d = abs(u - v) / 1.4      # distance from the midrib
            t = (u + v) / 2           # position along the leaf
            width = 4.0 * math.sin(math.pi * min(max((t - 3) / 10.5, 0), 1))
            if d <= width:
                leaf[y][x] = 'G' if u > v + 1 else 'l' if u < v - 2 else 'g'
    for i in range(4, 13):
        leaf[15 - i][i] = 'G'
    leaf[13][2] = leaf[12][3] = 'b'
    leaf = outline(leaf)

    # apple: body layer + leaf layer
    body = blob(16, 16, 8, 9.5, 6.2, 5.8, ('R', 'r', 'k', 'p'), shine='w')
    body[4][7] = body[4][8] = '.'
    body = outline(body)
    top = grid(16, 16)
    for (x, y) in ((8, 1), (8, 2), (8, 3)):
        top[y][x] = 'b'
    for (x, y, c) in ((9, 1, 'g'), (10, 1, 'g'), (11, 1, 'l'), (9, 2, 'G'), (10, 2, 'g'), (11, 2, 'g'), (12, 1, 'o'), (12, 2, 'o'), (10, 0, 'o'), (11, 0, 'o'), (9, 3, 'o'), (10, 3, 'o'), (11, 3, 'o'), (9, 0, 'o')):
        top[y][x] = c

    # slime: 4-frame bounce, squashed when low
    slime = []
    for h_, w_ in ((5.2, 6.6), (6.2, 6.0), (7.2, 5.4), (6.2, 6.0)):
        g = blob(16, 16, 8, 14 - h_, w_, h_, ('A', 'G', 'g', 'l'), shine='w')
        cy = int(14 - h_)
        for ex in (6, 9):
            if g[cy][ex] != '.':
                g[cy][ex] = 'o'
        slime.append(outline(g))

    # coin: 4-frame spin
    coin = []
    for rx in (5.2, 3.4, 1.2, 3.4):
        g = blob(16, 16, 8, 8, rx, 5.6, ('Y', 'Y', 'y', 'h'), shine='w' if rx > 2 else None)
        if rx > 2:
            for y in range(5, 11):
                if g[y][8] != '.':
                    g[y][8] = 'Y'
        coin.append(outline(g))

    sprites = {
        'leaf': {'w': 16, 'h': 16, 'rows': rows(leaf)},
        'apple': {'w': 16, 'h': 16, 'rows': rows(flatten([body, top])),
                  'layers': [{'name': '몸통', 'visible': True, 'frames': [rows(body)]}, {'name': '잎과 꼭지', 'visible': True, 'frames': [rows(top)]}]},
        'slime': {'w': 16, 'h': 16, 'fps': 6, 'frames': [rows(g) for g in slime]},
        'coin': {'w': 16, 'h': 16, 'fps': 8, 'frames': [rows(g) for g in coin]},
    }
    chars = used(leaf, body, top, *slime, *coin)
    pal = palette_for(chars)
    return {
        'format': 'pixel-json/1', 'project': '과일과 애니메이션', 'palette': pal, 'sprites': sprites,
        'drawPalettes': {'이 프로젝트 색': list(dict.fromkeys(pal.values())), 'Pastel Farm 28': PASTEL, 'PICO-8': PICO8},
        'ramps': [[PAL['R'], PAL['r'], PAL['k'], PAL['p']], [PAL['G'], PAL['g'], PAL['l']], [PAL['Y'], PAL['y'], PAL['h']]],
    }


# ---------------------------------------------------------------------------------- field tiles + map
def field():
    def tile(base, spots):
        g = [[base] * 16 for _ in range(16)]
        for ch, a, b, m in spots:
            for y in range(16):
                for x in range(16):
                    if (x * a + y * b) % m == 0:
                        g[y][x] = ch
        return g
    grass = tile('a', [('q', 7, 13, 11), ('A', 5, 3, 13)])
    soil = tile('c', [('C', 3, 7, 5), ('n', 11, 5, 17)])
    for y in (3, 7, 11, 15):
        for x in range(16):
            soil[y][x] = 'C'
    path = tile('t', [('T', 13, 7, 9), ('w', 5, 11, 23)])
    water = tile('u', [('U', 1, 0, 16)])
    for y in range(16):
        for x in range(16):
            if (y + (x // 4) % 2) % 6 == 0 and x % 4 != 3:
                water[y][x] = 'U'
            if (y + (x // 4) % 2) % 6 == 0 and x % 8 == 1:
                water[y][x] = 'i'
    flower = grid(16, 16)
    for cx, cy in ((5, 6), (11, 10)):
        for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1)):
            flower[cy + dy][cx + dx] = 'f'
        flower[cy - 1][cx - 1] = 'F'
        flower[cy][cx] = 'y'
        flower[cy + 2][cx] = 'G'
        flower[cy + 3][cx] = 'G'
    flower = outline(flower)
    tiles = {'grass': grass, 'soil': soil, 'path': path, 'water': water, 'flower': flower}

    cols, rws = 12, 8
    ground = [['grass'] * cols for _ in range(rws)]
    for y in range(2, 5):
        for x in range(3, 9):
            ground[y][x] = 'soil'
    for x in range(cols):
        ground[6][x] = 'path'
    for y in range(0, 3):
        for x in range(9, 12):
            if not (y == 2 and x == 9):
                ground[y][x] = 'water'
    deco = [[None] * cols for _ in range(rws)]
    for x, y in ((1, 1), (2, 4), (10, 4), (5, 7), (11, 7), (0, 5)):
        deco[y][x] = 'flower'

    chars = used(*tiles.values())
    day = palette_for(chars)

    def night(h):  # darker and bluer, same characters
        r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
        r, g, b = r * .55 + 30 * .45, g * .6 + 40 * .4, b * .7 + 90 * .3
        return '#%02x%02x%02x' % (round(r), round(g), round(b))
    return {
        'format': 'pixel-json/1', 'project': '들판 타일', 'palette': day,
        'theme': '낮', 'themes': {'낮': day, '밤': {k: night(v) for k, v in day.items()}},
        'sprites': {n: {'w': 16, 'h': 16, 'rows': rows(g)} for n, g in tiles.items()},
        'tilemaps': {'meadow': {'tw': 16, 'th': 16, 'cols': cols, 'rows': rws, 'layers': [{'name': '바닥', 'visible': True, 'data': ground}, {'name': '장식', 'visible': True, 'data': deco}]}},
        'drawPalettes': {'이 프로젝트 색': list(dict.fromkeys(day.values())), 'Pastel Farm 28': PASTEL},
    }


def main():
    ex = {'fruits': fruits(), 'field': field()}
    os.makedirs(os.path.join(ROOT, 'examples'), exist_ok=True)
    for k, v in ex.items():
        with open(os.path.join(ROOT, 'examples', k + '.json'), 'w', encoding='utf-8') as f:
            json.dump(v, f, ensure_ascii=False, indent=1)
    src = open(os.path.join(ROOT, 'src', 'index.template.html'), encoding='utf-8').read()
    assert '__SAMPLE__' in src
    html = src.replace('__SAMPLE__', json.dumps(ex, ensure_ascii=False, separators=(',', ':')))
    with open(os.path.join(ROOT, 'index.html'), 'w', encoding='utf-8') as f:
        f.write(html)
    print('examples/fruits.json, examples/field.json, index.html (%d bytes)' % len(html))


if __name__ == '__main__':
    main()

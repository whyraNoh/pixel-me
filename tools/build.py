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
    'v': '#7a5a9a', 'V': '#5e4660', 'e': '#a888c8',              # eggplant
    'L': '#d8f0b0',                                              # pale leaf
    's': '#a8b0b8', 'S': '#6c7480',                              # metal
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


# ---------------------------------------------------------------------------------- farm set (guide example)
def put(g, pts, ch):
    for x, y in pts:
        if 0 <= y < len(g) and 0 <= x < len(g[0]):
            g[y][x] = ch


def line(g, x0, y0, x1, y1, ch):
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    e = dx + dy
    while True:
        put(g, [(x0, y0)], ch)
        if x0 == x1 and y0 == y1:
            return g
        e2 = 2 * e
        if e2 >= dy:
            e += dy; x0 += sx
        if e2 <= dx:
            e += dx; y0 += sy


def rect(g, x0, y0, x1, y1, ch):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            put(g, [(x, y)], ch)
    return g


def over(dst, src):
    for y, r in enumerate(src):
        for x, c in enumerate(r):
            if c != '.':
                dst[y][x] = c
    return dst


def pattern_tile(base, spots):
    g = [[base] * 16 for _ in range(16)]
    for ch, a, b, m in spots:
        for y in range(16):
            for x in range(16):
                if (x * a + y * b) % m == 0:
                    g[y][x] = ch
    return g


def wheat(stage):
    g = grid(16, 16)
    h = (3, 7, 10, 11)[stage]
    for i, x in enumerate((3, 6, 9, 12)):
        if stage == 0 and i in (0, 3):
            continue
        top = 15 - h + (i % 2)
        stalk = 'Y' if stage == 3 else 'G'
        line(g, x, 15, x, top, stalk)
        if stage >= 1:
            put(g, [(x - 1, top + h // 2), (x - 2, top + h // 2 - 1)], 'g' if stage < 3 else 'y')
        if stage >= 2:  # the ear: grains alternating on both sides
            for y in range(top - 4, top):
                put(g, [(x, y)], ('l' if stage == 2 else 'h') if y % 2 else ('g' if stage == 2 else 'y'))
                put(g, [(x - 1 if y % 2 else x + 1, y)], 'g' if stage == 2 else 'Y')
            if stage == 3:
                put(g, [(x, top - 5), (x + 1, top - 6)], 'h')
    return g


def cabbage(stage):
    if stage == 0:
        g = grid(16, 16)
        put(g, [(7, 14), (8, 14), (6, 13), (9, 13), (5, 12), (10, 12)], 'g')
        put(g, [(7, 15), (8, 15)], 'G')
        return g
    if stage == 1:
        return blob(16, 16, 8, 12.5, 3.6, 2.6, ('G', 'G', 'g', 'l'))
    if stage == 2:
        g = blob(16, 16, 8, 11.5, 5.2, 3.9, ('G', 'G', 'g', 'l'))
        return over(g, blob(16, 16, 8, 11, 2.6, 2, ('g', 'g', 'l', 'L')))
    g = blob(16, 16, 8, 10.5, 7, 5.2, ('G', 'G', 'g', 'l'))
    head = outline(blob(16, 16, 8, 10, 4.2, 3.6, ('g', 'l', 'l', 'L'), shine='w'), 'G')
    over(g, head)
    put(g, [(4, 9), (12, 9), (3, 11), (13, 11)], 'l')
    return g


def eggplant(stage):
    g = grid(16, 16)
    h = (3, 7, 10, 11)[stage]
    line(g, 8, 15, 8, 15 - h, 'G')
    leaves = [(6, 14), (10, 14)] if stage == 0 else [(6, 12), (10, 11), (6, 8), (10, 7)][:2 if stage == 1 else 4]
    for lx, ly in leaves:
        side = -1 if lx < 8 else 1
        put(g, [(lx, ly), (lx + side, ly - 1), (lx, ly - 1), (lx + side, ly), (lx + 2 * side, ly - 1)], 'g')
        put(g, [(lx + side, ly - 2)], 'l')
    if stage == 2:
        put(g, [(8, 15 - h - 1), (7, 15 - h), (9, 15 - h)], 'e')
    if stage == 3:
        fruit = grid(16, 16)
        for cx, cy in ((5.5, 11.5), (11, 12.5)):
            over(fruit, blob(16, 16, cx, cy, 2.1, 3.3, ('V', 'V', 'v', 'e'), shine='w'))
        fruit = outline(fruit)
        over(g, fruit)
        put(g, [(5, 7), (6, 7), (11, 8), (10, 8)], 'G')
    return g


def farm():
    T = {}
    # ground tiles (no outline, they tile)
    T['grass'] = pattern_tile('a', [('q', 7, 13, 11), ('A', 5, 3, 13)])
    dry = pattern_tile('c', [('T', 13, 7, 19)])
    wet = pattern_tile('C', [('n', 11, 5, 17)])
    for y in (3, 7, 11, 15):
        for x in range(16):
            dry[y][x] = 'C'
            wet[y][x] = 'b'
    T['soil_dry'], T['soil_wet'] = dry, wet
    T['path'] = pattern_tile('t', [('T', 13, 7, 9), ('w', 5, 11, 23)])
    fence = grid(16, 16)
    for x0 in (2, 12):
        rect(fence, x0, 3, x0 + 1, 14, 'n'); line(fence, x0 + 1, 3, x0 + 1, 14, 'b')
    for y0 in (5, 10):
        rect(fence, 0, y0, 15, y0, 'T'); rect(fence, 0, y0 + 1, 15, y0 + 1, 'n')
    T['fence'] = outline(fence)
    crops = {'wheat': [wheat(s) for s in range(4)], 'cabbage': [cabbage(s) for s in range(4)], 'eggplant': [eggplant(s) for s in range(4)]}
    # items
    I = {}
    bundle = grid(16, 16)
    for x, x2 in ((5, 7), (8, 8), (11, 9)):
        line(bundle, x, 6, x2, 14, 'Y')
        for y in range(2, 6):
            put(bundle, [(x, y)], 'y' if y % 2 else 'h'); put(bundle, [(x - 1 if y % 2 else x + 1, y)], 'Y')
    rect(bundle, 6, 10, 10, 11, 'b')
    I['wheat_bundle'] = outline(bundle)
    cab = blob(16, 16, 8, 8.5, 6.5, 5.6, ('G', 'G', 'g', 'l'))
    over(cab, outline(blob(16, 16, 8, 8, 4, 3.6, ('g', 'l', 'l', 'L'), shine='w'), 'G'))
    I['cabbage_item'] = outline(cab)
    egg = grid(16, 16)
    for y in range(16):
        for x in range(16):
            u, v = ((x + .5 - 7.5) + (y + .5 - 9)) / 1.414, ((x + .5 - 7.5) - (y + .5 - 9)) / 1.414
            if (u / 3.3) ** 2 + (v / 6.4) ** 2 <= 1:
                egg[y][x] = 'V' if u > 1.6 or v < -4.5 else 'e' if u < -1.9 else 'v'
    put(egg, [(12, 4), (11, 4), (12, 5), (13, 3), (11, 5)], 'G'); put(egg, [(13, 2)], 'g')
    put(egg, [(6, 8)], 'w')
    I['eggplant_item'] = outline(egg)
    bag = blob(16, 16, 8, 10.5, 5.6, 4.8, ('T', 'T', 't', 'w'))
    rect(bag, 6, 4, 10, 5, 'b'); put(bag, [(6, 2), (7, 3), (9, 3), (10, 2), (8, 3)], 'T')
    put(bag, [(7, 10), (8, 11), (9, 10), (8, 9)], 'G')
    I['seed_bag'] = outline(bag)
    can = grid(16, 16)
    rect(can, 3, 7, 10, 13, 's'); line(can, 10, 7, 10, 13, 'S'); line(can, 3, 13, 10, 13, 'S'); line(can, 4, 8, 4, 11, 'i')
    line(can, 11, 10, 14, 6, 'S'); put(can, [(15, 5), (14, 5), (15, 6)], 's')
    put(can, [(4, 5), (5, 4), (6, 4), (7, 4), (8, 5), (4, 6), (8, 6)], 'S')
    I['watering_can'] = outline(can)
    hoe = grid(16, 16)
    line(hoe, 2, 14, 10, 6, 'n'); line(hoe, 3, 14, 11, 6, 'b')
    rect(hoe, 9, 3, 13, 4, 's'); put(hoe, [(12, 5), (13, 5), (13, 6)], 'S'); put(hoe, [(9, 2), (10, 2)], 's')
    I['hoe'] = outline(hoe)
    basket = grid(16, 16)
    for y in range(9, 15):
        for x in range(16):
            nx, ny = (x + .5 - 8) / 6.5, (y + .5 - 9) / 5.5
            if nx * nx + ny * ny <= 1:
                basket[y][x] = 'b' if (x + y) % 3 == 0 else 'n' if x > 8 else 'T'
    rect(basket, 1, 9, 14, 9, 'T')
    for x in range(3, 13):
        yy = 9 - int(round(5 * math.sqrt(max(0, 1 - ((x + .5 - 8) / 5) ** 2))))
        put(basket, [(x, yy)], 'n')
    put(basket, [(6, 8), (7, 7), (9, 8)], 'k'); put(basket, [(8, 8), (10, 8)], 'g')
    I['basket'] = outline(basket)
    # props
    P_ = {}
    crate = rect(grid(16, 16), 2, 3, 13, 13, 'n')
    for y in (3, 8, 13):
        line(crate, 2, y, 13, y, 'b')
    line(crate, 2, 3, 2, 13, 'b'); line(crate, 13, 3, 13, 13, 'b'); line(crate, 3, 12, 12, 4, 'T')
    P_['crate'] = outline(crate)
    barrel = grid(16, 16)
    for y in range(2, 15):
        hw = 4 + 1.3 * (1 - ((y - 8) / 6.5) ** 2)
        for x in range(16):
            if abs(x + .5 - 8) <= hw:
                barrel[y][x] = 'T' if x + .5 < 8 - hw + 2 else 'b' if x + .5 > 8 + hw - 2 else 'n'
    for y in (4, 11):
        for x in range(16):
            if barrel[y][x] != '.':
                barrel[y][x] = 'S'
    P_['barrel'] = outline(barrel)
    hay = blob(16, 16, 8, 10, 7, 5, ('Y', 'Y', 'y', 'h'))
    for y in range(16):
        for x in range(16):
            if hay[y][x] != '.' and (x * 3 + y * 5) % 7 == 0:
                hay[y][x] = 'Y'
    P_['haystack'] = outline(hay)
    # sheep, two frames: standing and grazing
    sheep = []
    for f in range(2):
        g = grid(16, 16)
        for cx, cy, r in ((7, 8, 3.2), (10, 7.5, 3), (11.5, 10, 2.8), (8, 10.5, 3)):
            for y in range(16):
                for x in range(16):
                    if (x + .5 - cx) ** 2 + (y + .5 - cy) ** 2 <= r * r:
                        g[y][x] = 'T' if (x - 9) + (y - 9) > 3 else 'w'
        put(g, [(6, 13), (6, 14), (11, 13), (11, 14)], 'b')
        hy = 7 + f * 2
        for y in range(hy, hy + 4):
            for x in range(2, 6):
                if (x + .5 - 3.8) ** 2 / 3.2 + (y + .5 - hy - 2) ** 2 / 4 <= 1:
                    g[y][x] = 'b'
        put(g, [(2, hy), (5, hy)], 'b'); put(g, [(3, hy + 1)], 'w' if f == 0 else 'b')
        sheep.append(outline(g))
    if True:  # grass under the grazing head
        put(sheep[1], [(2, 15), (4, 15)], 'g')

    sprites = {}
    for n, g in T.items():
        sprites[n] = {'w': 16, 'h': 16, 'rows': rows(g)}
    for n, frames in crops.items():
        sprites[n] = {'w': 16, 'h': 16, 'fps': 2, 'frames': [rows(g) for g in frames]}
        sprites[n + '_ripe'] = {'w': 16, 'h': 16, 'rows': rows(frames[3])}
    for n, g in {**I, **P_}.items():
        sprites[n] = {'w': 16, 'h': 16, 'rows': rows(g)}
    sprites['sheep'] = {'w': 16, 'h': 16, 'fps': 2, 'frames': [rows(g) for g in sheep]}

    cols, rws = 14, 10
    ground = [['grass'] * cols for _ in range(rws)]
    deco = [[None] * cols for _ in range(rws)]
    for y in range(2, 7):
        for x in range(2, 6):
            ground[y][x] = 'soil_wet'
        for x in range(7, 11):
            ground[y][x] = 'soil_dry'
    for x in range(cols):
        ground[8][x] = 'path'
        deco[0][x] = 'fence'
    for x in range(2, 6):
        deco[2][x] = deco[3][x] = 'wheat_ripe'
        deco[5][x] = deco[6][x] = 'cabbage_ripe'
        deco[4][x] = 'wheat'
    for x in range(7, 11):
        deco[2][x] = deco[3][x] = 'eggplant_ripe'
        deco[5][x] = 'cabbage'
    deco[2][12] = 'sheep'; deco[3][13] = 'sheep'; deco[5][12] = 'haystack'
    deco[9][11] = 'crate'; deco[9][12] = 'barrel'; deco[7][1] = 'basket'; deco[7][2] = 'watering_can'
    chars = used(*T.values(), *[g for fr in crops.values() for g in fr], *I.values(), *P_.values(), *sheep)
    day = palette_for(chars)

    def dusk(h):  # warm evening light, same characters
        r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
        r, g, b = r * .78 + 255 * .14, g * .7 + 150 * .12, b * .62 + 120 * .1
        return '#%02x%02x%02x' % tuple(min(255, round(v)) for v in (r, g, b))
    return {
        'format': 'pixel-json/1', 'project': '농장 세트', 'palette': day,
        'theme': '낮', 'themes': {'낮': day, '노을': {k: dusk(v) for k, v in day.items()}},
        'sprites': sprites,
        'tilemaps': {'farm': {'tw': 16, 'th': 16, 'cols': cols, 'rows': rws, 'layers': [{'name': '바닥', 'visible': True, 'data': ground}, {'name': '작물과 소품', 'visible': True, 'data': deco}]}},
        'drawPalettes': {'농장 색': list(dict.fromkeys(day.values())), 'Pastel Farm 28': PASTEL},
        'ramps': [[PAL['Y'], PAL['y'], PAL['h']], [PAL['G'], PAL['g'], PAL['l'], PAL['L']], [PAL['V'], PAL['v'], PAL['e']], [PAL['b'], PAL['n'], PAL['T']]],
    }


def main():
    ex = {'fruits': fruits(), 'field': field()}
    os.makedirs(os.path.join(ROOT, 'examples'), exist_ok=True)
    with open(os.path.join(ROOT, 'examples', 'farm.json'), 'w', encoding='utf-8') as f:  # guide example, not seeded into the app
        json.dump(farm(), f, ensure_ascii=False, indent=1)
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

#!/usr/bin/env python3
"""Draw the guide's AI-tutorial example (a potion, three stages) to examples/potion.json.

    python tools/tutorial_art.py && python tools/pixeljson.py render examples/potion.json -o guide/img/tutorial --scale 10

The stages stand in for: your rough sketch, an answer an AI might give, and the piece after the shading helper.
They are drawn here in code; real AI answers differ every time.
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAL = {'o': '#523c3c', 's': '#9cc8e8', 'S': '#d4ecf8', 'v': '#8a5ac8', 'V': '#5e4660', 'e': '#b89ae8', 'b': '#a07a66', 'B': '#7a5a4c', 'w': '#fbf0e2', 'k': '#c6ecbc'}


def blank():
    return [['.'] * 16 for _ in range(16)]


def shape():
    g = blank()
    for y in range(16):
        for x in range(16):
            if (x + .5 - 8) ** 2 + (y + .5 - 10.5) ** 2 <= 4.6 ** 2:
                g[y][x] = 'x'
    for y in range(3, 7):
        for x in (7, 8):
            g[y][x] = 'x'
    for y in (1, 2):
        for x in range(6, 10):
            g[y][x] = 'c'
    return g


def outline(g):
    src = [r[:] for r in g]
    for y in range(16):
        for x in range(16):
            if src[y][x] == '.' and any(0 <= x + a < 16 and 0 <= y + b < 16 and src[y + b][x + a] != '.' for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                g[y][x] = 'o'
    return g


sketch = [['v' if c != '.' else '.' for c in r] for r in shape()]
flat = shape()
for y in range(16):
    for x in range(16):
        c = flat[y][x]
        if c == 'x':
            flat[y][x] = 'v' if y >= 9 else 's'
        elif c == 'c':
            flat[y][x] = 'b'
flat = outline(flat)
final = [r[:] for r in flat]
for y in range(16):
    for x in range(16):
        c = final[y][x]
        side = (x - 8) + (y - 10)
        if c == 'v':
            final[y][x] = 'V' if side > 3 else 'e' if side < -4 else 'v'
        if c == 's' and side < -3:
            final[y][x] = 'S'
        if c == 'b' and x >= 8:
            final[y][x] = 'B'
for x, y in ((5, 8), (5, 9), (6, 7)):
    final[y][x] = 'w'
final[11][10] = final[12][9] = 'k'  # a little glow in the potion
rows = lambda g: [''.join(r) for r in g]
used = {c for g in (sketch, flat, final) for r in g for c in r}
J = {'format': 'pixel-json/1', 'project': 'potion tutorial', 'palette': {k: v for k, v in PAL.items() if k in used},
     'sprites': {'potion_1_sketch': {'w': 16, 'h': 16, 'rows': rows(sketch)}, 'potion_2_ai': {'w': 16, 'h': 16, 'rows': rows(flat)}, 'potion_3_final': {'w': 16, 'h': 16, 'rows': rows(final)}}}
with open(os.path.join(ROOT, 'examples', 'potion.json'), 'w', encoding='utf-8') as f:
    json.dump(J, f, ensure_ascii=False, indent=1)
print('examples/potion.json')

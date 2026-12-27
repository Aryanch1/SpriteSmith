"""SpriteSmith exporters: PNG sheets, SVG sheets, atlas JSON and tile maps.

The PNG writer is hand rolled on zlib and struct so the whole tool runs
on the standard library alone, offline, with nothing to install.
"""
from __future__ import annotations

import json
import random
import struct
import zlib
from pathlib import Path

from .core import ACTIONS, DURATIONS, FRAME_COUNTS, HEIGHT, LOOPING, PALETTES, WIDTH, Brief


def _rgba(hex_color: str) -> tuple[int, int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255


def write_png(path: Path, pixels: list[list[tuple[int, int, int, int]]]) -> None:
    height = len(pixels)
    width = len(pixels[0]) if height else 0
    raw = b"".join(b"\x00" + b"".join(struct.pack("BBBB", *px) for px in row) for row in pixels)

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    path.write_bytes(png)


def sheet_pixels(sprites: dict, palette: str, direction: str = "east", scale: int = 4):
    """Lay actions out as rows and frames as columns. Returns pixels and atlas."""
    colors = {code: _rgba(hexv) for code, hexv in PALETTES[palette].items()}
    transparent = (0, 0, 0, 0)
    cols = max(FRAME_COUNTS.values())
    rows = len(ACTIONS)
    width, height = cols * WIDTH * scale, rows * HEIGHT * scale
    pixels = [[transparent] * width for _ in range(height)]
    atlas: dict = {"frameWidth": WIDTH, "frameHeight": HEIGHT, "scale": scale,
                   "direction": direction, "actions": {}}
    for r, action in enumerate(ACTIONS):
        frames_meta = []
        for f, grid in enumerate(sprites[direction][action]):
            frames_meta.append({"x": f * WIDTH * scale, "y": r * HEIGHT * scale,
                                "w": WIDTH * scale, "h": HEIGHT * scale,
                                "durationMs": DURATIONS[action]})
            for y, row in enumerate(grid):
                for x, code in enumerate(row):
                    if code == ".":
                        continue
                    px = colors[code]
                    for dy in range(scale):
                        base = pixels[(r * HEIGHT + y) * scale + dy]
                        start = (f * WIDTH + x) * scale
                        for dx in range(scale):
                            base[start + dx] = px
        atlas["actions"][action] = {"loop": action in LOOPING, "frames": frames_meta}
    return pixels, atlas


def sheet_svg(sprites: dict, palette: str, direction: str = "east", scale: int = 6) -> str:
    colors = PALETTES[palette]
    cols = max(FRAME_COUNTS.values())
    width, height = cols * WIDTH * scale, len(ACTIONS) * HEIGHT * scale
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
             f'viewBox="0 0 {width} {height}" shape-rendering="crispEdges">']
    for r, action in enumerate(ACTIONS):
        for f, grid in enumerate(sprites[direction][action]):
            ox, oy = f * WIDTH * scale, r * HEIGHT * scale
            for y, row in enumerate(grid):
                run_code, run_start = None, 0
                for x, code in enumerate(row + "."):
                    if code != run_code:
                        if run_code and run_code != ".":
                            parts.append(f'<rect x="{ox + run_start * scale}" y="{oy + y * scale}" '
                                         f'width="{(x - run_start) * scale}" height="{scale}" '
                                         f'fill="{colors[run_code]}"/>')
                        run_code, run_start = code, x
    parts.append("</svg>")
    return "\n".join(parts)


TILES = {".": "grass", "T": "tree", "~": "water", "#": "path", "H": "house",
         "F": "flowers", "R": "rock", "C": "coin", "S": "spawn", "X": "goal"}
SOLID = {"T", "~", "H", "R"}


def make_map(seed: int = 7, width: int = 28, height: int = 18, theme: str = "grove") -> dict:
    """A seeded tile map with a guaranteed walkable path from spawn to goal."""
    rng = random.Random(seed)
    grid = [["."] * width for _ in range(height)]
    for _ in range(width * height // 9):
        grid[rng.randrange(height)][rng.randrange(width)] = rng.choice("TTTFR")
    # a pond in one corner area
    px, py = rng.randrange(width // 2, width - 6), rng.randrange(1, height // 3)
    for dy in range(3):
        for dx in range(5):
            if (dx, dy) not in ((0, 0), (4, 0), (0, 2), (4, 2)):
                grid[py + dy][px + dx] = "~"
    for _ in range(3):
        grid[rng.randrange(1, height - 1)][rng.randrange(1, width - 1)] = "H"
    spawn, goal = (1, height - 2), (width - 2, 1)
    # carve an L shaped path so the map is always solvable
    x, y = spawn
    while x != goal[0]:
        grid[y][x] = "#"
        x += 1 if goal[0] > x else -1
    while y != goal[1]:
        grid[y][x] = "#"
        y += 1 if goal[1] > y else -1
    grid[spawn[1]][spawn[0]] = "S"
    grid[goal[1]][goal[0]] = "X"
    coins = 0
    while coins < 8:
        cx, cy = rng.randrange(width), rng.randrange(height)
        if grid[cy][cx] == ".":
            grid[cy][cx] = "C"
            coins += 1
    rows = ["".join(r) for r in grid]
    return {"seed": seed, "theme": theme, "width": width, "height": height,
            "tiles": TILES, "solid": sorted(SOLID), "rows": rows,
            "spawn": list(spawn), "goal": list(goal), "coins": coins}


def reachable(tile_map: dict) -> bool:
    rows, solid = tile_map["rows"], set(tile_map["solid"])
    start, goal = tuple(tile_map["spawn"]), tuple(tile_map["goal"])
    seen, stack = {start}, [start]
    while stack:
        x, y = stack.pop()
        if (x, y) == goal:
            return True
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < tile_map["width"] and 0 <= ny < tile_map["height"] \
                    and (nx, ny) not in seen and rows[ny][nx] not in solid:
                seen.add((nx, ny))
                stack.append((nx, ny))
    return False


def bundle(brief: Brief, sprites: dict, out: Path, scale: int = 4) -> dict:
    """Write the full asset bundle and return a manifest of what landed."""
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for direction in ("east", "west", "south", "north"):
        pixels, atlas = sheet_pixels(sprites, brief.palette, direction, scale)
        name = f"{brief.name.lower()}_{direction}.png"
        write_png(out / name, pixels)
        written.append(name)
        if direction == "east":
            (out / "atlas.json").write_text(json.dumps(
                {"name": brief.name, "archetype": brief.archetype, "palette": brief.palette,
                 "colors": PALETTES[brief.palette], **atlas}, indent=2))
            written.append("atlas.json")
            (out / f"{brief.name.lower()}_east.svg").write_text(
                sheet_svg(sprites, brief.palette, direction))
            written.append(f"{brief.name.lower()}_east.svg")
    tile_map = make_map(brief.seed, theme=brief.palette)
    (out / "map.json").write_text(json.dumps(tile_map, indent=2))
    written.append("map.json")
    (out / "frames.json").write_text(json.dumps(
        {"name": brief.name, "palette": PALETTES[brief.palette], "sprites": sprites}, indent=2))
    written.append("frames.json")
    manifest = {"name": brief.name, "archetype": brief.archetype, "palette": brief.palette,
                "seed": brief.seed, "files": written, "mapReachable": reachable(tile_map)}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest

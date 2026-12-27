"""SpriteSmith core: brief parsing, procedural pixel characters, validation.

A character is a grid of single character codes. Each code maps to a
palette slot, so the same drawing can be recolored, flashed for a hurt
frame, or exported to PNG and SVG without touching the art.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field

WIDTH = 24
HEIGHT = 28

# Palette slots: O outline, S skin or shell, H hair or hat, C cloth,
# A accent, M metal, W weapon glow, E eye, B boot, T trim
PALETTES: dict[str, dict[str, str]] = {
    "ember": {"O": "#241a20", "S": "#f2c49b", "H": "#7a2e1d", "C": "#b23a2e",
              "A": "#f0a832", "M": "#c8ccd4", "W": "#ffe08a", "E": "#241a20",
              "B": "#4a2c20", "T": "#f6e3c5"},
    "tide": {"O": "#12242e", "S": "#e8b48c", "H": "#173f5f", "C": "#1d7a8c",
             "A": "#37c8b4", "M": "#d5dde2", "W": "#a8ecff", "E": "#12242e",
             "B": "#2c3e46", "T": "#eaf6f6"},
    "grove": {"O": "#1c2a1a", "S": "#f0c8a0", "H": "#4a3220", "C": "#3e7a3a",
              "A": "#a8c83a", "M": "#c8ccd4", "W": "#d8f79a", "E": "#1c2a1a",
              "B": "#3a2a1c", "T": "#f2ecd8"},
    "violet": {"O": "#221430", "S": "#eec39e", "H": "#3a1d5e", "C": "#6a3aa8",
               "A": "#c86ae0", "M": "#d8d2e8", "W": "#ffb8f2", "E": "#221430",
               "B": "#2e1d42", "T": "#f4eafc"},
    "sand": {"O": "#33241a", "S": "#c98a5a", "H": "#241a12", "C": "#c88a3a",
             "A": "#e85a3a", "M": "#e0d8c8", "W": "#fff0b0", "E": "#33241a",
             "B": "#4a3420", "T": "#faf0dc"},
    "frost": {"O": "#1a2432", "S": "#f4d0ae", "H": "#e8ecf2", "C": "#4a6a9a",
              "A": "#8ac8ec", "M": "#eef2f8", "W": "#c8f4ff", "E": "#1a2432",
              "B": "#2c3a4c", "T": "#ffffff"},
}

ARCHETYPES = ("knight", "mage", "robot", "fox", "astronaut", "witch", "ranger", "slime")
ACTIONS = ("idle", "walk", "run", "attack", "jump", "hurt")
DIRECTIONS = ("east", "west", "south", "north")
LOOPING = {"idle", "walk", "run"}
DURATIONS = {"idle": 220, "walk": 130, "run": 90, "attack": 110, "jump": 140, "hurt": 160}
FRAME_COUNTS = {"idle": 4, "walk": 6, "run": 6, "attack": 5, "jump": 5, "hurt": 3}

_KEYWORDS = {
    "knight": ("knight", "sword", "paladin", "warrior", "shield"),
    "mage": ("mage", "wizard", "sorcerer", "staff", "spell"),
    "robot": ("robot", "android", "mech", "bot", "machine"),
    "fox": ("fox", "kitsune", "vixen"),
    "astronaut": ("astronaut", "space", "cosmonaut", "visor"),
    "witch": ("witch", "broom", "warlock"),
    "ranger": ("ranger", "archer", "bow", "hunter", "scout"),
    "slime": ("slime", "blob", "jelly", "ooze"),
}
_PALETTE_WORDS = {
    "ember": ("red", "fire", "ember", "crimson", "flame", "orange"),
    "tide": ("blue", "teal", "ocean", "tide", "sea", "aqua"),
    "grove": ("green", "forest", "grove", "leaf", "moss"),
    "violet": ("purple", "violet", "arcane", "lavender"),
    "sand": ("sand", "desert", "gold", "amber", "dune"),
    "frost": ("white", "frost", "ice", "snow", "silver"),
}


@dataclass
class Brief:
    name: str = "Hero"
    archetype: str = "knight"
    palette: str = "ember"
    seed: int = 7
    accessory: str = ""

    def validate(self) -> None:
        if self.archetype not in ARCHETYPES:
            raise ValueError(f"unknown archetype {self.archetype!r}; choose from {ARCHETYPES}")
        if self.palette not in PALETTES:
            raise ValueError(f"unknown palette {self.palette!r}; choose from {tuple(PALETTES)}")
        if not self.name.strip():
            raise ValueError("name must not be empty")


def parse_brief(text: str, name: str = "") -> Brief:
    """Turn one sentence of request into a structured brief."""
    low = text.lower()
    archetype = "knight"
    best = 0
    for arch, words in _KEYWORDS.items():
        score = sum(1 for w in words if re.search(rf"\b{re.escape(w)}\b", low))
        if score > best:
            best, archetype = score, arch
    palette = "ember"
    best = 0
    for pal, words in _PALETTE_WORDS.items():
        score = sum(1 for w in words if re.search(rf"\b{re.escape(w)}\b", low))
        if score > best:
            best, palette = score, pal
    seed = int(hashlib.sha256(low.encode()).hexdigest()[:6], 16) % 100000
    accessory = ""
    for word in ("scarf", "cape", "hat", "crown", "goggles", "ribbon", "mask"):
        if re.search(rf"\b{word}\b", low):
            accessory = word
            break
    if not name:
        m = re.search(r"\bnamed\s+([A-Za-z][A-Za-z0-9 ]{0,24}?)(?:\s+with\b|\s+in\b|[.,]|$)", text)
        name = m.group(1).strip().title() if m else archetype.title()
    brief = Brief(name=name, archetype=archetype, palette=palette, seed=seed, accessory=accessory)
    brief.validate()
    return brief


class Canvas:
    def __init__(self, w: int = WIDTH, h: int = HEIGHT):
        self.w, self.h = w, h
        self.rows = [["."] * w for _ in range(h)]

    def put(self, x: int, y: int, code: str) -> None:
        if 0 <= x < self.w and 0 <= y < self.h:
            self.rows[y][x] = code

    def rect(self, x: int, y: int, w: int, h: int, code: str) -> None:
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.put(xx, yy, code)

    def hline(self, x: int, y: int, w: int, code: str) -> None:
        self.rect(x, y, w, 1, code)

    def vline(self, x: int, y: int, h: int, code: str) -> None:
        self.rect(x, y, 1, h, code)

    def diag(self, x: int, y: int, dx: int, dy: int, steps: int, code: str) -> None:
        for i in range(steps):
            self.put(x + dx * i, y + dy * i, code)

    def outline(self) -> None:
        """Add a one pixel outline around every filled region."""
        src = [row[:] for row in self.rows]
        for y in range(self.h):
            for x in range(self.w):
                if src[y][x] != ".":
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < self.w and 0 <= ny < self.h and src[ny][nx] not in (".", "O"):
                        self.rows[y][x] = "O"
                        break

    def grid(self) -> list[str]:
        return ["".join(r) for r in self.rows]


def _draw(brief: Brief, pose: dict) -> list[str]:
    """Draw one frame. Pose keys: bob, leg (phase), arm, weapon, squash, lean."""
    c = Canvas()
    bob = pose.get("bob", 0)
    leg = pose.get("leg", 0)          # -1, 0, 1 stride phase
    arm = pose.get("arm", 0)          # 0 down, 1 raised, 2 thrust, 3 overhead
    squash = pose.get("squash", 0)    # crouch amount
    lean = pose.get("lean", 0)
    arch = brief.archetype
    cx = 10 + lean                   # body center column
    top = 3 + bob + squash

    if arch == "slime":
        wob = pose.get("wobble", 0)
        body_h = 11 - squash * 2 + (1 if wob else 0)
        base = HEIGHT - 2
        for i in range(body_h):
            inset = max(0, (body_h - i) // 3 - 1)
            c.rect(cx - 6 + inset, base - i, 13 - inset * 2, 1, "C")
        c.rect(cx - 4, base - body_h + 2, 3, 2, "T")
        ey = base - body_h + 5
        c.put(cx - 3, ey, "E"); c.put(cx + 3, ey, "E")
        c.hline(cx - 1, ey + 3, 3, "O")
        if arm >= 2:
            c.diag(cx + 7, base - 6, 1, -1, 5, "W")
            c.put(cx + 12, base - 11, "A")
        c.outline()
        return c.grid()

    # legs and boots (ground row is HEIGHT - 2)
    hip_y = top + 15
    foot_y = HEIGHT - 2
    spread = 3 + abs(leg) * 2
    lift_l = 2 if leg == 1 else 0
    lift_r = 2 if leg == -1 else 0
    if pose.get("air"):
        lift_l = lift_r = 3
        spread = 2
    for side, lift in ((-1, lift_l), (1, lift_r)):
        lx = cx + side * spread
        c.vline(lx, hip_y, max(1, foot_y - lift - hip_y), "C" if arch != "robot" else "M")
        c.vline(lx + (1 if side > 0 else -1), hip_y, max(1, foot_y - lift - hip_y), "C" if arch != "robot" else "M")
        c.hline(lx - 1, foot_y - lift, 4, "B")

    # torso
    torso = "M" if arch in ("knight", "robot", "astronaut") else "C"
    c.rect(cx - 4, top + 8, 9, 8, torso)
    c.hline(cx - 4, top + 14, 9, "B")            # belt
    c.put(cx, top + 14, "A")                     # buckle
    c.rect(cx - 1, top + 9, 3, 4, "A" if arch != "robot" else "W")  # chest emblem or core
    if arch == "fox":
        c.rect(cx - 8, hip_y - 1, 3, 6, "A")     # tail
        c.rect(cx - 8, hip_y + 3, 3, 2, "T")
    if brief.accessory == "cape" or arch == "mage":
        c.rect(cx - 6, top + 8, 2, 11, "H")

    # back arm
    c.diag(cx - 5, top + 9, -1, 1, 4, torso)
    c.put(cx - 8, top + 13, "S")

    # head
    head = "M" if arch in ("knight", "robot", "astronaut") else "S"
    c.rect(cx - 3, top, 7, 7, head)
    if arch == "knight":
        c.hline(cx - 3, top + 3, 7, "O")         # visor slit
        c.vline(cx, top - 2, 2, "A")             # plume
        c.put(cx + 1, top - 2, "A")
    elif arch == "robot":
        c.vline(cx, top - 3, 3, "M")
        c.put(cx, top - 4, "W")
        c.rect(cx - 2, top + 2, 5, 2, "E")
        c.put(cx - 1, top + 2, "W"); c.put(cx + 1, top + 2, "W")
        c.hline(cx - 1, top + 5, 3, "O")
    elif arch == "astronaut":
        c.rect(cx - 2, top + 1, 5, 4, "E")
        c.put(cx - 1, top + 1, "W"); c.put(cx, top + 2, "W")
        c.hline(cx - 3, top + 6, 7, "A")
    elif arch == "fox":
        c.diag(cx - 3, top, 0, -1, 3, "H"); c.diag(cx - 2, top, 0, -1, 2, "H")
        c.diag(cx + 3, top, 0, -1, 3, "H"); c.diag(cx + 2, top, 0, -1, 2, "H")
        c.rect(cx - 3, top, 7, 3, "H")
        c.put(cx - 2, top + 3, "E"); c.put(cx + 2, top + 3, "E")
        c.put(cx, top + 5, "O")
    elif arch in ("mage", "witch"):
        c.rect(cx - 5, top + 1, 11, 1, "H")      # brim
        c.rect(cx - 2, top - 3, 5, 4, "H")
        c.put(cx + 2, top - 4, "H")
        c.put(cx - 2, top + 4, "E"); c.put(cx + 2, top + 4, "E")
        if arch == "mage":
            c.rect(cx - 2, top + 6, 5, 3, "T")   # beard
    else:  # ranger
        c.rect(cx - 3, top, 7, 2, "H")
        c.put(cx - 2, top + 3, "E"); c.put(cx + 2, top + 3, "E")
        c.hline(cx - 3, top + 2, 7, "A")         # headband

    if brief.accessory == "scarf":
        c.hline(cx - 3, top + 7, 7, "A")
        c.diag(cx - 4, top + 8, -1, 1, 4, "A")
    elif brief.accessory == "crown":
        c.hline(cx - 2, top - 2, 5, "A")
        c.put(cx - 2, top - 3, "A"); c.put(cx, top - 3, "A"); c.put(cx + 2, top - 3, "A")
    elif brief.accessory == "goggles":
        c.hline(cx - 3, top + 3, 7, "A")

    # front arm and weapon
    sh_y = top + 9
    weapon = {"knight": "sword", "mage": "staff", "robot": "blaster", "fox": "paw",
              "astronaut": "blaster", "witch": "broom", "ranger": "bow"}.get(arch, "sword")
    if arm == 0:      # resting, weapon point down
        c.diag(cx + 5, sh_y, 1, 1, 4, torso)
        c.put(cx + 8, sh_y + 4, "S")
        _weapon(c, weapon, cx + 9, sh_y + 5, "down")
    elif arm == 1:    # raised
        c.diag(cx + 5, sh_y, 1, -1, 4, torso)
        c.put(cx + 8, sh_y - 4, "S")
        _weapon(c, weapon, cx + 9, sh_y - 5, "up")
    elif arm == 2:    # thrust forward
        c.hline(cx + 5, sh_y + 1, 5, torso)
        c.put(cx + 10, sh_y + 1, "S")
        _weapon(c, weapon, cx + 11, sh_y + 1, "forward")
    else:             # overhead swing
        c.diag(cx + 5, sh_y, 1, -1, 3, torso)
        c.put(cx + 7, sh_y - 3, "S")
        _weapon(c, weapon, cx + 8, sh_y - 4, "diag")
    c.outline()
    return c.grid()


def _weapon(c: Canvas, kind: str, x: int, y: int, direction: str) -> None:
    if kind == "paw":
        c.rect(x, y, 2, 2, "A")
        if direction == "forward":
            c.diag(x + 2, y, 1, -1, 3, "W")
        return
    if kind == "bow":
        for i in range(-4, 5):
            c.put(x + (2 if abs(i) < 3 else 0), y + i, "H")
        c.vline(x, y - 4, 9, "T")
        if direction == "forward":
            c.hline(x + 1, y, 6, "M")
            c.put(x + 7, y, "W")
        return
    if kind == "blaster":
        c.rect(x, y, 4, 2, "M")
        c.put(x + 4, y, "W")
        if direction == "forward":
            c.hline(x + 5, y, 4, "W")
        return
    length = 7 if kind in ("staff", "broom") else 6
    code = "H" if kind in ("staff", "broom") else "M"
    if direction == "down":
        c.vline(x, y, length, code)
    elif direction == "up":
        c.vline(x, y - length + 1, length, code)
    elif direction == "forward":
        c.hline(x, y, length, code)
    else:
        c.diag(x, y, 1, -1, length, code)
    tip = {"down": (x, y + length - 1), "up": (x, y - length + 1),
           "forward": (x + length - 1, y), "diag": (x + length - 1, y - length + 1)}[direction]
    if kind == "staff":
        c.rect(tip[0] - 1, tip[1] - 1, 3, 3, "W")
    elif kind == "broom":
        c.rect(tip[0] - 1, tip[1], 3, 2, "A")
    else:
        c.put(tip[0], tip[1], "W")


_POSES: dict[str, list[dict]] = {
    "idle": [{"bob": 0, "arm": 0}, {"bob": 1, "arm": 0}, {"bob": 0, "arm": 0}, {"bob": -0, "arm": 0, "squash": 1}],
    "walk": [{"leg": 1, "arm": 0}, {"leg": 0, "bob": 1, "arm": 0}, {"leg": -1, "arm": 0},
             {"leg": 0, "bob": 1, "arm": 0}, {"leg": 1, "arm": 0}, {"leg": 0, "bob": 1, "arm": 0}],
    "run": [{"leg": 1, "arm": 1, "lean": 1}, {"leg": 0, "bob": -1, "arm": 0, "lean": 1},
            {"leg": -1, "arm": 1, "lean": 1}, {"leg": 0, "bob": -1, "arm": 0, "lean": 1},
            {"leg": 1, "arm": 1, "lean": 1}, {"leg": 0, "bob": -1, "arm": 0, "lean": 1}],
    "attack": [{"arm": 0, "squash": 1}, {"arm": 3}, {"arm": 2, "lean": 1}, {"arm": 2, "lean": 1}, {"arm": 0}],
    "jump": [{"squash": 2, "arm": 0}, {"bob": -3, "arm": 1, "air": True}, {"bob": -5, "arm": 1, "air": True},
             {"bob": -3, "arm": 0, "air": True}, {"squash": 1, "arm": 0}],
    "hurt": [{"lean": -1, "arm": 1}, {"lean": -1, "squash": 1, "arm": 0}, {"arm": 0}],
}


def mirror(grid: list[str]) -> list[str]:
    return [row[::-1] for row in grid]


def _back_view(grid: list[str]) -> list[str]:
    """North view: face details become hair or shell, emblem hides."""
    return [row.replace("E", "H").replace("W", "A") for row in grid]


def generate(brief: Brief) -> dict[str, dict[str, list[list[str]]]]:
    """Return {direction: {action: [frame grids]}} for all four directions."""
    brief.validate()
    east = {action: [_draw(brief, pose) for pose in _POSES[action]] for action in ACTIONS}
    return {
        "east": east,
        "west": {a: [mirror(f) for f in frames] for a, frames in east.items()},
        "south": east,
        "north": {a: [_back_view(f) for f in frames] for a, frames in east.items()},
    }


@dataclass
class Report:
    ok: bool
    problems: list[str] = field(default_factory=list)
    frames: int = 0
    filled: int = 0


def validate(sprites: dict[str, dict[str, list[list[str]]]], palette: str) -> Report:
    problems: list[str] = []
    frames = filled = 0
    codes = set(PALETTES[palette]) | {"."}
    for direction in DIRECTIONS:
        if direction not in sprites:
            problems.append(f"missing direction {direction}")
            continue
        for action in ACTIONS:
            seq = sprites[direction].get(action, [])
            if len(seq) != FRAME_COUNTS[action]:
                problems.append(f"{direction} {action} has {len(seq)} frames, want {FRAME_COUNTS[action]}")
            for i, grid in enumerate(seq):
                frames += 1
                if len(grid) != HEIGHT or any(len(r) != WIDTH for r in grid):
                    problems.append(f"{direction} {action} frame {i} is not {WIDTH} by {HEIGHT}")
                    continue
                bad = {ch for row in grid for ch in row} - codes
                if bad:
                    problems.append(f"{direction} {action} frame {i} uses unknown codes {sorted(bad)}")
                count = sum(ch != "." for row in grid for ch in row)
                filled += count
                if count < 80:
                    problems.append(f"{direction} {action} frame {i} looks empty ({count} pixels)")
                if action in ("idle", "walk") and all(ch == "." for ch in grid[HEIGHT - 2]):
                    problems.append(f"{direction} {action} frame {i} floats above the ground row")
            if action in LOOPING and len(seq) >= 3:
                def frame_diff(fa, fb):
                    return sum(a != b for ra, rb in zip(fa, fb) for a, b in zip(ra, rb))
                steps = [frame_diff(seq[i], seq[i + 1]) for i in range(len(seq) - 1)]
                wrap = frame_diff(seq[-1], seq[0])
                if wrap > max(steps) * 1.6 + 20:
                    problems.append(
                        f"{direction} {action} loop jump {wrap} pixels dwarfs normal step {max(steps)}")
    return Report(ok=not problems, problems=problems, frames=frames, filled=filled)

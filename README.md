# SpriteSmith

By Aryanmouli Cherupalli.

One sentence in. A whole pixel character out, with every action, a sprite sheet for your engine, a tile map to walk, and a playable page you can open in any browser. No image model, no API key, no network, no packages to install. Pure Python standard library, and every result is deterministic, so the same sentence always forges the same hero.

## What you get

- Eight archetypes: knight, mage, robot, fox, astronaut, witch, ranger and slime, each with its own silhouette and weapon.
- Six palettes: ember, tide, grove, violet, sand and frost. The sentence picks one from its color words, or you choose.
- Six actions per character: idle, walk, run, attack, jump and hurt, drawn as real pose changes with bob, stride, lean, squash and weapon arcs.
- Four directions: east, west mirrored, south, and a north back view with the face hidden.
- Accessories the sentence can ask for: scarf, cape, crown, goggles, hat, ribbon and mask.
- Exports for real engines: a PNG sprite sheet per direction, an SVG sheet, an atlas JSON with frame rectangles, durations and loop flags, and the raw frames JSON for your own pipeline.
- A seeded tile map with trees, a pond, houses, coins, a spawn and a goal, with a carved path that is always walkable, proven by a reachability check.
- One self contained playable HTML game: walk with arrow keys or WASD, attack with Space, collect coins, dodge the patrolling slime, reach the flag.
- A validator that checks frame counts, frame size, palette codes, ground contact and loop smoothness before anything is exported.
- An agent skill file so a coding agent can drive the whole flow from one request.

## Quick start

```bash
python3 -m spritesmith demo --out demo
python3 -m spritesmith brief "a fox ranger named Wren with a green scarf"
python3 -m spritesmith forge "a violet witch named Mira" --out mira
python3 -m spritesmith game "a frost astronaut named Nova" --out nova.html
python3 -m spritesmith validate "a sand knight named Bram"
python3 -m spritesmith map --seed 42 --out map.json
python3 -m spritesmith catalog
```

Open `demo/game.html` in a browser and play. The demo forges Wren the fox ranger, validates all 116 frames, writes the full bundle and builds the game page in one command.

## How it works

The sentence is parsed for archetype, palette, accessory, name and a stable seed. The character is drawn procedurally on a 24 by 28 pixel canvas where every pixel is a palette code, so recoloring, hurt flashes and back views are code swaps, not redraws. Poses are small parameter sets covering bob, leg phase, arm state, lean, squash and air time, and each action is a short sequence of poses. An outline pass finishes every frame. The PNG writer is hand rolled on zlib and struct, which is why the tool needs nothing installed. The map generator scatters obstacles, then carves a guaranteed path and proves spawn can reach goal with a flood fill before the map ships.

## Using it as a library

```python
from spritesmith import parse_brief, generate, validate, bundle, game_html
from pathlib import Path

brief = parse_brief("a tide robot named Bolt with goggles")
sprites = generate(brief)
report = validate(sprites, brief.palette)
manifest = bundle(brief, sprites, Path("bolt"))
Path("bolt.html").write_text(game_html(brief, sprites))
```

## Tests

```bash
python3 -m unittest discover -s tests
```

24 tests cover brief parsing, every archetype and palette validating clean, frame counts and sizes, mirroring, back views, action differences, sheet and atlas shape, the PNG writer, map reachability across twenty seeds, the full bundle, the self contained game page and the command line.

## Layout

- `spritesmith/core.py` brief parsing, procedural drawing, poses and validation.
- `spritesmith/export.py` PNG and SVG sheets, atlas, tile maps and the bundle writer.
- `spritesmith/game.py` the playable single file page.
- `spritesmith/cli.py` the command line.
- `skills/spritesmith/SKILL.md` the agent skill.
- `examples/briefs.txt` sample sentences to try.

## License

MIT. Copyright (c) Aryanmouli Cherupalli. See the LICENSE file.

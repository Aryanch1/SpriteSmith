---
name: spritesmith
description: Turn one sentence into game ready pixel character art, sprite sheets with an atlas, a seeded tile map and a playable browser page. Use when a user wants a 2D character, sprite set, game map or tiny playable game from a description, with no image model or API key.
---

# SpriteSmith

By Aryanmouli Cherupalli.

## Workflow

1. Take the user sentence as the brief. Confirm the parsed archetype, palette, name and accessory with `python3 -m spritesmith brief "<sentence>"` when the sentence is ambiguous.
2. Forge the bundle with `python3 -m spritesmith forge "<sentence>" --out <folder>`. This validates every frame first and refuses to export a broken set.
3. Build the playable page with `python3 -m spritesmith game "<sentence>" --out game.html` and give the user that file to open.
4. Report the hero name, archetype, palette, the files written, and that validation passed. Name the atlas JSON for engine import and the PNG sheet per direction.

## Rules

- Never hand edit generated frames to fix a validation failure. Change the brief or the pose data and forge again.
- The same sentence always produces the same hero. To vary a character, change the color word, the accessory or pass a different seed.
- Everything runs offline on the Python standard library. Do not add packages, image models or network calls.
- For a map only request, use `python3 -m spritesmith map --seed <n>` and report whether the goal is reachable.

"""SpriteSmith command line: brief in, game ready art out."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core import ARCHETYPES, PALETTES, Brief, generate, parse_brief, validate
from .export import bundle, make_map, reachable
from .game import game_html


def _brief(args) -> Brief:
    brief = parse_brief(args.brief, name=args.name or "") if getattr(args, "brief", "") else Brief()
    if getattr(args, "archetype", ""):
        brief.archetype = args.archetype
    if getattr(args, "palette", ""):
        brief.palette = args.palette
    if getattr(args, "seed", None) is not None:
        brief.seed = args.seed
    if getattr(args, "name", ""):
        brief.name = args.name
    brief.validate()
    return brief


def _add_brief(p: argparse.ArgumentParser) -> None:
    p.add_argument("brief", nargs="?", default="", help="one sentence describing the character")
    p.add_argument("--name", default="")
    p.add_argument("--archetype", choices=ARCHETYPES, default="")
    p.add_argument("--palette", choices=tuple(PALETTES), default="")
    p.add_argument("--seed", type=int, default=None)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="spritesmith",
        description="Turn one sentence into pixel character art, sheets, a map and a playable page.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("brief", help="show how a sentence is understood")
    _add_brief(p)
    p = sub.add_parser("forge", help="write the full asset bundle")
    _add_brief(p)
    p.add_argument("--out", default="out")
    p.add_argument("--scale", type=int, default=4)
    p = sub.add_parser("game", help="write one playable HTML page")
    _add_brief(p)
    p.add_argument("--out", default="game.html")
    p = sub.add_parser("map", help="write a seeded tile map as JSON")
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--out", default="map.json")
    p = sub.add_parser("validate", help="check every frame of a character")
    _add_brief(p)
    sub.add_parser("catalog", help="list archetypes and palettes")
    p = sub.add_parser("demo", help="forge a sample hero, map and game")
    p.add_argument("--out", default="demo")

    args = parser.parse_args(argv)
    try:
        if args.command == "catalog":
            print(json.dumps({"archetypes": list(ARCHETYPES), "palettes": list(PALETTES)}, indent=2))
            return 0
        if args.command == "map":
            tile_map = make_map(args.seed)
            Path(args.out).write_text(json.dumps(tile_map, indent=2))
            print(f"map seed {args.seed}: {tile_map['width']} by {tile_map['height']}, "
                  f"{tile_map['coins']} coins, reachable {reachable(tile_map)} -> {args.out}")
            return 0
        if args.command == "demo":
            brief = parse_brief("a fox ranger named Wren with a green scarf")
            sprites = generate(brief)
            report = validate(sprites, brief.palette)
            out = Path(args.out)
            manifest = bundle(brief, sprites, out)
            (out / "game.html").write_text(game_html(brief, sprites))
            print(f"demo hero {brief.name} ({brief.archetype}, {brief.palette}): "
                  f"{report.frames} frames valid {report.ok}, files {len(manifest['files']) + 1} -> {out}")
            return 0 if report.ok else 1

        brief = _brief(args)
        if args.command == "brief":
            print(json.dumps(vars(brief), indent=2))
            return 0
        sprites = generate(brief)
        report = validate(sprites, brief.palette)
        if args.command == "validate":
            print(f"{brief.name}: {report.frames} frames, {report.filled} filled pixels, ok {report.ok}")
            for problem in report.problems:
                print("problem:", problem)
            return 0 if report.ok else 1
        if not report.ok:
            print("validation failed:", "; ".join(report.problems), file=sys.stderr)
            return 1
        if args.command == "forge":
            manifest = bundle(brief, sprites, Path(args.out), scale=args.scale)
            print(f"forged {brief.name} ({brief.archetype}, {brief.palette}): "
                  f"{len(manifest['files'])} files, map reachable {manifest['mapReachable']} -> {args.out}")
            return 0
        if args.command == "game":
            Path(args.out).write_text(game_html(brief, sprites))
            print(f"playable page for {brief.name} -> {args.out}")
            return 0
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

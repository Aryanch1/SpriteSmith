"""SpriteSmith by Aryanmouli Cherupalli.

One sentence in, game ready pixel art out: characters with actions in
four directions, sprite sheets with an atlas, a seeded tile map and a
playable browser page. Standard library only, fully offline.
"""
from .core import (ACTIONS, ARCHETYPES, DIRECTIONS, PALETTES, Brief, Report,
                   generate, mirror, parse_brief, validate)
from .export import bundle, make_map, reachable, sheet_pixels, sheet_svg, write_png
from .game import game_html

__version__ = "1.0.0"
__all__ = ["ACTIONS", "ARCHETYPES", "DIRECTIONS", "PALETTES", "Brief", "Report",
           "bundle", "game_html", "generate", "make_map", "mirror", "parse_brief",
           "reachable", "sheet_pixels", "sheet_svg", "validate", "write_png"]

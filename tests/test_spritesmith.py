import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from spritesmith import (ARCHETYPES, PALETTES, Brief, bundle, game_html, generate,
                         make_map, mirror, parse_brief, reachable, sheet_pixels,
                         sheet_svg, validate, write_png)
from spritesmith.cli import main
from spritesmith.core import ACTIONS, DIRECTIONS, FRAME_COUNTS, HEIGHT, WIDTH


class BriefTests(unittest.TestCase):
    def test_fox_ranger_sentence(self):
        b = parse_brief("a fox ranger named Wren with a green scarf")
        self.assertEqual(b.archetype, "fox")
        self.assertEqual(b.name, "Wren")
        self.assertEqual(b.palette, "grove")
        self.assertEqual(b.accessory, "scarf")

    def test_robot_sentence(self):
        b = parse_brief("a blue robot with goggles")
        self.assertEqual((b.archetype, b.palette, b.accessory), ("robot", "tide", "goggles"))

    def test_default_is_knight(self):
        self.assertEqual(parse_brief("someone brave").archetype, "knight")

    def test_seed_is_stable(self):
        self.assertEqual(parse_brief("a violet witch").seed, parse_brief("a violet witch").seed)

    def test_bad_archetype_rejected(self):
        with self.assertRaises(ValueError):
            Brief(archetype="dragon").validate()

    def test_bad_palette_rejected(self):
        with self.assertRaises(ValueError):
            Brief(palette="neon").validate()


class SpriteTests(unittest.TestCase):
    def test_every_archetype_validates(self):
        for arch in ARCHETYPES:
            brief = Brief(name="Test", archetype=arch, palette="ember")
            report = validate(generate(brief), "ember")
            self.assertTrue(report.ok, f"{arch}: {report.problems}")

    def test_every_palette_validates(self):
        for palette in PALETTES:
            brief = Brief(name="Test", archetype="mage", palette=palette)
            self.assertTrue(validate(generate(brief), palette).ok)

    def test_frame_counts_and_size(self):
        sprites = generate(Brief())
        for direction in DIRECTIONS:
            for action in ACTIONS:
                frames = sprites[direction][action]
                self.assertEqual(len(frames), FRAME_COUNTS[action])
                for grid in frames:
                    self.assertEqual(len(grid), HEIGHT)
                    self.assertTrue(all(len(r) == WIDTH for r in grid))

    def test_west_is_mirror_of_east(self):
        sprites = generate(Brief(archetype="ranger"))
        self.assertEqual(sprites["west"]["idle"][0], mirror(sprites["east"]["idle"][0]))

    def test_north_hides_eyes(self):
        sprites = generate(Brief(archetype="ranger"))
        self.assertNotIn("E", "".join(sprites["north"]["idle"][0]))

    def test_actions_actually_differ(self):
        sprites = generate(Brief())
        idle = sprites["east"]["idle"][0]
        attack = sprites["east"]["attack"][2]
        self.assertNotEqual(idle, attack)

    def test_walk_frames_move(self):
        frames = generate(Brief())["east"]["walk"]
        self.assertGreater(len({tuple(f) for f in frames}), 2)

    def test_validation_catches_damage(self):
        sprites = generate(Brief())
        sprites["east"]["idle"][0] = ["." * WIDTH] * HEIGHT
        report = validate(sprites, "ember")
        self.assertFalse(report.ok)
        self.assertTrue(any("empty" in p or "floats" in p for p in report.problems))


class ExportTests(unittest.TestCase):
    def test_sheet_dimensions_and_atlas(self):
        sprites = generate(Brief())
        pixels, atlas = sheet_pixels(sprites, "ember", "east", scale=2)
        self.assertEqual(len(pixels), len(ACTIONS) * HEIGHT * 2)
        self.assertEqual(len(pixels[0]), max(FRAME_COUNTS.values()) * WIDTH * 2)
        self.assertTrue(atlas["actions"]["walk"]["loop"])
        self.assertFalse(atlas["actions"]["attack"]["loop"])
        self.assertEqual(len(atlas["actions"]["idle"]["frames"]), FRAME_COUNTS["idle"])

    def test_png_signature_and_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "x.png"
            write_png(path, [[(255, 0, 0, 255)] * 3, [(0, 255, 0, 128)] * 3])
            data = path.read_bytes()
            self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
            width, height = struct.unpack(">II", data[16:24])
            self.assertEqual((width, height), (3, 2))

    def test_svg_sheet(self):
        svg = sheet_svg(generate(Brief()), "tide")
        self.assertIn("<svg", svg)
        self.assertIn(PALETTES["tide"]["C"], svg)

    def test_map_reachable_for_many_seeds(self):
        for seed in range(20):
            tile_map = make_map(seed)
            self.assertTrue(reachable(tile_map), f"seed {seed}")
            self.assertEqual(tile_map["coins"], 8)

    def test_map_is_seeded(self):
        self.assertEqual(make_map(5)["rows"], make_map(5)["rows"])
        self.assertNotEqual(make_map(5)["rows"], make_map(6)["rows"])

    def test_bundle_writes_everything(self):
        brief = parse_brief("a frost astronaut named Nova")
        with tempfile.TemporaryDirectory() as tmp:
            manifest = bundle(brief, generate(brief), Path(tmp))
            self.assertTrue(manifest["mapReachable"])
            for name in manifest["files"]:
                self.assertTrue((Path(tmp) / name).exists(), name)
            atlas = json.loads((Path(tmp) / "atlas.json").read_text())
            self.assertEqual(atlas["archetype"], "astronaut")
            self.assertIn("attack", atlas["actions"])


class GameAndCliTests(unittest.TestCase):
    def test_game_page_is_self_contained(self):
        brief = parse_brief("a violet witch named Mira")
        html = game_html(brief)
        self.assertIn("Mira and the Coin Trail", html)
        self.assertIn("requestAnimationFrame", html)
        self.assertNotIn("http://", html)
        self.assertNotIn("https://", html)

    def test_cli_demo(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(main(["demo", "--out", tmp]), 0)
            self.assertTrue((Path(tmp) / "game.html").exists())
            self.assertTrue((Path(tmp) / "manifest.json").exists())

    def test_cli_forge_and_validate(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(main(["forge", "a sand knight named Bram", "--out", tmp]), 0)
            self.assertTrue((Path(tmp) / "bram_east.png").exists())
        self.assertEqual(main(["validate", "a green slime"]), 0)

    def test_cli_catalog_and_brief(self):
        self.assertEqual(main(["catalog"]), 0)
        self.assertEqual(main(["brief", "a red mage"]), 0)


if __name__ == "__main__":
    unittest.main()

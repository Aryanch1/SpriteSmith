"""SpriteSmith playable page: one self contained HTML file, no network.

The hero frames, the slime frames and the tile map are embedded as data.
Arrow keys or WASD walk, Space attacks, coins score, the goal flag wins.
"""
from __future__ import annotations

import json

from .core import PALETTES, Brief, generate
from .export import make_map

_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>__TITLE__</title>
<style>
body{margin:0;background:#141a22;color:#eef2f6;font-family:system-ui,sans-serif;
display:flex;flex-direction:column;align-items:center;gap:10px;padding:18px}
canvas{image-rendering:pixelated;border:3px solid #2c3a4c;border-radius:10px;background:#79a85b}
.hud{display:flex;gap:18px;font-weight:600}
p{margin:0;color:#b9c6d4}
</style></head><body>
<h1>__TITLE__</h1>
<div class="hud"><span id="coins">Coins 0</span><span id="state">Find the flag</span></div>
<canvas id="game" width="896" height="576"></canvas>
<p>Arrow keys or WASD to walk. Space to attack. Collect coins, reach the flag.</p>
<script>
const DATA = __DATA__;
const TILE = 32, cv = document.getElementById('game'), ctx = cv.getContext('2d');
const tileColors = {'.':'#79a85b','T':'#2e5d33','~':'#3a7bd5','#':'#cbb98a','H':'#9a5a3a',
'F':'#8fbf6a','R':'#8a8f96','C':'#79a85b','S':'#cbb98a','X':'#cbb98a'};
let px = DATA.map.spawn[0], py = DATA.map.spawn[1], dir = 'east', action = 'idle';
let frame = 0, tick = 0, coins = 0, won = false, attacking = 0;
const taken = new Set();
let slime = {x: DATA.map.width - 4, y: DATA.map.height - 3, dir: -1, t: 0};
const keys = {};
addEventListener('keydown', e => { keys[e.key.toLowerCase()] = true;
  if (e.key === ' ') { attacking = 18; e.preventDefault(); }});
addEventListener('keyup', e => { keys[e.key.toLowerCase()] = false; });
function solid(x, y) {
  if (x < 0 || y < 0 || x >= DATA.map.width || y >= DATA.map.height) return true;
  return DATA.map.solid.includes(DATA.map.rows[y][x]);
}
function drawSprite(sprites, palette, direction, act, f, x, y, scale) {
  const grid = sprites[direction][act][f % sprites[direction][act].length];
  grid.forEach((row, gy) => { [...row].forEach((code, gx) => {
    if (code !== '.') { ctx.fillStyle = palette[code];
      ctx.fillRect(x + gx * scale, y + gy * scale, scale, scale); } }); });
}
function step() {
  tick++;
  let dx = 0, dy = 0;
  if (keys['arrowleft'] || keys['a']) { dx = -1; dir = 'west'; }
  if (keys['arrowright'] || keys['d']) { dx = 1; dir = 'east'; }
  if (keys['arrowup'] || keys['w']) { dy = -1; dir = 'north'; }
  if (keys['arrowdown'] || keys['s']) { dy = 1; dir = 'south'; }
  if ((dx || dy) && tick % 9 === 0 && !won) {
    if (!solid(px + dx, py + dy)) { px += dx; py += dy; }
    const key = px + ',' + py;
    if (DATA.map.rows[py][px] === 'C' && !taken.has(key)) {
      taken.add(key); coins++;
      document.getElementById('coins').textContent = 'Coins ' + coins; }
    if (DATA.map.rows[py][px] === 'X') { won = true;
      document.getElementById('state').textContent = 'You reached the flag with ' + coins + ' coins'; }
  }
  if (tick % 28 === 0) { const nx = slime.x + slime.dir;
    if (solid(nx, slime.y)) slime.dir *= -1; else slime.x = nx; }
  if (attacking > 0) attacking--;
  action = attacking > 0 ? 'attack' : ((dx || dy) ? 'walk' : 'idle');
  if (tick % 8 === 0) frame++;
  ctx.clearRect(0, 0, cv.width, cv.height);
  DATA.map.rows.forEach((row, y) => { [...row].forEach((tile, x) => {
    ctx.fillStyle = tileColors[tile] || '#79a85b';
    ctx.fillRect(x * TILE, y * TILE, TILE, TILE);
    if (tile === 'T') { ctx.fillStyle = '#1e4224';
      ctx.beginPath(); ctx.arc(x * TILE + 16, y * TILE + 14, 11, 0, 7); ctx.fill(); }
    if (tile === 'H') { ctx.fillStyle = '#6e3a22';
      ctx.fillRect(x * TILE + 4, y * TILE + 6, 24, 10); }
    if (tile === 'C' && !taken.has(x + ',' + y)) { ctx.fillStyle = '#f0c832';
      ctx.beginPath(); ctx.arc(x * TILE + 16, y * TILE + 16, 7, 0, 7); ctx.fill(); }
    if (tile === 'X') { ctx.fillStyle = '#e83a3a';
      ctx.fillRect(x * TILE + 14, y * TILE + 4, 3, 24);
      ctx.beginPath(); ctx.moveTo(x * TILE + 17, y * TILE + 4);
      ctx.lineTo(x * TILE + 29, y * TILE + 10); ctx.lineTo(x * TILE + 17, y * TILE + 16);
      ctx.fill(); }
  }); });
  drawSprite(DATA.slime, DATA.slimePalette, 'east', 'idle', frame,
             slime.x * TILE - 8, slime.y * TILE - 10, 2);
  drawSprite(DATA.hero, DATA.palette, dir, action, frame,
             px * TILE - 8, py * TILE - 22, 2);
  requestAnimationFrame(step);
}
step();
</script></body></html>
"""


def game_html(brief: Brief, sprites: dict | None = None) -> str:
    sprites = sprites or generate(brief)
    slime_brief = Brief(name="Slime", archetype="slime", palette="grove", seed=brief.seed + 1)
    data = {
        "hero": sprites,
        "palette": PALETTES[brief.palette],
        "slime": generate(slime_brief),
        "slimePalette": PALETTES["grove"],
        "map": make_map(brief.seed, theme=brief.palette),
    }
    title = f"{brief.name} and the Coin Trail"
    return _PAGE.replace("__TITLE__", title).replace("__DATA__", json.dumps(data))

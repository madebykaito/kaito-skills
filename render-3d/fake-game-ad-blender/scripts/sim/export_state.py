import os as _os
BL = _os.environ.get('FGA_WORK', _os.getcwd()).replace(chr(92), '/')  # working folder (was a hard-coded sandbox path)
import json, os, time
from playwright.sync_api import sync_playwright
os.makedirs(BL + '/state', exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
    pg = b.new_page(viewport={'width': 180, 'height': 320})
    pg.on('pageerror', lambda e: print('PAGEERROR', str(e)[:400], flush=True))
    pg.goto('http://localhost:8765/index.html?w=180&h=320'); pg.wait_for_function('window.ready===true', timeout=180000)
    open(BL + '/state/world.json', 'w').write(pg.evaluate('window.worldInfo()'))
    t0 = time.time()
    for f in range(810):
        open(f'{BL}/state/f{f:04d}.json', 'w').write(pg.evaluate('window.nextState()'))
    open(BL + '/state/events.json', 'w').write(pg.evaluate('window.getEvents()'))
    print('done', time.time() - t0)

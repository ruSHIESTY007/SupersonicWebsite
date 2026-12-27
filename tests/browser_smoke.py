"""Optional browser smoke test. Start the server first (python app.py), and install
Playwright + Chromium once: pip install playwright && python -m playwright install chromium.
Usage: python tests/browser_smoke.py [screenshot_dir]"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else '/tmp')
URL = 'http://127.0.0.1:5000'


def svg_point(page, svg, world):
    """Screen position of a world (x/c, y/c) point inside a flow SVG."""
    return page.locator(svg).evaluate('''(svg, [x, y]) => {
      const p = new DOMPoint(240 + x * 500, 310 - y * 500).matrixTransform(svg.getScreenCTM());
      return [p.x, p.y];
    }''', world)


with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=['--no-sandbox'])
    page = browser.new_page(viewport={'width': 1440, 'height': 1000})
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(URL)
    page.evaluate('localStorage.clear()')
    page.reload()

    # ── Parametric tab ──
    par = '#tab-parametric'
    status = f"document.querySelector('{par} .status').textContent"
    page.wait_for_function(f"{status}.startsWith('Solution complete')")
    assert page.locator(f'{par} [data-out=states] tr').count() == 4
    assert page.locator(f'{par} [data-out=cl]').inner_text() == '0.1235'
    # Hover the midpoint of panel AB (first two corners of the drawn body) -> probe appears
    mid = page.locator(f'{par} .flow-svg').evaluate('''svg => {
      const pts = svg.querySelector('polygon.body').getAttribute('points').split(' ').map(p => p.split(',').map(Number));
      const p = new DOMPoint((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2).matrixTransform(svg.getScreenCTM());
      return [p.x, p.y];
    }''')
    page.mouse.move(*mid)
    assert page.locator(f'{par} .probe').is_visible()
    assert 'AB / upper' in page.locator(f'{par} .probe').inner_text()
    page.locator('#alpha').fill('-8')                       # live re-solve, no button press
    page.wait_for_function(f"Number(document.querySelector('{par} [data-out=cl]').textContent) < 0")
    page.locator('#alpha').fill('3')
    page.locator(f'{par} .stepper button[data-dir="1"]').first.click()   # Mach 2 -> 2.10
    assert page.locator('#mach').input_value() == '2.10'
    page.wait_for_function(f"document.querySelector('{par} [data-out=case]').textContent.startsWith('M 2.10')")
    fill = page.locator(f'{par} .slider').first.evaluate("e => e.style.getPropertyValue('--fill')")
    assert fill.endswith('%') and abs(float(fill[:-1]) - 1.09 / 8.99 * 100) < 1e-6, fill
    page.locator('#mach').fill('2')
    page.wait_for_function(f"document.querySelector('{par} [data-out=cl]').textContent === '0.1235'")
    # Temperature holds the airspeed: it moves the Mach dial, and the new Mach is solved
    page.locator('#temperature').fill('350')
    assert page.locator('#mach').input_value() == '1.830'
    page.wait_for_function(f"document.querySelector('{par} [data-out=cl]').textContent === '0.1400'")
    page.locator('#temperature').fill('293.15')
    assert page.locator('#mach').input_value() == '2.000'
    # The slider stops where Mach would leave its dial: too hot from Mach 1.5, too cold from Mach 7
    for mach, key, kelvin, stop in (('1.5', 'End', '646.59', '1.010'), ('7', 'Home', '143.65', '10.000')):
        page.locator('#mach').fill(mach)
        page.locator(f'{par} [aria-label="Static temperature slider"]').press(key)
        assert page.locator('#temperature').input_value() == kelvin
        assert page.locator('#mach').input_value() == stop
        page.locator('#temperature').fill('293.15')
    # Amber: reachable, but the shock has detached, so the old results must not linger
    page.locator('#mach').fill('2')
    page.wait_for_function(f"document.querySelector('{par} [data-out=cl]').textContent === '0.1235'")
    assert 'Amber: no solution above 598 K (Mach 1.40)' in page.locator('#temperature-note').inner_text()
    page.locator('#temperature').fill('700')
    page.wait_for_function(f"document.querySelector('{par} [data-out=cl]').textContent === '—'")
    assert page.locator(f'{par} [data-out=states] tr').count() == 0
    page.locator('#temperature').fill('293.15')
    page.wait_for_function(f"document.querySelector('{par} [data-out=cl]').textContent === '0.1235'")
    page.locator(f'{par} [data-toggle=waves]').uncheck(force=True)
    assert page.locator(f'{par} .flow-svg polygon').count() == 1
    page.locator(f'{par} [data-toggle=waves]').check(force=True)
    page.screenshot(path=str(OUT / 'machlab-parametric.png'), full_page=True)

    # ── Draw tab: preset diamond loads and solves ──
    page.get_by_role('tab', name='Draw shape').click()
    drw = '#tab-draw'
    assert page.locator(par).is_hidden() and page.locator(drw).is_visible()
    page.wait_for_function(f"document.querySelector('{drw} [data-out=cl]').textContent !== '—'")
    assert page.locator(f'{drw} .validity').get_attribute('data-state') == 'good'

    # Pitch 3° on the drawn diamond = same coefficients as the parametric case
    page.locator('#draw-pitch').fill('3')
    page.wait_for_function(f"document.querySelector('{drw} [data-out=incidence]').textContent === '3.00°'")
    assert page.locator(f'{drw} [data-out=cl]').inner_text() == '0.1235'

    # Same temperature-Mach link as the parametric tab
    page.locator('#draw-temperature').fill('350')
    assert page.locator('#draw-mach').input_value() == '1.830'
    page.wait_for_function(f"document.querySelector('{drw} [data-out=cl]').textContent === '0.1400'")
    page.locator('#draw-temperature').fill('293.15')

    # Draw a hexagon-ish convex shape by clicking, close it by clicking the first corner
    page.locator('#draw-pitch').fill('0')
    page.locator(f'{drw} [data-action=clear]').click()
    assert page.locator(f'{drw} .validity').get_attribute('data-state') == 'idle'
    corners = [[0, 0], [.3, .075], [.75, .075], [1, 0], [.5, -.1]]
    for c in corners:
        page.mouse.click(*svg_point(page, f'{drw} .flow-svg', c))
    page.mouse.click(*svg_point(page, f'{drw} .flow-svg', corners[0]))
    page.wait_for_function(f"document.querySelector('{drw} [data-out=states]').children.length === 5")
    assert page.locator(f'{drw} .validity').get_attribute('data-state') == 'good'

    # Drag a corner inward -> concave -> flagged and results cleared; undo restores
    page.mouse.move(*svg_point(page, f'{drw} .flow-svg', [.5, -.1]))
    page.mouse.down()
    page.mouse.move(*svg_point(page, f'{drw} .flow-svg', [.5, .05]), steps=6)
    page.mouse.up()
    assert page.locator(f'{drw} .validity').get_attribute('data-state') == 'bad'
    assert 'Concave' in page.locator(f'{drw} .validity').inner_text()
    assert page.locator(f'{drw} [data-out=cl]').inner_text() == '—'
    page.screenshot(path=str(OUT / 'machlab-draw-concave.png'), full_page=True)
    page.locator(f'{drw} [data-action=undo]').click()
    page.wait_for_function(f"document.querySelector('{drw} [data-out=cl]').textContent !== '—'")

    # Server-side rejection (blunt nose) is shown as a status message
    page.locator(f'{drw} [data-action=clear]').click()
    for c in ([0, 0], [0, .1], [1, 0]):
        page.mouse.click(*svg_point(page, f'{drw} .flow-svg', c))
    page.keyboard.press('Enter')
    page.wait_for_function(f"document.querySelector('{drw} .status').textContent.includes('perpendicular')")

    page.locator(f'{drw} [data-preset=wedge]').click()
    page.wait_for_function(f"document.querySelector('{drw} [data-out=states]').children.length === 3")
    page.locator(f'{drw} [data-preset=diamond]').click()
    page.locator('#draw-pitch').fill('4')
    page.wait_for_function(f"document.querySelector('{drw} [data-out=incidence]').textContent === '4.00°'")
    page.screenshot(path=str(OUT / 'machlab-draw.png'), full_page=True)

    # Tab choice persists across reloads
    page.reload()
    page.wait_for_selector(f'{drw}:not([hidden])')

    page.set_viewport_size({'width': 390, 'height': 844})
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.screenshot(path=str(OUT / 'machlab-mobile.png'), full_page=True)
    assert not errors, errors
    browser.close()
    print('Browser smoke passed: parametric live solve, stepper, slider fill, temperature-Mach link, red and amber limits, wave toggle; '
          'draw presets, click-to-draw, drag, concave flag, undo, server rejection, pitch; '
          'tab persistence; mobile layout; no JS errors.')

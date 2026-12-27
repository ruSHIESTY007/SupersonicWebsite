"""Optional browser smoke test. Start the server first (python app.py), and install
Playwright + Chromium once: pip install playwright && python -m playwright install chromium.
Usage: python tests/browser_smoke.py [screenshot_dir]"""
import math
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else '/tmp')
URL = os.environ.get('MACHLAB_URL', 'http://127.0.0.1:5000')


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
    page.get_by_role('tab', name='Interactive').click()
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
    finish = page.locator(f'{drw} [data-action=close]')
    assert page.locator(f'{drw} [data-action=clear]').is_disabled()
    for i, c in enumerate(corners):
        assert finish.is_enabled() == (i >= 3), 'Finish shape needs three corners'
        page.mouse.click(*svg_point(page, f'{drw} .flow-svg', c))
    finish.click()
    assert finish.is_disabled() and page.locator(f'{drw} .validity').get_attribute('data-state') == 'good'
    page.locator(f'{drw} [data-action=undo]').press('Enter')     # reopens the outline, once
    assert finish.is_enabled()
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

    # ── Editing a closed shape ──
    svg = f'{drw} .flow-svg'
    pill = lambda: page.locator(f'{drw} .validity').inner_text()
    handles = lambda: page.locator(f'{drw} .handle').evaluate_all(
        "els => els.map(e => [(e.getAttribute('cx') - 240) / 500, (310 - e.getAttribute('cy')) / 500])")
    undo = page.locator(f'{drw} [data-action=undo]')
    selected = page.locator(f'{drw} .handle.selected')

    def same(a, b):
        return len(a) == len(b) and all(abs(p - q) < 1e-9 for m, n in zip(a, b) for p, q in zip(m, n))

    def drag(start, end, offset=(0, 0)):
        (x0, y0), (x1, y1) = svg_point(page, svg, start), svg_point(page, svg, end)
        page.mouse.move(x0 + offset[0], y0 + offset[1])
        page.mouse.down()
        page.mouse.move(x1 + offset[0], y1 + offset[1], steps=8)
        page.mouse.up()

    def preset(name):
        page.locator(f'{drw} [data-preset={name}]').click()
        return handles()

    # Clicking (or jittering on) a corner selects it without moving it or using an undo step
    hexagon, diamond = preset('hexagon'), preset('diamond')
    x, y = svg_point(page, svg, diamond[1])
    page.mouse.move(x, y); page.mouse.down(); page.mouse.move(x + 2, y + 1); page.mouse.up()
    assert selected.count() == 1 and same(handles(), diamond)
    page.mouse.dblclick(x, y)                               # double-click no longer removes
    assert same(handles(), diamond)
    undo.click()
    assert same(handles(), hexagon), 'selecting a corner used an undo step'

    # Moving: grabbing well off-center works, doesn't jump, and is one undo step
    diamond = preset('diamond')
    drag([.5, diamond[1][1]], [.5, -.1], offset=(12, 8))
    assert same([handles()[1]], [[.5, -.1]]), handles()
    undo.click()
    assert same(handles(), diamond)

    # Near a corner a press always moves it; the middle of an edge adds one
    corner, end = svg_point(page, svg, diamond[0]), svg_point(page, svg, diamond[1])
    length = ((end[0] - corner[0]) ** 2 + (end[1] - corner[1]) ** 2) ** .5
    along = lambda px: [corner[i] + (end[i] - corner[i]) * px / length for i in (0, 1)]
    page.mouse.move(*along(15))
    assert page.locator(svg).evaluate('e => e.style.cursor') == 'grab'
    page.mouse.click(*along(15))
    assert same(handles(), diamond)
    page.mouse.move(*along(length / 2))
    assert page.locator(svg).evaluate('e => e.style.cursor') == 'copy'
    assert page.locator(f'{drw} .add-hint').count() == 1

    # Adding by click: sits on the edge despite snap, stays convex, is selected, one undo step
    page.mouse.click(*along(length / 2))
    assert len(handles()) == 5 and 'Convex shape · 5 corners' in pill(), pill()
    assert selected.count() == 1
    page.wait_for_function(f"document.querySelector('{drw} .status').textContent.startsWith('Solution updated')")
    page.keyboard.press('Delete')                           # removes the corner just added
    assert same(handles(), diamond)
    undo.click(); undo.click()
    assert same(handles(), diamond)
    # Adding and placing in one motion is also a single step
    drag([.25, diamond[1][1] / 2], [.25, -.05])
    assert len(handles()) == 5 and same([handles()[1]], [[.25, -.05]]) and 'Convex' in pill(), handles()
    undo.click()
    assert same(handles(), diamond)

    # Removing: Delete and Backspace, never while typing in a field, never below 3 corners
    hexagon = preset('hexagon')
    page.mouse.click(*svg_point(page, svg, hexagon[1]))
    page.locator('#draw-mach').focus()
    page.keyboard.press('Delete')
    assert len(handles()) == 6
    page.mouse.click(*svg_point(page, svg, hexagon[1]))
    page.keyboard.press('Delete')
    assert same(handles(), hexagon[:1] + hexagon[2:])
    page.keyboard.press('Delete')                           # nothing is selected now
    assert len(handles()) == 5
    undo.click()
    assert same(handles(), hexagon)
    for _ in range(5):
        page.mouse.click(*svg_point(page, svg, handles()[-1]))
        page.keyboard.press('Backspace')
    assert same(handles(), hexagon[:3])
    page.locator('#draw-mach').fill('2')

    # 40-corner limit, when drawing and when adding to an edge
    page.locator(f'{drw} [data-action=clear]').click()
    page.locator(f'{drw} [data-toggle=snap]').uncheck(force=True)
    for i in range(41):
        a = 2 * math.pi * i / 41
        page.mouse.click(*svg_point(page, svg, [.5 + .55 * math.cos(a), .5 * math.sin(a)]))
    assert len(handles()) == 40 and '40-corner limit' in pill(), pill()
    page.keyboard.press('Enter')
    assert '40 corners (maximum)' in pill(), pill()
    a, b = handles()[-1], handles()[0]                      # the widest gap
    page.mouse.click(*svg_point(page, svg, [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]))
    assert len(handles()) == 40
    page.locator(f'{drw} [data-toggle=snap]').check(force=True)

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
          'draw presets, click-to-draw, concave flag, moving, adding and removing corners, corner limit, undo, server rejection, pitch; '
          'tab persistence; mobile layout; no JS errors.')

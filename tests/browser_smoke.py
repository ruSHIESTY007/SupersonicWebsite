"""Optional browser smoke test: start app.py, install Playwright + Chromium first."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=['--no-sandbox'])
    page = browser.new_page(viewport={'width': 1440, 'height': 1000})
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto('http://127.0.0.1:5000')
    page.wait_for_function("document.querySelector('#status').textContent.startsWith('Solution complete')")
    assert page.locator('#states tr').count() == 4
    assert page.locator('#cl').inner_text() == '0.2456'
    point = page.locator('#flow').evaluate('''svg => {
      const p = new DOMPoint(365, 310 - 500 * (.25 * Math.tan(6*Math.PI/180)*Math.cos(-3*Math.PI/180) + .25*Math.sin(-3*Math.PI/180)));
      return p.matrixTransform(svg.getScreenCTM());
    }''')
    page.mouse.move(point['x'], point['y'])
    assert page.locator('#probe').is_visible()
    assert 'p/p∞' in page.locator('#probe').inner_text()
    page.locator('#alpha').fill('-8')
    page.locator('#solve').click()
    page.wait_for_function("document.querySelector('#status').textContent.startsWith('Solution complete')")
    assert float(page.locator('#cl').inner_text()) < 0
    page.locator('#show-waves').uncheck()
    assert page.locator('#flow polygon').count() == 1
    page.locator('#show-waves').check()
    page.screenshot(path='/tmp/machlab-desktop.png', full_page=True)
    page.set_viewport_size({'width':390,'height':844})
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.screenshot(path='/tmp/machlab-mobile.png', full_page=True)
    assert not errors, errors
    browser.close()
    print('Browser smoke passed: solve, pressure probe, negative incidence, wave toggle, mobile layout; no JS errors.')

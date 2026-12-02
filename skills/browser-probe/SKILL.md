---
name: browser-probe
description: Test, debug, or screenshot a local web app or HTML file in a real headless browser with Python Playwright. Use when asked to check that a UI works, reproduce a frontend bug, click through a flow, read browser console errors, or capture screenshots of a page.
---

# browser-probe

Drive the app in a headless browser and look before you act: probe the rendered page, then script against what is actually there.

Needs `pip install playwright && playwright install chromium`.

## 1. Get a URL

| Situation | Do this |
|---|---|
| Static `.html` file | Use `file:///abs/path/page.html`. Read the HTML for selectors if that is quicker. |
| Server already running | Use its URL. |
| Server not running | Wrap your script with `scripts/serve.py` (below). Do not leave servers running in the background. |

```bash
# one server
python scripts/serve.py --server "npm run dev" --port 5173 -- python check.py
# several (backend first)
python scripts/serve.py --server "cd api && python app.py" --port 3000 \
                        --server "cd web && npm run dev" --port 5173 -- python check.py
```

`serve.py` waits for each port, runs your command, returns its exit code, and stops every server (including child processes). If a server crashes or never opens its port, it stops and prints the server's output.

## 2. Probe before you write steps

Never guess selectors on a dynamic app. Run the probe first:

```bash
python scripts/probe.py http://localhost:5173 --out /tmp/probe.png
```

It loads the page, waits for it to settle, then prints the page title, visible buttons, links and form fields with a suggested selector for each, plus any console errors and failed requests. It also saves a full-page screenshot. Look at the screenshot when layout matters.

## 3. Script the check

Write a short script that uses only what the probe showed:

```python
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as p:
    browser = p.chromium.launch()            # headless by default
    page = browser.new_page()
    errors = []
    page.on("console", lambda m: m.type == "error" and errors.append(m.text))
    page.goto("http://localhost:5173")
    page.get_by_role("button", name="Sign in").click()
    page.get_by_label("Email").fill("a@b.co")
    page.get_by_role("button", name="Continue").click()
    expect(page.get_by_text("Welcome")).to_be_visible()   # auto-waits, fails loudly
    page.screenshot(path="/tmp/after.png", full_page=True)
    assert not errors, errors
    browser.close()
```

Rules:
- **Wait for something specific.** Use `expect(...)` or `locator.wait_for()` on the element you need. Use `wait_for_load_state("networkidle")` only when there is no such element. Use fixed `wait_for_timeout` sleeps only as a last resort.
- **Prefer user-facing locators:** `get_by_role`, `get_by_label`, `get_by_text`, then `data-testid`, then CSS. Avoid positional or deeply nested selectors.
- **Assert, don't just act.** A script that clicks without checking the result proves nothing. End with an `expect` or `assert`, and treat console errors as failures unless they are known.
- **Re-probe after navigation** or any step that changes the page a lot.

## 4. Report

State what you checked, pass or fail, the evidence (assertion output, console errors, screenshot paths), and for failures the smallest set of steps that reproduces them.

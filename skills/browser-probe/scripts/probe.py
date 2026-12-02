#!/usr/bin/env python3
"""Load a page and print what a test script can target: buttons, links, form
fields (with a suggested selector each), console errors and failed requests.
Saves a full-page screenshot.

  python probe.py http://localhost:5173 [--out /tmp/probe.png] [--wait-for "text=Dashboard"]
  python probe.py file:///abs/path/page.html
"""
import argparse
from playwright.sync_api import sync_playwright

JS = """() => {
  const vis = e => !!(e.offsetWidth || e.offsetHeight || e.getClientRects().length);
  const txt = e => (e.innerText || e.value || e.getAttribute('aria-label') || '').trim().replace(/\\s+/g, ' ').slice(0, 60);
  const sel = e => {
    const id = e.getAttribute('data-testid');
    if (id) return `[data-testid="${id}"]`;
    const t = txt(e);
    if (t && ['BUTTON', 'A'].includes(e.tagName)) return `${e.tagName === 'A' ? 'link' : 'button'} "${t}" (get_by_role)`;
    const lbl = e.labels && e.labels[0] ? e.labels[0].innerText.trim() : '';
    if (lbl) return `label "${lbl}" (get_by_label)`;
    if (e.id) return `#${e.id}`;
    const n = e.getAttribute('name');
    if (n) return `${e.tagName.toLowerCase()}[name="${n}"]`;
    const ph = e.getAttribute('placeholder');
    return ph ? `placeholder "${ph}" (get_by_placeholder)` : e.tagName.toLowerCase();
  };
  const pick = q => [...document.querySelectorAll(q)].filter(vis).slice(0, 40)
    .map(e => ({sel: sel(e), text: txt(e), type: e.type || '', href: e.getAttribute('href') || ''}));
  return {
    buttons: pick('button, [role=button], input[type=submit], input[type=button]'),
    links: pick('a[href]'),
    fields: pick('input:not([type=submit]):not([type=button]):not([type=hidden]), textarea, select'),
  };
}"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url")
    ap.add_argument("--out", default="/tmp/probe.png", help="screenshot path")
    ap.add_argument("--wait-for", help="selector to wait for before probing (default: network idle)")
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=800)
    a = ap.parse_args()

    console, failed = [], []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": a.width, "height": a.height})
        page.on("console", lambda m: m.type in ("error", "warning") and console.append(f"[{m.type}] {m.text}"))
        page.on("pageerror", lambda e: console.append(f"[uncaught] {e}"))
        page.on("requestfailed", lambda r: failed.append(f"{r.method} {r.url} ({r.failure})"))
        page.on("response", lambda r: r.status >= 400 and failed.append(f"{r.request.method} {r.url} -> {r.status}"))
        page.goto(a.url)
        if a.wait_for:
            page.locator(a.wait_for).first.wait_for()
        else:
            page.wait_for_load_state("networkidle")
        info = page.evaluate(JS)
        page.screenshot(path=a.out, full_page=True)
        print(f"title: {page.title()!r}\nurl:   {page.url}")
        browser.close()

    for kind in ("buttons", "links", "fields"):
        print(f"\n{kind} ({len(info[kind])}):")
        for e in info[kind]:
            extra = e["href"] if kind == "links" else e["type"]
            print(f"  {e['sel']}" + (f"  | {e['text']}" if e["text"] and e["text"] not in e["sel"] else "") + (f"  [{extra}]" if extra else ""))
    print(f"\nconsole errors/warnings ({len(console)}):", *console, sep="\n  ")
    print(f"\nfailed requests ({len(failed)}):", *failed, sep="\n  ")
    print(f"\nscreenshot: {a.out}")


if __name__ == "__main__":
    main()

# browser-probe

An agent skill for testing local web apps in a real headless browser: probe the rendered page first, then write a short Playwright check against what is actually there, and report pass or fail with evidence.

Works with Claude Code and any agent harness that loads `SKILL.md` skills.

## Why

Agents asked to "check the UI works" usually fail in a few common ways:

- **Guessed selectors.** They write `page.click('#submit-btn')` from imagination, then debug a timeout.
- **Racing the page.** They inspect the DOM before the app has rendered, or add `sleep(3)` and hope.
- **Orphaned dev servers.** `npm run dev &` keeps running after the session ends, and the next run hits "port in use".
- **Clicking without checking.** The script runs to the end and proves nothing, because it never asserts anything and ignores console errors.

browser-probe gives the agent two small scripts and a four-step routine that avoid these problems.

## How it works

```
  "does the signup flow work?"
        │
        ▼
  1. URL ──────── file:// for static HTML · running server · or wrap in serve.py
        │
        ▼
  2. Probe ────── probe.py → buttons, links, fields (+ suggested selectors),
        │          console errors, failed requests, full-page screenshot
        ▼
  3. Check ────── short Playwright script: role/label locators,
        │          expect() waits, asserts, console errors = failure
        ▼
  4. Report ───── pass/fail + evidence + minimal repro steps
```

| Script | What it does |
|---|---|
| `scripts/serve.py` | Starts one or more servers, waits for their ports, runs your command, returns its exit code, and always stops the servers along with their child processes. If a server crashes on startup, it fails fast and shows the server's output. |
| `scripts/probe.py` | Loads a URL and lists what a test can target, with a suggested selector for each. It also prints console errors, 4xx/5xx responses and failed requests, and saves a screenshot. |

## Install

Requires Python with Playwright:

```bash
pip install playwright && playwright install chromium
```

**Claude Code (personal, all projects):**

```bash
git clone https://github.com/RK905/browser-probe /tmp/browser-probe
cp -r /tmp/browser-probe/skills/browser-probe ~/.claude/skills/
```

**One project only:** copy `skills/browser-probe` into `<project>/.claude/skills/`.

**Other harnesses:** point your agent at `skills/browser-probe/SKILL.md` and keep the `scripts/` folder next to it. Codex, Cursor, Gemini CLI, and others can load it as an instruction file or rule.

## Usage

The skill triggers on its own when you ask the agent to test, debug or screenshot a web UI. You can also call it directly:

```
/browser-probe
```

| Input | What it is | Example |
|---|---|---|
| `target` | URL, HTML file, or the command that starts the app | `npm run dev` on port 5173 |
| `flow` | What to check, in plain words | "sign in with a test email and land on the dashboard" |
| `wait-for` | Element that means "page is ready" (optional) | `text=Dashboard` |

**Example session:**

```
You:   Check that sign-in works on the dev server.

Agent: python scripts/serve.py --server "npm run dev" --port 5173 -- \
         python scripts/probe.py http://localhost:5173
       buttons: button "Sign in" (get_by_role) ...
       fields:  label "Email" (get_by_label) [email] ...
       console errors (1): [error] Failed to load resource: 404 /api/me

       Wrote check_signin.py (click Sign in → fill Email → expect "Welcome").
       Result: PASS, "Welcome" visible, screenshot /tmp/after.png.
       Note: unrelated 404 on /api/me on first load (shown above).
```

## Tips

- Add `data-testid` attributes to key controls. The probe lists them first, which keeps checks stable when the copy changes.
- Use `--wait-for` on apps that keep polling or streaming, where "network idle" never arrives.
- Keep the check scripts in the repo (for example `e2e/`). After that, re-running them is a one-line regression test.
- It pairs well with [proof-before-done](https://github.com/RK905/proof-before-done) (verify before claiming done) and [distinct-ui](https://github.com/RK905/distinct-ui) (building the UI in the first place).

## Credits

Based on the `webapp-testing` skill from [anthropics/skills](https://github.com/anthropics/skills) by Anthropic, licensed under Apache-2.0. See [NOTICE](NOTICE) for what changed.

## License

Apache-2.0. See [LICENSE](LICENSE).

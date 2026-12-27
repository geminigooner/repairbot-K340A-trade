# repairbot-K340A-trade 🔧

> repair bot that does ponder and inquire at times, named after a computer that was cool

A free, ethical **improver bot** — a bf repair man cron job. Once a day it
looks at what went wrong, figures out what kind of wrong it was, asks you
the questions a good repair person would ask, and suggests fixes.

No paywall. No keys. No phoning home. Paywalling public information is not
a business model, it is a hostage situation — so this one is just open.

## What it does

1. **Scans** log files/directories you point it at (or stdin).
2. **Classifies** failures: `rate_limit`, `auth`, `timeout`, `memory`,
   `disk`, `crash`, `missing`, `parse`, `flaky`.
3. **Asks** — every finding comes with questions for a human, because the
   bot does not actually know your life.
4. **Suggests** fixes, ranked by how often each failure showed up.
5. **Changes nothing.** It ponders and inquires. You pick the fix.

## Run it

```bash
python3 repairbot.py examples/sample.log
python3 repairbot.py path/to/logs/ --out report.md
cat app.log | python3 repairbot.py --json
```

Exit code `0` = all quiet, `1` = trouble found (handy in CI).

## The daily cron

`.github/workflows/repairbot-daily.yml` runs every day at 13:17 UTC
(and on demand via *Run workflow*): it runs the tests, scans recent
workflow-run results plus the sample log, writes the report to the run
summary, and opens an issue with the questions if trouble was found.
Point the scan step at your own logs to make it yours.

## Tests

```bash
pip install pytest && python -m pytest -q
```

## Design notes

- Pure standard library. Nothing to install, nothing to leak.
- Rules are readable regexes in `repairbot.py` — add your own failure
  kinds; that is the whole point of an improver bot.
- Secrets never belong in logs or this repo: `.gitignore` covers
  `.env` and `*.key`, and the bot needs no credentials at all.

## Roadmap

- [ ] Multi-day memory: "this is the third day of 429s"
- [ ] Diff against yesterday: new trouble vs. old trouble
- [ ] More failure kinds from real logs (send yours)

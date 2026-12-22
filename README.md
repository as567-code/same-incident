# Same incident

When one water main breaks, dozens of reports come in. This looks at each new report and answers one question:
is this something we already know about?

**[Replay real incidents in the browser](https://as567-code.github.io/same-incident/)**

Tested on New York City 311 records, where the city labels repeat reports. The model learned from January to
July 2026, its cut-offs were set on August, and these results are for 17,888 reports from September to November:

| Method | When it says "already known", how often the city agreed | Share of repeats caught |
|---|---|---|
| Match the exact address, still open | 74.7% | 34.0% |
| Best distance and time rule | 71.4% | 73.7% |
| This model, balanced | 79.5% | 70.9% |
| **This model, careful** | 89.8% | 48.3% |

For leaks and main breaks, the careful setting was right 92.7% of the time and caught 76.1% of repeats. It is
not useful for "no water" or dirty water reports.

## How it works

For each new report, look at reports of the same kind from the past 30 days within 300 metres. Pick the best match
by distance, age and whether it is still open. A logistic regression turns that into a probability, with separate
weights for each kind of problem. Every answer comes with its reason: "105 ft away, 5.2 hours after another report."

- **Likely a repeat:** suggest linking it.
- **Unsure:** ask the caller one question.
- **Otherwise:** new incident.

Linking two different problems by mistake hides one of them, so the default setting is careful and nothing is
closed automatically. Boosted trees did about as well, so I kept the model that can explain itself.

## What this doesn't show

- These are 311 reports, not 911 calls. Any sign of danger should reach a person before this runs.
- The city's labels are the yardstick. I don't know how they are decided, and some repeats are probably missed.
- The city doesn't publish which earlier report a repeat belongs to, so this tests "is it a repeat?", not "did it
  pick the right match?"
- Only problem types where the city uses the repeat label are included, and only New York was tested.

## Rerun it

Needs [uv](https://docs.astral.sh/uv/) and Node 22 or later. The download is about 73 MB of public data.

```bash
sh scripts/fetch.sh
```

```bash
uv run scripts/train.py
```

```bash
uv run pytest -q
```

```bash
node --test test/*.mjs
```

`scripts/site_data.py` prepares the three replays. It also needs street shapes from the NYC centerline dataset
(`inkn-q76z`), saved as `data-raw/streets_a.json`, `_b` and `_c`. House numbers are removed from published data.

Data: [NYC 311 Service Requests](https://data.cityofnewyork.us/d/erm2-nwe9), NYC Open Data, downloaded
2026-12-22. Built with Claude Code. Independent project, not affiliated with the City of New York or any company.
MIT license.

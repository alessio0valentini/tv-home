"""Builds jobs.json: every open P-3 and P-4 vacancy in Rome or fully remote, from the UN agencies' own job sites.

Run from the repository root:  python3 -m scraper.jobs
A GitHub Action runs it every morning and commits jobs.json; the TV's home screen reads that file.

Each module in scraper/sources has fetch() -> list of job dicts (see scraper/common.py).
A source that fails keeps its jobs from the last good run, so one broken site never empties the card.
Every job is rated against scraper/profile.py (see match.py): the TV shows the ones with stars.
"""
import datetime as dt
import importlib
import json
import os
import sys
import traceback

from scraper.common import is_grade, is_place
from scraper.match import rate

# One module per agency (or group of agencies) in scraper/sources.
SOURCES = ["fao", "wfp", "ifad", "unsecretariat", "undp", "unhcr", "unido", "unicef", "iom", "ilo", "unops"]
OUT = "jobs.json"
# What the list covers, in the TV's language; the home screen shows it under an empty list.
SCOPE = "posti P3 e P4 a Roma o da remoto, scelti sul tuo profilo"


def qr_rows(url):
    """The QR code for a job's link, as one hex string per row (1 = dark), so the TV can draw it
    with no QR library of its own. None if segno (pip install segno) isn't installed."""
    try:
        import segno
    except ImportError:
        return None
    rows = []
    for row in segno.make(url, error="m", micro=False).matrix:
        bits = "".join("1" if b else "0" for b in row)
        bits += "0" * (-len(bits) % 4)
        rows.append(f"{int(bits, 2):0{len(bits) // 4}x}")
    return rows


def load_previous():
    try:
        with open(OUT, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def main():
    now = dt.datetime.now(dt.timezone.utc)
    today = now.date().isoformat()
    prev = load_previous()
    prev_jobs = prev.get("jobs", []) if prev else []
    first_seen = {j["id"]: j.get("first_seen", "") for j in prev_jobs}

    status, found = {}, []
    for name in SOURCES:
        try:
            try:
                mod = importlib.import_module(f"scraper.sources.{name}")
            except ModuleNotFoundError as e:
                if e.name == f"scraper.sources.{name}":
                    continue  # not written yet
                raise
            got = mod.fetch()
            # The modules filter already; this keeps a slip in one of them off the TV.
            got = [j for j in got if is_grade(j.get("grade", "")) or is_grade(j.get("title", ""))]
            got = [j for j in got if is_place(j.get("location", ""))]
            for j in got:
                j["source"] = name
            found += got
            status[name] = {"ok": True, "count": len(got)}
            print(f"{name:14} ok    {len(got)}")
        except Exception as e:  # keep yesterday's list for this source
            kept = [j for j in prev_jobs if j.get("source") == name]
            found += kept
            status[name] = {"ok": False, "count": len(kept), "error": f"{type(e).__name__}: {e}"[:600]}
            print(f"{name:14} FAIL  kept {len(kept)} from last run: {e}")
            traceback.print_exc(file=sys.stderr)

    if status and not any(s["ok"] for s in status.values()):
        print("Every source failed: leaving jobs.json as it was.", file=sys.stderr)
        return 1

    jobs, seen_ids, seen_titles = [], set(), set()
    for j in found:
        if j["deadline"] and j["deadline"] < today:
            continue  # closed
        key = (j["agency"].lower(), j["title"].lower(), j["deadline"])
        if j["id"] in seen_ids or key in seen_titles:
            continue
        seen_ids.add(j["id"])
        seen_titles.add(key)
        # On the very first run nothing is "new": everything was simply already open.
        j["first_seen"] = first_seen.get(j["id"], today if prev is not None else "")
        # How well it fits the profile: 0 to 3 stars, why, or why not. A job kept from an earlier
        # run (its source failed today) has no text and keeps the rating it got then.
        if "text" in j or "fit" not in j:
            r = rate(j["title"], j.pop("text", ""))
            j["fit"], j["why"], j["no"] = r["fit"], ", ".join(r["why"]), r["no"]
        if j.get("url"):
            qr = qr_rows(j["url"])
            if qr:
                j["qr"] = qr
        jobs.append(j)
    jobs.sort(key=lambda j: (-j["fit"], j["deadline"] or "9999", j["agency"], j["title"]))

    out = {
        "updated": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "count": len(jobs),
        "scope": SCOPE,
        "sources": status,
        "jobs": jobs,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"{len(jobs)} jobs, {sum(j['fit'] > 0 for j in jobs)} with stars ({SCOPE}) written to {OUT}")

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(f"### {len(jobs)} jobs: {SCOPE}\n\n| source | ok | jobs | error |\n|---|---|---|---|\n")
            for name, s in status.items():
                f.write(f"| {name} | {'✅' if s['ok'] else '❌'} | {s['count']} | {s.get('error', '')} |\n")
            f.write("\n")
            for j in jobs:
                f.write(f"- {'★' * j['fit'] or '·'} **{j['agency']}** {j['title']} — {j['grade']}, {j['location']} — "
                        f"{j['deadline'] or 'no deadline'} — {j['why'] or j['no'] or 'pochi punti'} — {j['url']}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

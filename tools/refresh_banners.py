#!/usr/bin/env python3
"""
refresh_banners.py — keeps banner_schedule.json alive without a person.

Why it exists: the schedule was edited by hand and stopped on 11 August 2026. For four months every
countdown and every banner reminder in the app was silent.

What it does, every day (see pity-data/.github/workflows/refresh.yml):
  1. Genshin Impact: reads the open banner list of paimon.moe (plain text, nothing is executed).
  2. Star Rail, Zenless, Wuthering Waves: keeps the windows entered by hand in the same file.
     There is no open list for them that has been checked, so step 4 watches them.
  3. Adds new Genshin 5-star items to genshin_characters.json, drops windows that ended long ago.
  4. Fails loudly when a game has nothing left for the next WARN_DAYS days. A failed GitHub Action
     sends an email to the owner of the repository, which is the reminder nobody had.

Times. Most banners end at the same clock time on every server, so the real moment differs by up to
13 hours. "endsServer" holds that clock time; the app turns it into the moment of the player's server.
"endsAt" is the European moment, used by versions before 1.0.12. No "endsServer": one moment for all.

    python3 refresh_banners.py <folder with the json files> [--offline <folder with banners.txt …>]
"""

from __future__ import annotations

import json
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

RAW = "https://raw.githubusercontent.com/MadeBaruna/paimon-moe/main/src/data/"
FILES = {"banners": "banners.js", "characters": "characters.js", "weapons": "weaponList.js"}
WATCHED = ("genshin", "star_rail", "zzz", "wuthering_waves")
WARN_DAYS = 3
KEEP_DAYS = 14
EUROPE = timezone(timedelta(hours=1))
#: Banners that follow an update open for everyone when the maintenance ends, usually at 11:00 UTC+8.
AFTER_UPDATE = timedelta(hours=5)
UPDATE_ZONE = timezone(timedelta(hours=8))


def load(offline: Path | None) -> dict[str, str]:
    if offline:
        return {k: (offline / f"{k}.txt").read_text(encoding="utf-8") for k in FILES}
    out = {}
    for key, name in FILES.items():
        with urllib.request.urlopen(RAW + name, timeout=60) as r:
            out[key] = r.read().decode("utf-8")
    return out


def items(text: str) -> dict[str, tuple[str, int]]:
    """slug -> (name, rarity)"""
    found = {}
    for m in re.finditer(r"^  ['\"]?([a-z0-9_\-]+)['\"]?: \{\n(.*?)^  \},", text, re.S | re.M):
        block = m.group(2)
        name = re.search(r"^    name:\s*(?:'([^'\n]+)'|\"([^\"\n]+)\"),", block, re.M)
        rarity = re.search(r"^    rarity: (\d),", block, re.M)
        slug = re.search(r"^    id: ['\"]([a-z0-9_\-]+)['\"],", block, re.M)
        if name and rarity:
            found[slug.group(1) if slug else m.group(1)] = (name.group(1) or name.group(2), int(rarity.group(1)))
    return found


def section(text: str, name: str) -> list[dict]:
    text = "\n".join(l for l in text.split("\n") if not l.strip().startswith("//"))
    body = re.search(rf"^  {name}: \[\n(.*?)^  \],", text, re.S | re.M)
    if not body:
        raise SystemExit(f"ERROR the '{name}' list is gone: the source changed its format")
    out = []
    for m in re.finditer(r"^    \{\n(.*?)^    \},", body.group(1), re.S | re.M):
        block = m.group(1)
        times = re.findall(r"(start|end): '(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)'", block)
        featured = re.search(r"featured: \[(.*?)\]", block, re.S)
        if len(times) != 2 or not featured:
            continue
        t = {k: datetime.strptime(v, "%Y-%m-%d %H:%M:%S") for k, v in times}
        out.append({"start": t["start"], "end": t["end"],
                    "featured": re.findall(r"['\"](.+?)['\"]", featured.group(1)),
                    "after_update": "timezoneDependent: true" in block})
    return out


def iso(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def genshin(sources: dict[str, str], now: datetime) -> tuple[list[dict], list[dict]]:
    names = {**items(sources["characters"]), **items(sources["weapons"])}
    windows, new_items = [], {}
    for part, kind in (("characters", "character"), ("weapons", "weapon")):
        for b in section(sources["banners"], part):
            end = b["end"].replace(tzinfo=EUROPE)
            if end < now - timedelta(days=KEEP_DAYS):
                continue
            missing = [s for s in b["featured"] if s not in names]
            if missing:
                raise SystemExit(f"ERROR no name for {missing}: the source changed its format")
            for slug in b["featured"]:
                if names[slug][1] == 5:
                    new_items[slug] = {"id": slug, "name": names[slug][0], "rarity": 5, "kind": kind}
            w = {"id": f"gi-{b['start']:%Y-%m-%d}-{kind}", "gameRaw": "genshin", "bannerTypeRaw": kind,
                 "featured": ", ".join(names[s][0] for s in b["featured"])}
            if b["after_update"]:
                w["startsAt"] = iso(b["start"].replace(tzinfo=UPDATE_ZONE) + AFTER_UPDATE)
            else:
                w["startsAt"] = iso(b["start"].replace(tzinfo=EUROPE))
                w["startsServer"] = b["start"].strftime("%Y-%m-%dT%H:%M:%S")
            w["endsAt"] = iso(end)
            w["endsServer"] = b["end"].strftime("%Y-%m-%dT%H:%M:%S")
            w["source"] = "paimon.moe"
            windows.append(w)
    if not windows:
        raise SystemExit("ERROR no Genshin banner is left: the source stopped or changed its format")
    return windows, list(new_items.values())


def end_of(w: dict) -> datetime:
    return datetime.fromisoformat(w["endsAt"].replace("Z", "+00:00"))


def silent_games(windows: list[dict], now: datetime) -> list[str]:
    out = []
    for game in WATCHED:
        last = max((end_of(w) for w in windows if w["gameRaw"] == game and w["bannerTypeRaw"] == "character"), default=None)
        if last is None or last < now + timedelta(days=WARN_DAYS):
            out.append(f"{game}: " + ("no banners at all" if last is None else f"the last banner ends {last:%d.%m.%Y %H:%M} UTC"))
    return out


def main(argv: list[str]) -> int:
    folder = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parent.parent / "Pity/Resources/Games"
    offline = Path(argv[argv.index("--offline") + 1]) if "--offline" in argv else None
    now = datetime.now(timezone.utc)

    schedule = folder / "banner_schedule.json"
    kept = [w for w in json.loads(schedule.read_text(encoding="utf-8"))
            if w["gameRaw"] != "genshin" and end_of(w) > now - timedelta(days=KEEP_DAYS)]
    fresh, new_items = genshin(load(offline), now)
    windows = sorted(fresh + kept, key=lambda w: (WATCHED.index(w["gameRaw"]) if w["gameRaw"] in WATCHED else 9, w["startsAt"], w["id"]))
    text = json.dumps(windows, ensure_ascii=False, indent=2) + "\n"
    changed = text != schedule.read_text(encoding="utf-8")
    schedule.write_text(text, encoding="utf-8")

    characters = folder / "genshin_characters.json"
    known = json.loads(characters.read_text(encoding="utf-8"))
    ids, names = {e["id"] for e in known}, {e["name"].lower() for e in known}
    added = [e for e in new_items if e["id"] not in ids and e["name"].lower() not in names]
    if added:
        characters.write_text(json.dumps(known + added, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"windows {len(windows)}, schedule {'updated' if changed else 'unchanged'}, new 5-star items: "
          + (", ".join(e["name"] for e in added) or "none"))
    silent = silent_games(windows, now)
    for line in silent:
        print("SILENT SOON", line)
    # The data is written first: one forgotten game must not hold back the others.
    return 2 if silent else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

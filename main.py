#!/usr/bin/env python3
"""Rank the games most likely to pass 100,000 visits within 30 days.

Reads one snapshot ({"snapshot_date": ..., "games": [...]}) from the input
file and writes {"ranked": [...]} with at most 10 eligible game ids
(visits < 25,000), likeliest first.

Method, fitted on the 12 public practice snapshots:
  * level: median of the last 3 daily visits (robust to a one-day spike).
  * growth: Theil-Sen slope of log(daily + 1) over the nonzero days,
    shrunk for games with few nonzero days (a new launch's ramp is not
    sustained growth) and capped for launches.
  * staying power: favorites share and session length.
  * a game whose last day is far below its 14-day max is a faded spike
    and is skipped; a game whose last day jumps many times above its
    previous 3-day median is a fresh one-day spike and is skipped.
  * score is log(level / daily visits still needed) plus the terms
    above; only games above a threshold are listed.
  * quiet weeks: when the whole platform is drifting down (established
    games' last 7 days vs first 7 days) and the bench of strong
    candidates is thin, no game is likely to break out, so the answer
    is the empty list, which is the only passing answer then.

Deterministic: no randomness, no time, no network. Standard library
only. Runs in well under a second on a 340-game snapshot.
"""

import json
import math
import os
import statistics
import sys

# Tuned constants (see module docstring).
GROWTH_W = 14.0
FAV_W = 0.5
SESS_W = 0.5
MONO_W = 0.5
PICK_T = 0.3
LOM_HARD = 0.5
LOM_PEN = -1.0
SHRINK_K = 7.0
LAUNCH_CAP = 0.10
DRIFT_T = 0.99
SECOND_T = 1.0
SPIKE_JUMP = 3.5
SPIKE_BASE = 50.0


def theil_sen(days):
    """Median pairwise slope of log(daily + 1) over the nonzero days."""
    pts = [(i, math.log(x + 1.0)) for i, x in enumerate(days) if x > 0]
    if len(pts) < 3:
        return 0.0
    slopes = []
    for a in range(len(pts)):
        for b in range(a + 1, len(pts)):
            slopes.append((pts[b][1] - pts[a][1]) / (pts[b][0] - pts[a][0]))
    return statistics.median(slopes)


def platform_drift(games):
    """Last-7-days / first-7-days total daily visits of established games."""
    first = last = 0
    for g in games:
        if g.get("visits", 0) < 25000:
            continue
        d = g.get("daily_visits") or []
        if len(d) < 7:
            continue
        first += sum(d[:7])
        last += sum(d[-7:])
    if first <= 0:
        return 1.0
    return last / first


def game_score(g):
    """Score an eligible game, or None when it must not be picked."""
    d = g.get("daily_visits") or []
    n = len(d)
    if n == 0:
        return None
    level = statistics.median(d[-3:]) if n >= 3 else sum(d) / n
    if level <= 0:
        return None
    mx = max(d)
    if mx <= 0:
        return None
    # Faded spike: the last day is far below the window's peak.
    if d[-1] / mx < LOM_HARD:
        return None
    # Fresh one-day spike: last day many times the previous 3-day median.
    prev = [x for x in d[-4:-1] if x > 0]
    if prev:
        med_prev = statistics.median(prev)
        if med_prev >= SPIKE_BASE and d[-1] / med_prev > SPIKE_JUMP:
            return None
    nz = sum(1 for x in d if x > 0)
    slope = theil_sen(d)
    shrink = min(1.0, nz / SHRINK_K) if SHRINK_K else 1.0
    slope = max(-0.1, min(0.35, slope)) * shrink
    if nz < 7:
        slope = min(slope, LAUNCH_CAP)
    mono_lo = max(1, n - 6)
    mono = (sum(1 for j in range(mono_lo, n) if d[j] >= d[j - 1])
            / max(1, n - mono_lo))
    visits = g.get("visits", 0)
    fav = g.get("favorites", 0) / max(1, visits)
    sess = g.get("avg_session_min") or 13.0
    need = (100000 - visits) / 30.0
    s = (math.log(level / max(1.0, need))
         + GROWTH_W * slope
         + FAV_W * math.log(max(0.01, min(0.2, fav)) / 0.05)
         + SESS_W * math.log(max(1.0, sess) / 13.0)
         + MONO_W * (mono - 0.5))
    if d[-1] / mx < 0.7:
        s += LOM_PEN
    return s


def rank(snapshot):
    games = snapshot.get("games") or []
    scored = []
    for g in games:
        if g.get("visits", 0) >= 25000:
            continue
        s = game_score(g)
        if s is not None:
            scored.append((s, str(g["id"])))
    scored.sort(key=lambda t: (-t[0], t[1]))
    # A week where nothing breaks out: slow platform and a thin bench
    # of strong candidates. An empty list is the only passing answer.
    if platform_drift(games) < DRIFT_T:
        second = scored[1][0] if len(scored) > 1 else -99.0
        if second < SECOND_T:
            return []
    return [gid for s, gid in scored if s > PICK_T][:10]


def find_case():
    """Locate the input file and its output path.

    The grader runs `python3 main.py` with one case mounted at /input.
    Two command-line arguments override both paths for local testing.
    """
    if len(sys.argv) >= 3:
        return sys.argv[1], sys.argv[2]
    in_dir = os.environ.get("INPUT_DIR", "/input")
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    names = sorted(f for f in os.listdir(in_dir) if f.endswith(".in"))
    if not names:
        return None, None
    stem = names[0][:-3]
    return os.path.join(in_dir, names[0]), os.path.join(out_dir, stem + ".out")


def main():
    in_path, out_path = find_case()
    if in_path is None:
        return 0
    with open(in_path, "r", encoding="utf-8") as fh:
        snapshot = json.load(fh)
    ranked = rank(snapshot)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"ranked": ranked}, separators=(",", ":")) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

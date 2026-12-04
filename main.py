"""Undervisited Radar: rank the Roblox games most likely to break out.

Reads one snapshot of game records, scores every eligible game
(visits < 25000) on its recent level, sustained growth, retention
signals and spike filters, and writes the ranked shortlist
(at most 10 ids) as JSON.
"""

import json
import math
import os
import statistics
import sys

GROWTH_W = 14.0
FAV_W = 0.5
SESS_W = 0.5
MONO_W = 0.5
PICK_T = 0.3
LOM_HARD = 0.5
LOM_PEN = -1.0
SHRINK_K = 7.0
LAUNCH_CAP = 0.05
SPIKE_JUMP = 3.5
SPIKE_BASE = 50.0
VOTE_SECOND = 0.4
VOTE_TOP3 = 0.45
VOTE_SHARE = 0.225
VOTE_DRIFT_ALL = 1.075
VOTE_MED = 0.89
VOTE_MIN_EST = 10
DRIFT_T = 0.99
SECOND_T = 1.0


def _num(g, key):
    """A numeric field that may be missing or null, as a safe number."""
    v = g.get(key)
    return v if isinstance(v, (int, float)) else 0


def theil_sen(days):
    pts = [(i, math.log(x + 1.0)) for i, x in enumerate(days) if x > 0]
    if len(pts) < 3:
        return 0.0
    slopes = []
    for a in range(len(pts)):
        xa, ya = pts[a]
        for b in range(a + 1, len(pts)):
            xb, yb = pts[b]
            slopes.append((yb - ya) / (xb - xa))
    return statistics.median(slopes)


def platform_drift(games):
    first = 0
    last = 0
    for g in games:
        d = g.get("daily_visits") or []
        if _num(g, "visits") >= 25000 and len(d) >= 7:
            first += sum(d[:7])
            last += sum(d[-7:])
    if first <= 0:
        return 1.0
    return last / first


def game_score(g):
    d = g.get("daily_visits") or []
    n = len(d)
    if n == 0:
        return None
    if n >= 3:
        level = statistics.median(d[-3:])
    else:
        level = sum(d) / n
    if level <= 0:
        return None
    mx = max(d)
    if mx <= 0:
        return None
    if d[-1] / mx < LOM_HARD:
        return None
    prev = [x for x in d[-4:-1] if x > 0]
    if prev:
        med_prev = statistics.median(prev)
        if med_prev >= SPIKE_BASE and d[-1] / med_prev > SPIKE_JUMP:
            return None
    nz = sum(1 for x in d if x > 0)
    slope = theil_sen(d)
    shrink = min(1.0, nz / SHRINK_K)
    slope = max(-0.1, min(0.35, slope)) * shrink
    if nz < 7:
        slope = min(slope, LAUNCH_CAP)
    mono_lo = max(1, n - 6)
    up = sum(1 for j in range(mono_lo, n) if d[j] >= d[j - 1])
    mono = up / max(1, n - mono_lo)
    visits = _num(g, "visits")
    fav = _num(g, "favorites") / max(1, visits)
    sess = g.get("avg_session_min")
    if sess is None:
        sess = 13.0
    need = (100000 - visits) / 30.0
    s = (math.log(level / max(1.0, need))
         + GROWTH_W * slope
         + FAV_W * math.log(max(0.01, min(0.2, fav)) / 0.05)
         + SESS_W * math.log(max(1.0, sess) / 13.0)
         + MONO_W * (mono - 0.5))
    if d[-1] / mx < 0.7:
        s += LOM_PEN
    return s


def weak_week_vote(games, scored):
    est = [g for g in games if _num(g, "visits") >= 25000]
    first_all = 0
    last_all = 0
    for g in games:
        d = g.get("daily_visits") or []
        if len(d) >= 7:
            first_all += sum(d[:7])
            last_all += sum(d[-7:])
    ratios = []
    for g in est:
        d = g.get("daily_visits") or []
        if len(d) >= 7:
            f = sum(d[:7])
            if f > 500:
                ratios.append(sum(d[-7:]) / f)
    if len(ratios) < VOTE_MIN_EST:
        return None
    scores = sorted((s for s, _ in scored), reverse=True)
    second = scores[1] if len(scores) > 1 else -99.0
    top3 = (sum(scores[:3]) / min(3, len(scores))) if scores else -99.0
    n_strong = sum(1 for s in scores if s > PICK_T)
    bench = (second < VOTE_SECOND) + (top3 < VOTE_TOP3) + (n_strong <= 1)
    drift_all = last_all / max(1, first_all)
    med = statistics.median(ratios)
    share_up = sum(1 for r in ratios if r > 1.0) / len(ratios)
    drift = (share_up < VOTE_SHARE) + (drift_all < VOTE_DRIFT_ALL) + (med < VOTE_MED)
    return bench + drift >= 3 and bench >= 1 and drift >= 1


def fallback_empty(games, scored):
    if platform_drift(games) < DRIFT_T:
        second = scored[1][0] if len(scored) > 1 else -99.0
        return second < SECOND_T
    return False


def rank(snapshot):
    games = snapshot.get("games") or []
    scored = []
    for g in games:
        if _num(g, "visits") >= 25000:
            continue
        s = game_score(g)
        if s is None:
            continue
        scored.append((s, g["id"]))
    scored.sort(key=lambda t: (-t[0], t[1]))
    vote = weak_week_vote(games, scored)
    if vote is None and fallback_empty(games, scored):
        return []
    if vote:
        return []
    return [gid for s, gid in scored if s > PICK_T][:10]


def process(in_path, out_path):
    with open(in_path, "r", encoding="utf-8") as fh:
        snapshot = json.load(fh)
    ranked = rank(snapshot)
    out_dir = os.path.dirname(out_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"ranked": ranked}, separators=(",", ":")) + "\n")
    return 0


def find_case():
    in_dir = os.environ.get("INPUT_DIR", "/input")
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    try:
        names = sorted(n for n in os.listdir(in_dir) if n.endswith(".in"))
    except OSError:
        return 0
    if not names:
        return 0
    name = names[0]
    return process(os.path.join(in_dir, name),
                   os.path.join(out_dir, name[:-3] + ".out"))


def main(argv):
    if len(argv) >= 3:
        return process(argv[1], argv[2])
    return find_case()


if __name__ == "__main__":
    sys.exit(main(sys.argv))

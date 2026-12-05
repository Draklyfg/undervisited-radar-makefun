import json, math, os, statistics, sys

GROWTH_W = 14.0
FAVORITES_W = 0.5
DURATION_W = 0.5
MONOTONIC_W = 0.5
SELECT_THRESHOLD = 0.3
LAST_PEAK_RATIO = 0.5
LAST_DECAY_PENALTY = -1.0
SHRINK_DENOM = 7.0
NEW_GAME_SLOPE_CAP = 0.05
SPIKE_JUMP = 3.5
SPIKE_BASE = 50.0
VOTE_SECOND_MAX = 0.4
VOTE_TOP3_MEAN_MAX = 0.45
VOTE_RISING_SHARE_MAX = 0.225
VOTE_PLATFORM_DRIFT_MAX = 1.075
VOTE_MEDIAN_RATIO_MAX = 0.89
VOTE_MIN_OLD = 10
FALLBACK_DRIFT_THRESHOLD = 0.99
FALLBACK_SECOND_MAX = 1.0

def num(record, field):
    value = record.get(field)
    if isinstance(value, (int, float)):
        return value
    return 0

def robust_slope(daily):
    points = []
    for index, value in enumerate(daily):
        if value > 0:
            points.append((index, math.log(value + 1)))
    if len(points) < 3:
        return 0
    slopes = []
    for i in range(len(points)):
        for j in range(i + 1, len(points)):
            slopes.append((points[j][1] - points[i][1]) / (points[j][0] - points[i][0]))
    return statistics.median(slopes)

def platform_drift(games):
    front = 0
    back = 0
    for game in games:
        if num(game, "visits") < 25000:
            continue
        daily = game.get("daily_visits")
        if not isinstance(daily, list) or len(daily) < 7:
            continue
        front += sum(daily[:7])
        back += sum(daily[-7:])
    if front <= 0:
        return 1.0
    return back / front

def score_game(record):
    daily = record.get("daily_visits")
    if not isinstance(daily, list) or not daily:
        return None
    visits = num(record, "visits")
    if len(daily) >= 3:
        level = statistics.median(daily[-3:])
    else:
        level = statistics.mean(daily)
    if level <= 0:
        return None
    peak = max(daily)
    if peak <= 0:
        return None
    if daily[-1] < LAST_PEAK_RATIO * peak:
        return None
    before = [value for value in daily[-4:-1] if value > 0]
    if before:
        base = statistics.median(before)
        if base >= SPIKE_BASE and daily[-1] > SPIKE_JUMP * base:
            return None
    nonzero = 0
    for value in daily:
        if value > 0:
            nonzero += 1
    slope = robust_slope(daily)
    slope = max(-0.1, min(0.35, slope))
    slope = slope * min(1, nonzero / SHRINK_DENOM)
    if nonzero < 7:
        slope = min(slope, NEW_GAME_SLOPE_CAP)
    recent = daily[-7:]
    steps = 0
    nondecreasing = 0
    for i in range(1, len(recent)):
        steps += 1
        if recent[i] >= recent[i - 1]:
            nondecreasing += 1
    if steps:
        monotonic = nondecreasing / steps
    else:
        monotonic = 0.5
    favorites = num(record, "favorites")
    fav_ratio = favorites / max(1, visits)
    raw_duration = record.get("avg_session_min")
    if isinstance(raw_duration, (int, float)):
        duration = raw_duration
    else:
        duration = 13.0
    demand = (100000 - visits) / 30
    score = (math.log(level / max(1, demand)) + GROWTH_W * slope
             + FAVORITES_W * math.log(min(0.2, max(0.01, fav_ratio)) / 0.05)
             + DURATION_W * math.log(max(duration, 1) / 13)
             + MONOTONIC_W * (monotonic - 0.5))
    if daily[-1] < 0.7 * peak:
        score += LAST_DECAY_PENALTY
    return score

def weak_week(games, scores):
    ratios = []
    for game in games:
        if num(game, "visits") < 25000:
            continue
        daily = game.get("daily_visits")
        if not isinstance(daily, list) or len(daily) < 7:
            continue
        front = sum(daily[:7])
        if front <= 500:
            continue
        ratios.append(sum(daily[-7:]) / front)
    if len(ratios) < VOTE_MIN_OLD:
        return None
    if len(scores) >= 2:
        second = scores[1]
    else:
        second = -99
    if scores:
        top_mean = statistics.mean(scores[:3])
    else:
        top_mean = 0
    above = 0
    for value in scores:
        if value > SELECT_THRESHOLD:
            above += 1
    total_front = 0
    total_back = 0
    for game in games:
        daily = game.get("daily_visits")
        if not isinstance(daily, list) or len(daily) < 7:
            continue
        total_front += sum(daily[:7])
        total_back += sum(daily[-7:])
    all_drift = total_back / max(1, total_front)
    rising = 0
    for ratio in ratios:
        if ratio > 1:
            rising += 1
    base_signals = [second < VOTE_SECOND_MAX, top_mean < VOTE_TOP3_MEAN_MAX, above <= 1]
    drift_signals = [all_drift < VOTE_PLATFORM_DRIFT_MAX, statistics.median(ratios) < VOTE_MEDIAN_RATIO_MAX, rising / len(ratios) < VOTE_RISING_SHARE_MAX]
    lit = sum(base_signals) + sum(drift_signals)
    return lit >= 3 and sum(base_signals) >= 1 and sum(drift_signals) >= 1

def rank_games(games):
    ranked = []
    for game in games:
        if num(game, "visits") >= 25000:
            continue
        score = score_game(game)
        if score is None:
            continue
        ranked.append((score, str(game.get("id"))))
    ranked.sort(key=lambda item: (-item[0], item[1]))
    scores = [item[0] for item in ranked]
    vote = weak_week(games, scores)
    if vote:
        return []
    if vote is None:
        if len(scores) >= 2:
            second = scores[1]
        else:
            second = -99
        if platform_drift(games) < FALLBACK_DRIFT_THRESHOLD and second < FALLBACK_SECOND_MAX:
            return []
    picks = []
    for score, game_id in ranked:
        if score > SELECT_THRESHOLD:
            picks.append(game_id)
        if len(picks) >= 10:
            break
    return picks

def find_case():
    input_dir = os.environ.get("INPUT_DIR", "/input")
    output_dir = os.environ.get("OUTPUT_DIR", "/output")
    if not os.path.isdir(input_dir):
        return None
    names = []
    for name in os.listdir(input_dir):
        if name.endswith(".in"):
            names.append(name)
    if not names:
        return None
    names.sort()
    chosen = names[0]
    return (os.path.join(input_dir, chosen), os.path.join(output_dir, chosen[:-3] + ".out"))

def run(input_path, output_path):
    with open(input_path, "r", encoding="utf-8") as handle:
        snapshot = json.load(handle)
    if isinstance(snapshot, dict):
        games = snapshot.get("games")
    else:
        games = None
    if not isinstance(games, list):
        games = []
    ranked = rank_games(games)
    directory = os.path.dirname(output_path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as handle:
        handle.write(json.dumps({"ranked": ranked}, separators=(",", ":")) + "\n")

def main(argv):
    if len(argv) >= 3:
        run(argv[1], argv[2])
        return 0
    found = find_case()
    if found is None:
        return 0
    run(found[0], found[1])
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv))

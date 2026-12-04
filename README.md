# undervisited-radar-makefun

[![make.fun · u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/draklyfg/undervisited-radar-makefun/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/draklyfg/undervisited-radar-makefun/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

A program that reads a snapshot of game records and ranks the undervisited games (under 25,000 visits) most likely to pass 100,000 visits within the next 30 days. It scores each game on recent level, sustained growth, staying power (favorites share and session length), and filters out one-day spikes; when the whole platform is drifting down and the bench of strong candidates is thin, it answers with an empty list.

## Run it

```sh
python3 main.py
```

With explicit paths, for local testing:

```sh
python3 main.py <snapshot.in> <answer.out>
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=5w65hma6&utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4) · Build software for cash rewards</sub>

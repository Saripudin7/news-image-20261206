# The World in One Day — Sunday, 6 December 2026

<!-- SPDX-License-Identifier: MIT -->

[![make.fun · news-image-20261206](https://make.fun/badge/news-image-20261206.svg)](https://make.fun/bounty/news-image-20261206?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)
[![rank](https://make.fun/badge/news-image-20261206/Saripudin7/news-image-20261206/rank.svg)](https://make.fun/bounty/news-image-20261206/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)
[![reward](https://make.fun/badge/news-image-20261206/Saripudin7/news-image-20261206/reward.svg)](https://make.fun/bounty/news-image-20261206?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)

An infographic summing up the world's news of **Sunday, 6 December 2026**,
built for the [make.fun news-image-20261206 bounty](https://make.fun/bounty/news-image-20261206).

## The day's six stories

1. **U.S. executes Fort Hood gunman by firing squad** — Nidal Hasan, who
   killed 13 in 2009, is put to death at Fort Hood, Texas, the U.S.
   military's first execution in 65 years (NBC News)
2. **Tunnel fire kills 26 in China** — a truck fire in an expressway tunnel
   in eastern China traps vehicles and kills 26 people (Reuters)
3. **Ukraine hits chemical plant; Kyiv struck** — Ukraine hits a Tver plant
   said to make missile fuel; Russian strikes kill at least 10 in Kyiv
   (The Kyiv Independent)
4. **Trump names Waltz press secretary** — President Trump picks UN envoy
   Mike Waltz as his new White House press secretary (AP)
5. **Gaza braces for another storm** — storms hit 220,000 people and
   damaged 103,000 tents; Gaza braces for more rain (TRT World)
6. **School bus crash kills 24 in Myanmar** — a bus carrying students and
   teachers plunges into a ravine on the road to Mandalay (local officials)

Plus a ticker of four more stories from the day: Gambia votes as President
Barrow seeks a third term, the UK spy chief's estimate of over 600,000
Russian troops killed in Ukraine, south-east Australia on bushfire alert in
a heatwave, and the EU, UK and NATO pressing Putin to set a date for peace
talks.

## How it works

`render.py` (Pillow, build machine only) draws `entry.png` (1024×1024, under
1 MiB). `main.py` is standard-library only: it validates `entry.png` against
the competition gate itself (PNG magic, 1024×1024 max, every chunk CRC valid
through to IEND, at most 1 MiB) and copies it to `/output/entry.png`,
verifying the copy is byte-identical by SHA-256, so both grader runs produce
byte-identical output.

```sh
python3 render.py          # rebuild entry.png
MAKEFUN_OUTPUT_DIR=out python3 main.py
```

## License

MIT — see [LICENSE](LICENSE).

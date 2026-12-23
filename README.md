# Where Georgia Tech's drives broke down (2026)

A drive-by-drive study of Georgia Tech's 2026 football season: all 136 offensive drives, compared with what an average FBS offense would be expected to do from the same spot against the same defense.

**[Read the article](https://rcerejo.github.io/georgia-tech-drives-2026.html)**

![Third-down conversion by yards to go, Georgia Tech against expected](site/preview_chart.png)

## Findings

| | Georgia Tech | Benchmark |
| --- | --- | --- |
| Early-down success | 43.7% | 42.3% |
| Third-down conversion | 29.5% (43 of 146) | 39.2% |
| Points per drive | 1.84 | 2.01 |

- Early downs looked ordinary. Third down ranked 137th of 138 FBS offenses, and the gap appeared at every distance.
- The starting hypothesis did not hold: total yards explained scoring better than early-down success, explosive plays and drive-killing events.
- Overall, drives fell 0.18 points short of expectation (95% interval -0.53 to +0.21), so 12 games cannot rule out luck.

These are associations, not causes, and not a judgment of players or coaches. Third down was singled out after seeing the results.

## Method

1. `build_drives.py` rebuilds drives from play-by-play for 2022-26.
2. `ratings.py` estimates opponent strength using only earlier games.
3. `models.py` fits expected-points models: chosen on 2025, trained on 2023-25, scored once on 2026.
4. `analysis.py` compares Georgia Tech with expectation and tests the hypothesis.
5. `third_down.py` tests whether distance or defense explains the third-down gap.
6. `reconcile_gt.py` and `official_check.py` check drives against final scores and the school's official statistics.

## Run it

Python 3.12 and Bash (Git Bash works on Windows).

```bash
pip install -r requirements.txt
bash src/fetch.sh
python src/build_drives.py data/raw data/work
python src/ratings.py data/work
python src/models.py data/work
python src/analysis.py data/work gt
python src/analysis.py data/work explain
python src/third_down.py data/raw data/work
python src/reconcile_gt.py data/raw data/work
python src/official_check.py data/work
python src/build_page.py data/work
python src/preview_chart.py data/work
```

`site/index.html` is a standalone version of the report. `src/build_article.py` builds the portfolio version.

## Data

`data/derived/gt_drives_2026.csv` has one row per Georgia Tech drive, and the JSON files hold the results. Raw play-by-play comes from ESPN, archived by [SportsDataverse](https://github.com/sportsdataverse/sportsdataverse-data). It is downloaded by `fetch.sh`, not included here, and ESPN's terms apply. Later refreshes of that archive may change results slightly.

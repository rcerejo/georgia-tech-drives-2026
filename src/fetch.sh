#!/usr/bin/env bash
# Download inputs into data/raw. Run from the project root.
mkdir -p data/raw data/work; cd data/raw
B=https://github.com/sportsdataverse/sportsdataverse-data/releases/download/source_espn_cfb_pbp
for y in 2022 2023 2024 2025 2026; do
 curl -sfL $B/play_by_play_$y.parquet -o pbp_$y.parquet &
 curl -sf "https://sports.core.api.espn.com/v2/sports/football/leagues/college-football/seasons/$y/types/2/groups/80/teams?limit=300" -o fbs_$y.json &
done
for g in 401856776 401856681 401858228 401858240 401858255 401858264 401858273 401858281 401858287 401858297 401858310 401856760; do
 curl -sf "https://site.api.espn.com/apis/site/v2/sports/football/college-football/summary?event=$g" -o sum_$g.json &
done; wait; cd ../..; python src/fetch_schedule.py

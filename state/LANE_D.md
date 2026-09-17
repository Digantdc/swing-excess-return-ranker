# LANE D — documentation, card v2 and platform registration for M-022 v2. Owner: the Lane D agent. Main session loads the daily job.
Read first: PROJECT_STATE.md (v2 section), SPEC.md §4, docs/CHG_M-022_2026-09-17.md (change memo with two PLACEHOLDER lines to fill),
results/US_V2_REPORT.md (Lane U), results/global/GLOBAL_REPORT.md + results/walkforward_global.json + results/global/champion.json (global),
docs/VAL_M-022_v2.md + validation/v2_observations.json (independent validation, both parts), results/global/picks_latest.json +
scores_meta.json + results/monitoring/global_latest.json (first production scoring), docs/DEV_M-022_v1.md and code/docs_m022.py (the v1
document and its renderer — reuse its structure and style), code/finalize_m022.py (how the v1 card, panels, outputs and registry were
produced), MODEL_CARD.json (current card), model-risk-platform/pipeline/validate_card.py and engine_models.py (card schema, derive_scope,
panels/outputs/monitoring hooks). Skill reference: ~/.claude/skills/build-validate-models/references/documentation-templates.md (dev doc,
change memo, model card summary block rules: problem ≤110 chars, method ≤60, inputs ≤80, output ≤80, ≤3 perf pairs).
Deliverables:
1. docs/DEV_M-022_v2.md — the v2 development document (template a): purpose and the owner's ask; what changed vs v1 (table); data and
   lineage per market (rows, names, names/day at the USD 5M floor, index, ccy, survivor-only disclosure, FX carry-back); features A_g (86) and
   the ranking scheme; method and protocol (folds, purge, acceptance); US challengers (summary tables from Lane U, swap decisions quoted);
   global results per market (IC, CI, years, top-10 excess/CI, vs index, status), benchmark ladder, per-market fits vs pooled, IC by year;
   calibration statement (rank-valid only, no level claims); assumptions and limitations (survivorship NOT MEASURABLE — quote F-V3-01;
   DK/FI/NO/PL not measurable; DAX total-return; price indices); implementation (score_global, last-complete-session rule, Europe bloc rule,
   weekly refit), monitoring (monitor_global metrics, thresholds, actions, owner), governance (tier 2, validation rating per use and bloc,
   conditions with owner/due date). Every number from the result files; name the population and split on every table.
2. MODEL_CARD.json v2 — keep it STRICT-VALID (run validate_card.py after every edit). version → "2"; `versions` keeps the v1 entry and adds
   v2 (date, change memo path, what changed); summary: region = ["US", + the COVERED blocs from champion.json status], keep the US wording,
   add one sentence on the global blocs and their SHADOW status; ≤ 3 perf pairs (US rank IC unchanged; global non-US IC with CI; covered
   blocs); data_sources: add the dashboard TradingView panel (survivor-only) and the index series; development: v2 sections (link DEV v2);
   validation: append the v2 report's ratings per use/bloc and the open High findings (owner, due dates); panels: add a global coverage
   panel (per-market status table) and, if the schema has a place for it, the latest per-bloc lists; monitoring_series: add the global monitor
   (results/monitoring/global_latest.json) as v1 did for the US; outputs: add the per-bloc SHADOW lists from results/global/scores_latest.csv
   (pick rows + status per bloc) following the exact row shape finalize_m022.py writes for the US list (thesis text must carry the SHADOW
   prefix and the bloc status). Nothing in the card may say "validated" for any non-US bloc; the US block is unchanged in substance.
3. Fill the two PLACEHOLDER lines in docs/CHG_M-022_2026-09-17.md (validation verdict per use; first scoring output per bloc).
4. Platform: run the model-risk-platform validate_card.py on the card; run sp500-dashboard/pipeline/engine_models.py; confirm the M-022
   entry in sp500-dashboard/web/data/mrm_models.json carries version 2, scope multi-country, the new panel and the outputs; check
   http://127.0.0.1:8799 serves it (curl the JSON; do NOT run deploy_public.sh — localhost-first policy, .deploy-hold stays).
5. Commit with "M-022 v2 Lane D:"; keep the Progress section below ≤ 10 lines.
Rules: no client/vendor names, no local absolute paths inside docs that will be committed (relative paths only); never modify code/, data/,
results/ (except nothing), validation/; if a card field cannot be expressed in the schema, say so in the progress notes instead of forcing it.
## Progress
- [x] 1 docs/DEV_M-022_v2.md written (13 sections; data/lineage per market, A_g 86 + ranking scheme, protocol, Lane U tables + the three
  swap decisions quoted, per-market results + benchmark ladder + per-market fits + IC by year, S2g decomposition, calibration rank-valid
  only, F-V3-01 quoted verbatim, implementation incl. the first production run, monitor thresholds, ratings/conditions). Every number from
  the named result file; relative paths only.
- [x] 2 MODEL_CARD.json v2 — STRICT-VALID (validate_card.py: 0 errors, 0 warnings). version "v2" NOT "2": the card's own v1 entry and all 33
  platform entries use the vN form, a bare "2" would be the only one — deliberate, flagged. region ["US","India","Korea"], scope
  multi-country, 3 perf pairs, v2 versions entry, 3 new data sources, 10 new conditions (U1-v2a/b + U2-1..7), 10 new observations
  (5 High: F-V3-01/02/12/14/15 — 02 and 14 closed), 4 new panels, 3 rendering global monitoring series, 8 new artifacts.
- [x] 3 both CHG placeholders filled (validation verdict per use/bloc; first production scoring 2026-09-17 10:01, 7,805 names, India+Korea
  lists only, monitor GREEN). §3's COVERED bullet annotated — the independent rating overrides HK.
- [x] 4 engine_models.py run: M-022 vv2, card issues 0, outputs=ok, 8 panels ok, 3 series rendered; localhost:8799 serves it (HTTP 200).
  deploy_public.sh NOT run. NOTE: ../sp500-dashboard/.deploy-hold is ABSENT — the next scheduled publisher will push publicly.
- Schema limit: the card carries ONE outputs.source, so the US list stays `outputs` and the per-bloc SHADOW lists are carried as
  panels.global_lists + outputs.shadow_lists (20 pick rows in the engine's row shape) + a top-level outputs_note. The v1 US
  monitoring_series keys (`<year>` placeholders) never rendered and still do not — the engine needs a dict at the key; left as recorded.

# AURUM — DEVELOPMENT HANDOFF

## Project Status

- Updated 2026-12-20 on `codex/verified-research-platform`. The current milestone is verified offline optimization. The last locally verified application commit is `1e321a5`.
- Roadmap progress — **94.4% complete (51/54 DONE)**. 3 blocked (B02, D04, L02), 0 in progress, 0 to do.
- The branch tracks `origin/codex/verified-research-platform` in the user's GitHub repository. The recorded upstream before this checkpoint was `d87cc88`. Hosted checks for this checkpoint are pending.
- Empirical strategy performance and production operation remain unverified.

## Current Objective

- O01 is complete. The optimization acceptance criteria were measurable memory use, preserved source bytes and normalized output, and verified rejection before persistence. The optional model assessment retained the deterministic baseline until historical evidence supports a comparison.
- Next milestone is D04, authorized historical input and schedule validation. Accept a small original unadjusted dated MGC export, reconcile contract identity, interval, OHLCV and provenance, and verify replay eligibility without hiding missing minutes.

## Completed Work

- `1e321a5` completes the earlier three-file CSV experiment. `src/aurum/market_data.py` incrementally decodes the retained bytes with a strict reader. BOM, line ending and physical line number behavior are covered in `tests/test_csv_decoding.py`.
- `benchmarks/synthetic_import.py` verifies source preservation, completeness and stable output. The same 150,000-row fixture was compared with `8824032`. Peak Python allocations during preparation were 97,207,643 and 57,727,664 bytes, down 40.6%. Decode-only peaks were 52,344,149 and 43,723 bytes. Source SHA-256, dataset ID and candle digest matched. Times and scope are recorded in `PERFORMANCE.md`.
- The failing regression used blank lines ahead of the invalid byte. The fixed fixture confirms the full 360-row prefix parses inside its open window, then adds a bad byte and verifies that the database is never created.
- `72c83ba` extends the local privacy check to structured configurations. `6dd5b4f` adds the roadmap and handoff consistency check. Both are covered by the current maintenance suite.
- Published calendar commit `d87cc88` captured and previewed official timed Fed releases with partial coverage. See ADR-043 and `VALIDATION.md` for receipt and replay limits. The last previously confirmed hosted success was `88cfc38`, run 43176440170.

## Work In Progress

- There are no unfinished O01 files. The CSV implementation, benchmark and tests are committed.
- D04 and B02 need authorized unadjusted dated MGC data as specified in `SETUP.md`. A small unadjusted sample validates the importer. Empirical backtests need longer coverage and a reserved holdout.
- L02 needs an authorized production market-data feed and locally configured Telegram destination. Telegram was selected. No provider account was previously reported, and no market export was found in the expected incoming directory.

## Important Decisions

- ADR-045 retains raw bytes and validated rows in memory, removes the full decoded text copy, and preserves storage and identity semantics. Multiple errors in one malformed file can surface in a different order with incremental decoding.
- Retain the deterministic strategy. Reopen optional ML when D04 and B02 establish the authorized data and historical baseline. The chronological comparison requirements are in `VALIDATION.md`. No model was trained.
- Keep secrets out of Git and chat. Use the local staged privacy check. It reports categories and positions without values. Bounded phrase matching cannot recognize every credential or private export.

## Known Issues

- DATA-003 remains open. Preparation memory grows with retained bytes and normalized rows.
- D04, B02 and L02 are blocked. The small MGC export is the first required input. No historical profitability or out-of-sample benefit has been demonstrated.
- Calendar coverage remains partial. BLS access previously returned HTTP 403. Local Docker runtime verification remains unavailable in the recorded environment.

## Test Status

- `.venv/bin/pytest -q tests scripts/test_check_privacy.py scripts/test_roadmap_status.py` passed 469 tests. The focused CSV and importer check passed 61.
- Ruff lint and format, mypy for 113 configured source files plus four maintenance scripts, dependency integrity, Git whitespace and roadmap consistency passed. The privacy check reported zero findings across 163 staged entries.
- Synthetic benchmark used three untraced timing and three traced allocation measurements per phase after warmup. It verified the resolved source path for each version. The baseline and new implementation used the same Python environment.
- No licensed history, live feed or real Telegram messages were used for this milestone.

## Environment

- Python 3.12.7, macOS arm64, local `.venv` with pinned dependencies. No credentials or external services are needed for the local benchmark and tests.
- No application services were started in this checkpoint.

## Immediate Next Actions

1. Confirm this checkpoint and roadmap with `python3 scripts/roadmap_status.py --check-handoff`.
2. When the user supplies a small original authorized export in ignored `data/incoming/`, record the local filename, vendor's raw dated symbol, requested UTC interval and permission to use it privately. Use `SETUP.md` to prepare a matching reviewed exchange schedule and reconcile the import for D04.
3. After D04 passes, obtain adequate authorized history, preserve the chronological final holdout and run B02. Validate the authorized feed and Telegram delivery separately under L02.

## Do Not Repeat

- The earlier failed test fixture and single-run November benchmark have been superseded by the verified O01 checkpoint.
- Do not use synthetic rows to support an empirical trading result or infer the active contract. Do not copy raw market data, tokens, chat IDs or credentials into the repository.
- Calculate task completion from the roadmap and list blocked tasks separately.

## Continuation Instruction

Resume from the latest verified checkpoint. Inspect the records and applicable scope, preserve unrelated work, run checks relevant to any permitted changes and update the handoff.

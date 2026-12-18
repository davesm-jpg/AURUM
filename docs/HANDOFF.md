# AURUM — DEVELOPMENT HANDOFF

## Project Status

- Updated 2026-12-18 on `codex/verified-research-platform`. The current checkpoint covers local repository privacy and project records.
- Last locally verified change is `bb8be12`. The recorded upstream reference at the start of this checkpoint was `d87cc88`. The privacy and handoff commits are local. No remote refresh or deployment was performed in December.
- Roadmap progress — **92.6% complete (50/54 DONE)**. 3 blocked (B02, D04, L02), 1 in progress (O01), 0 to do.
- Those counts describe the task table. Production validation and empirical performance remain unverified.

## Current Objective

- The maintenance item PRIV-001 covers private files that could be accidentally staged or sent in a Docker build context. It is recorded in `KNOWN_ISSUES.md` and does not change the roadmap denominator.
- The goal was to cover common sensitive filenames, inspect the staged snapshot without printing content or filenames, and preserve the pre-existing working tree. This work is complete within the test scope below.

## Completed Work

- `.gitignore` now limits the environment template exception to the root file. Both ignore files exclude common key material, local configuration, logs, database sidecars and private export formats. The Docker file uses recursive patterns so a nested environment override is covered.
- `scripts/check_privacy.py` checks the current Git index locally on demand. The script uses Git object IDs from the index. It does not open the corresponding working files or follow links. It disables lazy object fetching and replacement objects. A problem is identified by index position, category and line where available, without quoting file contents or names.
- `scripts/test_check_privacy.py` exercises the checker in temporary Git repositories. `PRIVACY.md` records scope, interpretation and limitations. ADR-044 explains the design.
- The prior handoff described the November calendar work as uncommitted. The push of `d87cc88` actually succeeded on retry. The prior 403-test result applies to that calendar checkpoint. The last hosted success confirmed in the available records is `88cfc38`, run 43176440170. The hosted result for `d87cc88` remains unknown.

## Work In Progress

- The checkout already had an unstaged edit in `src/aurum/market_data.py` and two untracked files, `benchmarks/synthetic_import.py` and `tests/test_csv_decoding.py`. All three were preserved separately. None is included in the privacy commit.
- The last recorded focused CSV run had 60 passes and one failure. No successful rerun of that experiment is recorded. Do not describe the current working tree as fully passing.
- O01 remains IN_PROGRESS. D04, B02 and L02 remain BLOCKED. No application work was undertaken in the December checkpoint.

## Important Decisions

- Keep credentials, private exports and personal information out of Git and logs. Keep the public environment template empty. Never request that secrets be pasted into a conversation.
- The checker is optional and local. No hook or recurring worker was installed. Generic assignment detection is scoped to configuration and shell files to limit false positives from program constants. The more distinctive credential patterns apply to all regular files within the size bound.
- The 2 MiB limit belongs to the privacy checker. Larger files, NUL-containing files, non-regular entries and conflicts require manual review. A failed Git object read yields an incomplete check.

## Known Issues

- Filename rules and pattern checks can miss unusual, encoded or split credentials, or flag harmless examples. Ignore rules cannot protect an already tracked file. The check covers the index and excludes unstaged files, other branches and previous revisions.
- PRIV-001 is resolved for the documented filename classes. Docker matching received static review only. No container was built.
- See `KNOWN_ISSUES.md` for pre-existing limitations. No new evidence changed the three production blockers. No historical performance, live connectivity or external delivery was established.

## Test Status

- `.venv/bin/pytest -q scripts/test_check_privacy.py` passed 23 tests. Ruff check, Ruff format check and mypy passed for both privacy scripts. The staged diff passed `git diff --cached --check`.
- `python3 scripts/check_privacy.py` checked 159 index entries with zero findings for the privacy change. A separate local pattern scan found no matches for eight selected credential formats in 1,087 unique file objects reachable from `d87cc88`. This was a limited review, not a guarantee of absence.
- Git ignore probes in an isolated repository excluded 109 private sample paths and retained nine public sample paths. The Docker review compared 38 shared patterns statically.
- No application tests, browser validation, hosted CI checks or Docker runtime checks ran for the privacy change.

## Environment

- Local verification used Python 3.12.7 and Git 2.49.0. The checker uses only the Python standard library and local Git. It needs Git support for `--no-lazy-fetch` and `cat-file --batch-command`.
- The December work required no external services or credentials. No application service was started. No messages were sent.

## Immediate Next Actions

1. On resumption, check the branch, working tree and `AGENTS.md`. Preserve the three pre-existing CSV experiment files separately.
2. For future repository privacy changes, check the actual staged snapshot with `python3 scripts/check_privacy.py`. Review any finding locally without publishing its contents.
3. Recount the roadmap table if statuses change. Retain the distinction between historical verification and checks performed on the current working tree.

## Do Not Repeat

- Avoid treating a clean index scan as proof that all untracked files, prior versions or other systems are safe.
- Do not overwrite or silently include the unfinished experiment in an unrelated commit. Do not reuse prior test counts as a current passing result.
- Keep project feedback tied to DONE divided by all roadmap tasks, with blocked tasks reported separately.

## Continuation Instruction

Resume from the latest verified checkpoint. Inspect the records and applicable scope, preserve unrelated work, run checks relevant to any permitted changes and update the handoff.

# AURUM — DEVELOPMENT HANDOFF

## Project Status

- Updated 2026-12-18 on `codex/verified-research-platform`. The current checkpoint covers roadmap reporting and local repository privacy.
- Last locally verified code changes are `72c83ba` for configuration privacy and `6dd5b4f` for roadmap reporting. The recorded upstream reference at the start of this checkpoint was `d87cc88`. December commits are local. No remote refresh or deployment was performed in this session.
- Roadmap progress — **92.6% complete (50/54 DONE)**. 3 blocked (B02, D04, L02), 1 in progress (O01), 0 to do.
- Those counts describe the task table. Production validation and empirical performance remain unverified.

## Current Objective

- Project records now have a read-only check for the required progress percentage and open task IDs. A stale percentage, a different blocker list or a malformed task table must fail the check. All 54 task rows match the previous checkpoint byte for byte.
- PRIV-002 addresses sensitive configuration values missed by the original checker. The acceptance cases use invented markers, require redacted diagnostics and distinguish literal credentials from common variable references. The maintenance work is complete within the scope below.

## Completed Work

- `scripts/roadmap_status.py` reads the existing eight-column roadmap. The output lists completion and open task IDs. The optional handoff check compares this line with the Project Status section. Both modes are read-only. Reporting is documented in `AGENTS.md` and `ROADMAP.md`.
- `72c83ba` adds checks for nested JSON and YAML, additional assignment forms, private configuration filenames and literal fallbacks. Fourteen previously missed cases were reproduced on invented inputs. The checker uses bounded lookahead on long lines.
- `.gitignore` now limits the environment template exception to the root file. Both ignore files exclude common key material, local configuration, logs, database sidecars and private export formats. The Docker file uses recursive patterns so a nested environment override is covered.
- `scripts/check_privacy.py` checks the current Git index locally on demand. The script uses Git object IDs from the index. It does not open the corresponding working files or follow links. It disables lazy object fetching and replacement objects. A problem is identified by index position, category and line where available, without quoting file contents or names.
- `scripts/test_check_privacy.py` exercises the checker in temporary Git repositories. `PRIVACY.md` records scope, interpretation and limitations. ADR-044 explains the design.
- The prior handoff described the November calendar work as uncommitted. The push of `d87cc88` actually succeeded on retry. The prior 403-test result applies to that calendar checkpoint. The last hosted success confirmed in the available records is `88cfc38`, run 43176440170. The hosted result for `d87cc88` remains unknown.

## Work In Progress

- The checkout already had an unstaged edit in `src/aurum/market_data.py` and two untracked files, `benchmarks/synthetic_import.py` and `tests/test_csv_decoding.py`. All three were preserved separately. None is included in the privacy commit.
- The last recorded focused CSV run had 60 passes and one failure. No successful rerun of that experiment is recorded. Do not describe the current working tree as fully passing.
- No application work was undertaken in this checkpoint. The authoritative list of outstanding task IDs is in Project Status above.

## Important Decisions

- Keep credentials, private exports and personal information out of Git and logs. Keep the public environment template empty. Never request that secrets be pasted into a conversation.
- The checker is optional and local. No hook or recurring worker was installed. Generic assignment detection is scoped to configuration and shell files to limit false positives from program constants. The more distinctive credential patterns apply to all regular files within the size bound.
- One existing public synthetic workflow assignment is excluded from the generic rule by its exact path and trimmed line digest. A changed value triggers review. See ADR-044 and `PRIVACY.md`. This does not exempt other checks or the rest of the workflow.
- The 2 MiB limit belongs to the privacy checker. Larger files, NUL-containing files, non-regular entries and conflicts require manual review. A failed Git object read yields an incomplete check.

## Known Issues

- Filename rules and pattern checks can miss unusual, encoded or split credentials, or flag harmless examples. Ignore rules cannot protect an already tracked file. The check covers the index and excludes unstaged files, other branches and previous revisions.
- PRIV-001 and PRIV-002 are resolved for the documented filename and configuration cases. Docker matching received static review only. No container was built.
- The progress checker verifies consistency with the roadmap. It cannot establish the correctness of a DONE decision. It expects one task table with one row per task.
- See `KNOWN_ISSUES.md` for pre-existing limitations. No new evidence changed the three production blockers. No historical performance, live connectivity or external delivery was established.

## Test Status

- `.venv/bin/pytest -q scripts/test_roadmap_status.py` passed 13 tests. `python3 scripts/roadmap_status.py --check-handoff` matched the current records. All 54 IDs are unique. A separate read of the table confirmed the status counts.
- `.venv/bin/pytest -q scripts/test_check_privacy.py` passed 44 tests. Ruff check, Ruff format check and mypy passed for the reporting and privacy scripts and their tests. The staged diffs passed `git diff --cached --check`.
- `python3 scripts/check_privacy.py` checked 161 index entries with zero findings. The earlier limited history check is recorded in `VALIDATION.md`.
- Git ignore probes in an isolated repository excluded 133 private sample paths and retained nine public sample paths. The Docker review compared 46 shared patterns statically.
- No application tests, browser validation, hosted CI checks or Docker runtime checks ran during this checkpoint.

## Environment

- Local verification used Python 3.12.7 and Git 2.49.0. The checker uses only the Python standard library and local Git. It needs Git support for `--no-lazy-fetch` and `cat-file --batch-command`.
- The December work required no external services or credentials. No application service was started. No messages were sent.

## Immediate Next Actions

1. On resumption, check the branch, working tree and `AGENTS.md`. Preserve the three pre-existing CSV experiment files separately.
2. Run `python3 scripts/roadmap_status.py --check-handoff` before using the stored percentage. If the task table changed, review the status changes and replace the single Project Status progress line with the command output.
3. Check any forthcoming staged documentation or privacy changes with `python3 scripts/check_privacy.py`. Review findings locally without publishing private contents.

## Do Not Repeat

- Avoid treating a clean index scan as proof that all untracked files, prior versions or other systems are safe.
- Do not overwrite or silently include the unfinished experiment in an unrelated commit. Do not reuse prior test counts as a current passing result.
- Keep project feedback tied to DONE divided by all roadmap tasks, with blocked tasks reported separately.

## Continuation Instruction

Resume from the latest verified checkpoint. Inspect the records and applicable scope, preserve unrelated work, run checks relevant to any permitted changes and update the handoff.

# Local repository privacy

Keep personal files, raw exports, credentials and keys outside the repository
when possible. The root `.env.example` is a public template. Leave all its
values blank, including examples in comments.

## Review the staged snapshot

Run `python3 scripts/check_privacy.py` from the repository root. This is a
manual, read-only check. It uses Python's standard library and local Git. It
does not install a hook, upload content or change any staged files.

The check examines the entire Git index, including unchanged tracked files.
It reads staged Git objects even when the working copy differs. It reports a
one-based index position, a category and, where possible, the line number.
It omits paths and matched values. Use `git ls-files --stage --full-name`
locally at the repository root to identify an entry by its position. Keep
that listing private. If the index changes, rerun the check before comparing
positions.

An exit status of zero means the configured checks found no issues. A nonzero
status means a match needs review or the check could not finish. An incomplete
check has no clean result. Missing objects, merge conflicts, non-regular
entries, files larger than 2 MiB and NUL-containing files require review.
The size threshold limits this check only.

The checker looks for common private filenames, key and token formats,
credentials embedded in URLs, and sensitive assignments in configuration
files and shell scripts. It recognizes common keys in JSON, JSONC, YAML,
TOML, INI, environment files, properties files and shell assignments.
The checker treats a plain environment reference differently from a
reference containing a literal fallback. It flags the latter for review.
The template permits blank assignments, comments and empty lines.

One public synthetic setting in the existing verification workflow is
exempt from the generic assignment rule. The exception checks the exact
file path and the SHA-256 digest of the trimmed assignment. A different
value or path requires review. The other credential checks still apply.

The checks use text patterns. They do not execute or fully parse configuration
files. Unfamiliar key names, complex syntax, split or encoded values and
arbitrary personal information may escape detection. A flagged value may
also be a placeholder. The check excludes untracked files, unstaged changes,
previous commits and other repositories.

If a credential was published, revoke or rotate it with its issuer. Editing
the current file cannot remove it from copies of older commits. Avoid pasting
suspected credentials, private paths or unredacted logs into issue reports.

## File exclusions

The [Git ignore rules](../.gitignore) cover local settings, common private
key names, database files and sidecars, logs and common export formats.
Only the root environment template is exempt from the environment rules.
The patterns also exclude files such as `dev.env`, `credentials.json`,
`secrets.json`, `secrets.yaml`, `secrets.yml` and `secrets.toml`. Other
JSON or YAML files may still contain private information.
[Git ignores apply to untracked files](https://git-scm.com/docs/gitignore).
Already tracked or explicitly force-added files can still enter the index.

[Docker context exclusions](../.dockerignore) are independent. Recursive
patterns cover nested files, including local environment overrides. The
template stays outside the Docker context. See the
[Docker build context documentation](https://docs.docker.com/build/concepts/context/).
Filename patterns may be case-sensitive and cannot inspect file contents.

## Check the checker

Run `.venv/bin/pytest -q scripts/test_check_privacy.py` with the development
dependencies installed. The tests use disposable Git repositories and
invented markers. This command runs independently of the application.
The local verification used Python 3.12.7 and Git 2.49.0 with
`--no-lazy-fetch` and `cat-file --batch-command`.

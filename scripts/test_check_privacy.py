"""Use disposable Git indexes and invented markers to test the privacy check."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

CHECK = Path(__file__).with_name("check_privacy.py").resolve()
ROOT = CHECK.parents[1]


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    # Never point fixture writes at a caller's repository, index or shared object store.
    for key in tuple(os.environ):
        if key.startswith("GIT_"):
            monkeypatch.delenv(key)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    subprocess.run(["git", "init", "--quiet", "--template=", str(tmp_path)], check=True)
    (tmp_path / ".gitignore").write_bytes((ROOT / ".gitignore").read_bytes())
    return tmp_path


def stage(repo: Path, name: str, data: bytes) -> Path:
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    subprocess.run(["git", "add", "--force", "--", name], cwd=repo, check=True)
    return path


def check(cwd: Path, expected: int) -> str:
    result = subprocess.run(
        [sys.executable, str(CHECK)], cwd=cwd, text=True, capture_output=True, timeout=10
    )
    assert result.returncode == expected
    return result.stdout + result.stderr


def test_index_is_authoritative_even_from_a_subdirectory(repo: Path) -> None:
    fake = b"ghp_" + b"A" * 36
    file = stage(repo, "example.txt", b"first line\n" + fake)
    (repo / "sub").mkdir()
    file.write_bytes(b"harmless unstaged change")
    output = check(repo / "sub", 1)
    assert "GitHub token at line 2" in output and fake.decode() not in output
    assert file.read_bytes() == b"harmless unstaged change"
    stage(repo, "example.txt", b"clean index")
    file.write_bytes(fake)
    assert "review: 0" in check(repo, 0)
    assert file.read_bytes() == fake


@pytest.mark.parametrize(
    "filename",
    [
        ".env.local",
        "nested/.env.example",
        "secrets/private.txt",
        "nested/a.PEM",
        "private\tname\nline.db-wal",
        "archive/EXPORT.CSV.ZST",
        "tmp/private.parquet",
        "data/local.json",
        "nested/private.log.1",
    ],
)
def test_force_added_private_files_are_flagged_without_names(repo: Path, filename: str) -> None:
    stage(repo, filename, b"synthetic content")
    output = check(repo, 1)
    assert "private filename" in output
    assert filename not in output and "synthetic content" not in output


def test_only_empty_example_assignments_are_allowed(repo: Path) -> None:
    stage(repo, ".env.example", b"# comment\n\nEXAMPLE_TOKEN=\n")
    check(repo, 0)
    stage(repo, ".env.example", b"# comment\nX=private-marker\n")
    output = check(repo, 1)
    assert "empty assignments at line 2" in output and "private-marker" not in output


@pytest.mark.parametrize(
    ("marker", "finding"),
    [
        (b"-----BEGIN " + b"PRIVATE KEY-----", "private key"),
        (b"AKIA" + b"Z" * 16, "cloud access ID"),
        (b"https://example:" + b"synthetic@invalid.example", "credential URL"),
        (b"123456789:" + b"Q" * 35, "bot token"),
        (b"https://discord.com/api/webhooks/" + b"1" * 15 + b"/" + b"W" * 40, "webhook URL"),
        (b"sk-" + b"X" * 45, "API key"),
    ],
)
def test_distinct_credential_patterns_are_redacted(repo: Path, marker: bytes, finding: str) -> None:
    stage(repo, "notes.txt", b"first line\n" + marker)
    output = check(repo, 1)
    assert f"possible {finding} at line 2" in output
    assert marker.decode() not in output and "notes.txt" not in output


def test_config_variable_reference_and_code_constant_do_not_trigger_generic_rule(
    repo: Path,
) -> None:
    stage(repo, "config.sh", b'export API_KEY="${LOCAL_VALUE}"\n')
    stage(repo, "constants.py", b'TOKEN = "synthetic-placeholder"\n')
    check(repo, 0)


@pytest.mark.parametrize(
    ("name", "body", "line"),
    [
        ("prefs.json", b'{"a":1,"nested":{"client_secret":"invented-marker"}}', 1),
        ("prefs.json", b'{\n "password":\n "invented-marker", "password": ""\n}', 2),
        ("prefs.json", b'{"apiKey":"invented-marker"}', 1),
        ("prefs.json", b'{"token":"$' + b'invented-marker!"}', 1),
        ("prefs.yml", b"# ignored\n  api-key: 'invented-marker'\n", 2),
        ("prefs.yaml", b"credentials:\n  - token: invented-marker\n", 2),
        ("prefs.yaml", b"private_key: |\n  invented-marker\n", 1),
        ("prefs.yaml", b'auth: {"password": "invented-marker"}\n', 1),
        ("prefs.yaml", b"auth: {username: local, token: invented-marker}\n", 1),
        ("prefs.json", b'{"token": null, "clientSecret": "invented-marker"}', 1),
        ("prefs.sh", b'export API_KEY="$VALUE"suffix\n', 1),
        ("prefs.ini", b"[service]\r\npassword = invented-marker\r\n", 2),
        ("prefs.toml", b'[credentials]\n"access_token" = "invented-marker"\n', 2),
        ("prefs.conf", b"password='x'\n", 1),
        ("prefs.sh", b'export MY_PASSWORD="\x23invented-marker"\n', 1),
        ("prefs.properties", b"auth.clientSecret=invented-marker\n", 1),
    ],
)
def test_configuration_literals_are_redacted(repo: Path, name: str, body: bytes, line: int) -> None:
    stage(repo, name, body)
    output = check(repo, 1)
    assert f"sensitive assignment at line {line}" in output
    assert name not in output and "invented-marker" not in output


def test_configuration_references_and_public_metadata(repo: Path) -> None:
    stage(repo, "config.json", b'{"apiKey": "", "tokenizer": "library","token": null\n}')
    stage(
        repo,
        "config.yaml",
        b"password: \x24{LOCAL_SECRET} # local\napi_key: \x24{{ secrets.TEST }}\n"
        b"ADMIN_TOKEN: \x24{ADMIN_TOKEN:?missing value}\nALT_TOKEN: \x24{ALT_TOKEN:-}\n",
    )
    stage(repo, "local.conf", b"token=\nPASSWORD=  # empty\nWEBHOOK=\x24LOCAL_URL\n")
    stage(repo, "sample.toml", b'admin_token = ""\n# token="comment"\n')
    check(repo, 0)


def test_reference_with_literal_fallback_requires_review(repo: Path) -> None:
    stage(repo, "prefs.yaml", b"token: \x24{LOCAL_VALUE:-invented-marker}\n")
    output = check(repo, 1)
    assert "sensitive assignment" in output and "invented-marker" not in output


def test_synthetic_prefix_does_not_exempt_a_changed_binding(repo: Path) -> None:
    stage(repo, ".github/workflows/verify.yml", b"  AURUM_API_TOKEN: synthetic-modified-value\n")
    output = check(repo, 1)
    assert "sensitive assignment" in output and "synthetic-modified-value" not in output


def test_many_empty_fields_cannot_hide_a_later_literal(repo: Path) -> None:
    empty = b'{"token": null, "password": ""},'
    stage(repo, "long.json", b"[" + empty * 15000 + b'{"accessToken":"invented-marker"}]')
    output = check(repo, 1)
    assert "sensitive assignment at line 1" in output and "invented-marker" not in output


def test_new_private_formats_are_ignored_and_detected_when_force_added(repo: Path) -> None:
    paths = [
        "dev.env",
        "frontend/dev.env",
        "archive/secrets.json",
        "local/credentials.json",
        "secrets.yaml",
        "archive/secrets.yml",
        "archive/secrets.toml",
        "id_dsa",
        "local/key.ppk",
    ]
    ignored = subprocess.check_output(["git", "check-ignore", "--no-index", "--", *paths], cwd=repo)
    assert set(ignored.decode().splitlines()) == set(paths)
    for path in paths:
        stage(repo, path, b"{}")
    output = check(repo, 1)
    assert output.count("private filename") == len(paths)
    assert all(path not in output for path in paths)


def test_missing_index_object_fails_without_exposing_name(repo: Path) -> None:
    length = len(
        subprocess.check_output(["git", "hash-object", "--stdin"], input=b"", cwd=repo).strip()
    )
    subprocess.run(
        ["git", "update-index", "--add", "--cacheinfo", "100644", "a" * length, "missing.txt"],
        cwd=repo,
        check=True,
    )
    output = check(repo, 1)
    assert "incomplete" in output and "missing.txt" not in output and "Traceback" not in output


def test_large_or_binary_files_require_review_and_do_not_hide_later_findings(repo: Path) -> None:
    stage(repo, "a.bin", b"x" * (2 * 1024 * 1024 + 1))
    stage(repo, "b.bin", b"prefix\0suffix")
    stage(repo, "c.conf", b'TOKEN="synthetic-marker"\n')
    output = check(repo, 1)
    assert "over 2 MiB" in output and "binary" in output and "review: 3" in output
    assert "sensitive assignment" in output and "synthetic-marker" not in output


def test_protected_name_in_symlink_target_is_never_followed(repo: Path) -> None:
    (repo / "link").symlink_to("never-open-this.txt")
    subprocess.run(["git", "add", "--", "link"], cwd=repo, check=True)
    output = check(repo, 1)
    assert "non-regular" in output and "never-open-this" not in output


def test_conflicted_file_requires_review(repo: Path) -> None:
    stage(repo, "draft.md", b"synthetic")
    oid = subprocess.check_output(["git", "rev-parse", ":draft.md"], cwd=repo).strip()
    subprocess.run(["git", "update-index", "--force-remove", "draft.md"], cwd=repo, check=True)
    subprocess.run(
        ["git", "update-index", "--index-info"],
        cwd=repo,
        input=b"100644 " + oid + b" 2\tdraft.md\n",
        check=True,
    )
    assert "unresolved index conflict" in check(repo, 1)


def test_outside_repository_fails_without_a_traceback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for key in tuple(os.environ):
        if key.startswith("GIT_"):
            monkeypatch.delenv(key)
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    output = check(tmp_path, 1)
    assert "incomplete" in output and "Traceback" not in output

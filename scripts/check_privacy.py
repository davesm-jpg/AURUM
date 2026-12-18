"""Check the current Git index locally without printing file contents or names."""

import re
import subprocess
import sys
from hashlib import sha256
from pathlib import PurePosixPath
from typing import IO

MAX_BYTES = 2 * 1024 * 1024
PRIVATE_NAMES = {
    ".env",
    ".envrc",
    ".netrc",
    ".npmrc",
    ".pypirc",
    "credentials.json",
    "secrets.json",
    "secrets.yaml",
    "secrets.yml",
    "secrets.toml",
    "id_rsa",
    "id_dsa",
    "id_ecdsa",
    "id_ed25519",
}
PRIVATE_SUFFIXES = (
    ".env",
    ".ppk",
    ".pem",
    ".key",
    ".p8",
    ".p12",
    ".pfx",
    ".jks",
    ".keystore",
    ".csv",
    ".csv.gz",
    ".csv.zst",
    ".tsv",
    ".tsv.gz",
    ".tsv.zst",
    ".dbn",
    ".dbn.zst",
    ".parquet",
    ".db",
    ".db-journal",
    ".db-shm",
    ".db-wal",
)
PATTERNS = {
    "private key": rb"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----",
    "GitHub token": rb"\b(?:gh[pousr]_[A-Za-z0-9]{36,255}|github_pat_[A-Za-z0-9_]{75,255})\b",
    "cloud access ID": rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b",
    "credential URL": rb"https?://[^\s/@:]{1,48}:[^\s/@]{8,128}@[\w.-]+",
    "bot token": rb"(?<![0-9])[0-9]{6,14}:[A-Za-z0-9_-]{32,64}(?![A-Za-z0-9_-])",
    "webhook URL": (
        rb"https://(?:canary\.|ptb\.)?discord(?:app)?\.com/api/"
        rb"(?:v[0-9]+/)?webhooks/[0-9]{10,}/[A-Za-z0-9_.-]{30,}"
    ),
    "API key": rb"(?<![A-Za-z0-9])sk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{32,}",
}
CHECKS = {label: re.compile(pattern, re.MULTILINE) for label, pattern in PATTERNS.items()}
CONFIG_SUFFIXES = {
    ".env",
    ".ini",
    ".cfg",
    ".conf",
    ".properties",
    ".sh",
    ".zsh",
    ".bash",
    ".toml",
    ".json",
    ".jsonc",
    ".yaml",
    ".yml",
}
SENSITIVE_KEY = (
    rb"(?:[a-z0-9_.-]+[_.-])?(?:password|token|api[_-]?key|private[_-]?key|webhook|"
    rb"client[_-]?secret|access[_-]?token|refresh[_-]?token|secret[_-]?key)"
)
ASSIGNMENT = re.compile(
    rb"^[ \t]*(?:export[ \t]+|-[ \t]+)?[\"']?" + SENSITIVE_KEY + rb"[\"']?[ \t]*[:=][ \t]*",
    re.IGNORECASE | re.MULTILINE,
)
JSON_ASSIGNMENT = re.compile(rb'"' + SENSITIVE_KEY + rb'"[ \t\r\n]*:[ \t\r\n]*', re.IGNORECASE)
FLOW_ASSIGNMENT = re.compile(
    rb"""(?<!\$)[{,][ \t]*["']?""" + SENSITIVE_KEY + rb"""["']?[ \t]*:[ \t]*""", re.IGNORECASE
)
REFERENCE = re.compile(
    rb"\$(?:[a-zA-Z_][a-zA-Z0-9_]*|\{[a-zA-Z_][a-zA-Z0-9_]*(?::-|:\?[^{}]*)?\}"
    rb"|\{\{\s*(?:secrets|env|vars)\.[a-zA-Z_][a-zA-Z0-9_]*\s*\}\})"
)
# One previously reviewed public synthetic fixture. Changing its path or binding
# requires review again. Never exempt a whole directory or a token prefix.
REVIEWED_CI_BINDING = "7e878fc0a7ceeb5e7732bbfd8d5bac6add53ddaaf44e308a78eae59448b08382"


def is_reference_or_empty(value: bytes, *, mapping: bool) -> bool:
    if mapping and re.match(rb"null(?=\s*[,}]|$)", value):
        return True
    if not mapping and (not value or value.startswith(b"#")):
        return True
    if value.startswith((b'"', b"'")):
        closing = value.find(value[:1], 1)
        if closing < 1:
            return False
        rest = value[closing + 1 :]
        value = value[1:closing]
    else:
        reference = REFERENCE.match(value)
        if reference is None:
            return False
        value, rest = reference[0], value[reference.end() :]
    if value and REFERENCE.fullmatch(value) is None:
        return False
    if mapping:
        return not rest.strip() or rest.lstrip().startswith((b",", b"}"))
    return not rest.strip() or bool(re.match(rb"[ \t]+#", rest))


def sensitive_line(path: PurePosixPath, raw: bytes) -> int | None:
    suffix = path.suffix.lower()
    if not path.name.lower().startswith(".env") and suffix not in CONFIG_SUFFIXES:
        return None
    patterns: tuple[re.Pattern[bytes], ...]
    if suffix in {".json", ".jsonc"}:
        patterns = (JSON_ASSIGNMENT,)
    elif suffix in {".yaml", ".yml"}:
        patterns = (ASSIGNMENT, FLOW_ASSIGNMENT)
    else:
        patterns = (ASSIGNMENT,)
    for pattern in patterns:
        for match in pattern.finditer(raw):
            start = match.end()
            # Keep each lookahead bounded on long, minified documents.
            stop = min(start + 1024, len(raw))
            newline = raw.find(b"\n", start, stop)
            end = newline if newline >= 0 else stop
            value = raw[start:end].rstrip()
            if is_reference_or_empty(value, mapping=pattern is not ASSIGNMENT):
                continue
            if (
                path == PurePosixPath(".github/workflows/verify.yml")
                and end - match.start() < 256
                and sha256(raw[match.start() : end].strip()).hexdigest() == REVIEWED_CI_BINDING
            ):
                continue
            return raw.count(b"\n", 0, match.start()) + 1
    return None


def private_path(path: PurePosixPath) -> bool:
    if path == PurePosixPath(".env.example"):
        return False
    name = path.name.lower()
    return (
        path.parts[0].lower() in {"data", "outputs"}
        or any(part.lower() == "secrets" for part in path.parts[:-1])
        or name in PRIVATE_NAMES
        or name.startswith(".env.")
        or name.endswith(PRIVATE_SUFFIXES)
        or ".sqlite" in name
        or name.endswith(".log")
        or ".log." in name
    )


def content_findings(path: PurePosixPath, raw: bytes) -> list[str]:
    result = []
    if b"\0" in raw:
        result.append("binary or wide-character content requires review")
    if path == PurePosixPath(".env.example"):
        for line, value in enumerate(raw.splitlines(), 1):
            entry = value.strip()
            if (
                entry
                and not entry.startswith(b"#")
                and not re.fullmatch(rb"[A-Z_][A-Z_0-9]*=", entry)
            ):
                result.append(f"template requires empty assignments at line {line}")
                break
    line_number = sensitive_line(path, raw)
    if line_number is not None:
        result.append(f"possible sensitive assignment at line {line_number}")
    for label, check in CHECKS.items():
        match = check.search(raw)
        if match:
            line = raw.count(b"\n", 0, match.start()) + 1
            result.append(f"possible {label} at line {line}")
    return result


def read_blob(oid: bytes, request: IO[bytes], response: IO[bytes]) -> bytes | None:
    request.write(b"info " + oid + b"\n")
    request.flush()
    header = response.readline()
    actual, kind, size = header.split()
    if actual != oid or kind != b"blob" or not size.isdigit():
        raise ValueError("unexpected Git object")
    if int(size) > MAX_BYTES:
        return None
    request.write(b"contents " + oid + b"\n")
    request.flush()
    if response.readline() != header:
        raise ValueError("inconsistent Git object")
    raw = response.read(int(size))
    if len(raw) != int(size) or response.read(1) != b"\n":
        raise ValueError("invalid Git object boundary")
    return raw


def check_index() -> int:
    index = subprocess.check_output(
        ["git", "--no-lazy-fetch", "ls-files", "--full-name", "--stage", "-z", "--", ":/"],
        stderr=subprocess.DEVNULL,
    )
    count = flagged = 0
    with subprocess.Popen(
        ["git", "--no-lazy-fetch", "--no-replace-objects", "cat-file", "--batch-command"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    ) as git:
        assert git.stdin is not None and git.stdout is not None
        for entry in index.split(b"\0"):
            if not entry:
                continue
            count += 1
            metadata, name = entry.split(b"\t", 1)
            mode, oid, stage = metadata.split()
            path = PurePosixPath(name.decode("utf-8", "surrogateescape"))
            findings = ["private filename or directory"] if private_path(path) else []
            if stage != b"0":
                findings.append("unresolved index conflict")
            elif mode not in (b"100644", b"100755"):
                findings.append("non-regular index entry requires review")
            else:
                raw = read_blob(oid, git.stdin, git.stdout)
                if raw is None:
                    findings.append("over 2 MiB, contents not checked")
                else:
                    findings.extend(content_findings(path, raw))
            if findings:
                flagged += 1
                # Git's index order identifies files even if names contain secrets.
                print(f"Index entry {count} - " + ", ".join(findings), file=sys.stderr)
        git.stdin.close()
        if git.wait():
            raise ValueError("Git read failed")
    print(f"Index entries checked: {count}. Entries requiring review: {flagged}.")
    return int(bool(flagged))


if __name__ == "__main__":
    try:
        sys.exit(check_index())
    except (OSError, ValueError, subprocess.SubprocessError):
        sys.exit("Privacy check incomplete. Check the repository and Git index locally.")

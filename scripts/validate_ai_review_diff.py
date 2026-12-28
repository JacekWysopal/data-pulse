"""Validate untrusted pull-request diff and metadata inputs before model processing."""

from __future__ import annotations

import json
import os
import re
import shlex
import stat
from pathlib import Path, PurePosixPath

DEFAULT_MAX_BYTES = 262144


class ValidationError(ValueError):
    """Raised when an untrusted review input must be rejected."""


_SENSITIVE_PATTERNS = (
    re.compile(r"(?i)\b(?:postgres(?:ql)?|mysql|mariadb|mongodb(?:\+srv)?|redis):\/\/[^\s/:@]+:[^\s/@]+@"),
    re.compile(r"(?i)\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    re.compile(r"(?i)\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"),
    re.compile(r"(?i)\bsk-ant-[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{20,}"),
    re.compile(r"(?i)-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    re.compile(
        r"(?im)\b(?:[A-Z0-9_]*_)?(?:secret[_-]?access[_-]?key|secret[_-]?key|client[_-]?secret|"
        r"api[_-]?key|access[_-]?token|auth[_-]?token|password|passwd|database[_-]?url|"
        r"monitored[_-]?database[_-]?url|connection[_-]?string)\b\s*[:=]\s*['\"]?"
        r"([A-Za-z0-9/+_.~!$%-]{16,})"
    ),
)

_SECRET_FILE_SUFFIXES = (
    ".kdbx",
    ".p12",
    ".pfx",
    ".pem",
    ".key",
    ".jks",
    ".keystore",
    ".credentials.yaml.7z",
    ".credentials.yml.7z",
)
_SECRET_FILE_NAMES = {
    "credentials",
    ".credentials",
    "credentials.json",
    "credentials.yaml",
    "credentials.yml",
    ".credentials.yaml",
    ".credentials.yml",
    "secrets",
    "secrets.json",
    "secrets.yaml",
    "secrets.yml",
    "secret",
    ".secret",
    ".secrets",
    ".aws/credentials",
    "id_rsa",
    "id_ed25519",
    "id_ecdsa",
    "id_dsa",
    "mcp.json",
    ".mcp.json",
    "mcp.yaml",
    "mcp.yml",
}


def _read_bounded_file(path: Path, root: Path, max_bytes: int) -> bytes:
    if type(max_bytes) is not int or max_bytes <= 0:
        raise ValidationError("invalid input size limit")

    try:
        root_path = root.resolve(strict=True)
        candidate = Path(os.path.abspath(path))
        relative = candidate.relative_to(root_path)
    except (OSError, ValueError, TypeError):
        raise ValidationError("input file is outside the permitted directory") from None

    if not relative.parts:
        raise ValidationError("input must be a regular file")

    current = root_path
    for part in relative.parts:
        current = current / part
        try:
            if current.is_symlink():
                raise ValidationError("input file must not be a symlink")
        except OSError:
            raise ValidationError("input file cannot be inspected") from None

    try:
        file_stat = candidate.lstat()
    except OSError:
        raise ValidationError("input file cannot be read") from None
    if not stat.S_ISREG(file_stat.st_mode):
        raise ValidationError("input must be a regular file")
    if file_stat.st_size > max_bytes:
        raise ValidationError("input exceeds the permitted size")

    try:
        with candidate.open("rb") as input_file:
            content = input_file.read(max_bytes + 1)
    except OSError:
        raise ValidationError("input file cannot be read") from None
    if len(content) > max_bytes:
        raise ValidationError("input exceeds the permitted size")
    return content


def _decode_text(content: bytes) -> str:
    try:
        text = content.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        raise ValidationError("input is not valid UTF-8") from None
    if "\x00" in text:
        raise ValidationError("input contains a NUL byte")
    return text


def _contains_sensitive_pattern(text: str) -> bool:
    return any(pattern.search(text) for pattern in _SENSITIVE_PATTERNS)


def _changed_paths(diff_text: str) -> list[str]:
    paths = []
    has_diff_header = False

    for line in diff_text.splitlines():
        if line.startswith("diff --git "):
            has_diff_header = True
            try:
                paths.extend(shlex.split(line[len("diff --git ") :]))
            except ValueError:
                raise ValidationError("diff contains a malformed file header") from None
        elif line.startswith(("--- ", "+++ ")):
            raw_path = line[4:].split("\t", 1)[0].strip()
            try:
                parsed = shlex.split(raw_path)
            except ValueError:
                raise ValidationError("diff contains a malformed file header") from None
            if parsed:
                paths.append(parsed[0])
        elif line.startswith(("rename from ", "rename to ", "copy from ", "copy to ")):
            paths.append(line.split(" ", 2)[2])

    if not has_diff_header:
        raise ValidationError("input is not a Git diff")
    return paths


def _is_sensitive_path(raw_path: str) -> bool:
    if raw_path == "/dev/null":
        return False

    normalized = raw_path.strip().strip('"').replace("\\", "/")
    if normalized.startswith(("a/", "b/")):
        normalized = normalized[2:]
    parts = [part.casefold() for part in PurePosixPath(normalized).parts if part not in ("", ".", "..")]
    if not parts:
        return False

    basename = parts[-1]
    if any(
        part in {"secret", "secrets", "credentials", ".secret", ".secrets", ".credentials"}
        for part in parts[:-1]
    ):
        return True
    if any(part == ".env" or part.startswith(".env.") for part in parts):
        return True
    if basename in _SECRET_FILE_NAMES or any(basename.endswith(suffix) for suffix in _SECRET_FILE_SUFFIXES):
        return True
    if basename.startswith(".credentials.") or basename.startswith("credentials."):
        return True
    if basename.startswith("secrets.") or basename.startswith("secret."):
        return True
    if any(parts[index : index + 2] == [".aws", "credentials"] for index in range(len(parts) - 1)):
        return True
    return False


def validate_diff(path: Path, root: Path, max_bytes: int = DEFAULT_MAX_BYTES) -> str:
    """Return a strictly validated Git diff or reject it without echoing content."""
    content = _read_bounded_file(Path(path), Path(root), max_bytes)
    diff_text = _decode_text(content)
    if not diff_text.strip():
        raise ValidationError("diff is empty")

    paths = _changed_paths(diff_text)
    if any(_is_sensitive_path(path_name) for path_name in paths):
        raise ValidationError("diff touches a prohibited secret-bearing path")
    if _contains_sensitive_pattern(diff_text):
        raise ValidationError("diff contains a prohibited credential pattern")
    return diff_text


def _unique_json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValidationError("metadata contains duplicate keys")
        result[key] = value
    return result


def validate_metadata(path: Path) -> dict[str, str]:
    """Read an exact title/body JSON object and reject unsafe content."""
    metadata_path = Path(os.path.abspath(path))
    content = _read_bounded_file(metadata_path, metadata_path.parent, DEFAULT_MAX_BYTES)
    text = _decode_text(content)
    try:
        metadata = json.loads(text, object_pairs_hook=_unique_json_object)
    except ValidationError:
        raise
    except (ValueError, TypeError):
        raise ValidationError("metadata is not valid JSON") from None

    if not isinstance(metadata, dict) or set(metadata) != {"title", "body"}:
        raise ValidationError("metadata has an unexpected shape")
    if type(metadata["title"]) is not str or type(metadata["body"]) is not str:
        raise ValidationError("metadata fields must be strings")
    if "\x00" in metadata["title"] or "\x00" in metadata["body"]:
        raise ValidationError("metadata contains a NUL character")
    if not metadata["title"].strip():
        raise ValidationError("metadata title is empty")
    if _contains_sensitive_pattern(metadata["title"]) or _contains_sensitive_pattern(metadata["body"]):
        raise ValidationError("metadata contains a prohibited credential pattern")
    return metadata

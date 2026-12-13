#!/usr/bin/env python3
"""OPSEC zero-leak & modularity gate for public open-source release.

Uses strictly generic structural patterns (private subnets, Tailscale CGNAT/tailnet domains,
personal webmail addresses, macOS/Linux user home paths, plaintext API tokens, and file line caps)
so the scanner itself embeds zero private infrastructure identifiers.
"""
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]

# Upstream SSRF security test fixtures legitimately list RFC1918 / RFC6598 IP literals.
IP_CHECK_EXEMPT_FILES = {
    "tests/url.standalone.test.ts",
    "tests/egress-proxy.standalone.test.ts",
    "packages/backend/src/lib/url.ts",
    "docs/sources.md",
}

GENERIC_PATTERNS: list[tuple[str, re.Pattern[str], bool]] = [
    ("tailnet-domain", re.compile(r"\btail[0-9a-f]{5,}\.ts\.net\b", re.I), False),
    ("macos-user-home", re.compile(r"/Users/[A-Za-z0-9][A-Za-z0-9._-]*"), False),
    ("linux-personal-home", re.compile(r"/home/(?!(?:node|ubuntu|debian|user|runner|app)\b)[A-Za-z0-9][A-Za-z0-9._-]*"), False),
    ("personal-webmail", re.compile(r"\b[A-Za-z0-9._%+-]+@(?:gmail|icloud|qq|163|126|outlook|hotmail)\.com\b", re.I), False),
    ("rfc1918-or-tailscale-ip", re.compile(r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3})\b"), True),
    ("plaintext-api-token", re.compile(r"\b(?:sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"), False),
    ("sshpass-secret", re.compile(r"sshpass\s+-p"), False),
]

AUTHORED_MODULARITY_FILES = [
    "reterminal-gen.py",
    "llm-switch.sh",
    "recover-local.sh",
    "backup-db.sh",
    "scripts/init-env.ts",
    "scripts/verify_clean_repo.py",
    "tests/eink-panels.standalone.test.ts",
    "apps/web/app/components/shell/nav.ts",
    "apps/web/app/routes/more.tsx",
    "packages/backend/src/content/materials.ts",
    "packages/backend/src/jobs/content.ts",
    "packages/backend/src/providers/llm.ts",
    "packages/backend/src/publication/topics.ts",
    "site/models.ts",
    "tests/topic-membership.test.ts",
]

BINARY_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico", ".ttf", ".otf", ".woff", ".woff2"}
FORBIDDEN_FILENAME_RE = re.compile(r"(?:_v2|_old|_backup|_before_|\(1\)|\.bak)", re.I)


def extra_denylist() -> list[re.Pattern[str]]:
    """Optional untracked local denylist via ~/.config/myhot/opsec-denylist.txt or EXTRA_OPSEC_REGEX."""
    patterns: list[re.Pattern[str]] = []
    env_rx = os.environ.get("EXTRA_OPSEC_REGEX", "").strip()
    if env_rx:
        patterns.append(re.compile(env_rx, re.I))
    cfg = pathlib.Path("~/.config/myhot/opsec-denylist.txt").expanduser()
    if cfg.exists():
        for line in cfg.read_text("utf-8").splitlines():
            term = line.strip()
            if term and not term.startswith("#"):
                patterns.append(re.compile(re.escape(term), re.I))
    return patterns


def tracked_and_unignored_files() -> list[pathlib.Path]:
    out = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
        text=True,
    )
    return [ROOT / line for line in out.splitlines() if line.strip() and (ROOT / line).exists()]


def main() -> int:
    failures: list[str] = []
    files = tracked_and_unignored_files()
    extra = extra_denylist()

    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        if rel == ".env" or (rel.startswith(".env.") and rel != ".env.example"):
            failures.append(f"[FORBIDDEN ENV FILE] {rel}")
        if FORBIDDEN_FILENAME_RE.search(path.name):
            failures.append(f"[ANTI-ACCUMULATION VIOLATION] {rel}")
        if path.suffix.lower() in BINARY_SUFFIXES or rel == "scripts/verify_clean_repo.py":
            continue
        try:
            content = path.read_text("utf-8")
        except UnicodeDecodeError:
            continue
        for label, rx, ip_rule in GENERIC_PATTERNS:
            if ip_rule and rel in IP_CHECK_EXEMPT_FILES:
                continue
            for m in rx.finditer(content):
                line_no = content.count("\n", 0, m.start()) + 1
                failures.append(f"[OPSEC:{label}] {rel}:{line_no} matched '{m.group(0)}'")
        for rx in extra:
            for m in rx.finditer(content):
                line_no = content.count("\n", 0, m.start()) + 1
                failures.append(f"[OPSEC:extra-denylist] {rel}:{line_no} matched '{m.group(0)}'")

    for rel in AUTHORED_MODULARITY_FILES:
        p = ROOT / rel
        if not p.exists():
            failures.append(f"[MISSING EXPECTED FILE] {rel}")
            continue
        lines = len(p.read_text("utf-8").splitlines())
        if lines > 500:
            failures.append(f"[MODULARITY > 500 LINES] {rel} has {lines} lines")

    git_meta = subprocess.check_output(
        ["git", "log", "--all", "--format=%H %an <%ae> | %cn <%ce> | %s"],
        cwd=ROOT,
        text=True,
    )
    for label, rx, _ in GENERIC_PATTERNS:
        m = rx.search(git_meta)
        if m:
            failures.append(f"[GIT_COMMIT_META:{label}] matched '{m.group(0)}'")
    for rx in extra:
        m = rx.search(git_meta)
        if m:
            failures.append(f"[GIT_COMMIT_META:extra-denylist] matched '{m.group(0)}'")

    if failures:
        print("✗ Repository OPSEC / Governance scan FAILED:", file=sys.stderr)
        for item in failures:
            print("  -", item, file=sys.stderr)
        return 1

    print(
        f"✓ Clean-repo OPSEC & modularity gate PASSED "
        f"({len(files)} tracked/unignored files, 0 leaks, all {len(AUTHORED_MODULARITY_FILES)} authored/modified source files <= 500 lines)."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

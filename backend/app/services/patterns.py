"""Shared filename classification patterns.

Used by the filesystem scanner (to flag tree nodes) and the file viewer
(to gate content access).  No imports from other app modules — pure logic.
"""
from __future__ import annotations

import re

# ── Protected files ───────────────────────────────────────────────────────────
# Any file whose name matches one of these patterns will have its content
# hidden and its tree row marked with a lock icon.

# Files that look like protected but are safe to show (explicit allow-list).
# These are checked BEFORE the protected patterns.
_SAFE_FILENAMES: frozenset[str] = frozenset({
    ".env.example",
    ".env.sample",
    ".env.template",
    ".env.test",
    ".env.ci",
})

_RAW_PROTECTED: list[str] = [
    r"\.env",                           # exactly ".env"
    r"\.env\..+",                       # .env.local, .env.production, …
    r".+\.pem",                         # TLS / X.509 certificates
    r".+\.key",                         # private keys
    r".+\.p12",                         # PKCS#12 bundles
    r".+\.pfx",                         # PKCS#12 (Windows name)
    r"id_rsa",                          # SSH RSA private key
    r"id_ed25519",                      # SSH Ed25519 private key
    r"id_ecdsa",                        # SSH ECDSA private key
    r"id_dsa",                          # SSH DSA private key
    r"credentials\.json",               # GCP / OAuth credentials
    r"service[-_]account\.json",        # GCP service-account key
    r"secrets\..+",                     # secrets.yaml, secrets.toml, …
    r".*secret.*",                      # anything containing "secret"
    r".*password.*",                    # anything containing "password"
    r".*passwd.*",                      # anything containing "passwd"
    r".*token.*",                       # anything containing "token"
    r".+\.sqlite",                      # SQLite databases
    r".+\.sqlite3",
    r".+\.db",                          # generic database files
]

_PROTECTED: list[re.Pattern[str]] = [
    re.compile(p, re.IGNORECASE) for p in _RAW_PROTECTED
]

# ── Important files ───────────────────────────────────────────────────────────
# Files that are highlighted in the tree view.

_IMPORTANT: frozenset[str] = frozenset({
    # Documentation
    "README.md", "README.rst", "README.txt",
    "CHANGELOG.md", "CHANGELOG.rst", "CHANGELOG.txt",
    "CONTRIBUTING.md", "LICENSE", "LICENSE.md", "LICENSE.txt",
    # Python
    "requirements.txt", "requirements-dev.txt", "requirements-test.txt",
    "setup.py", "setup.cfg", "pyproject.toml", "poetry.lock",
    "Pipfile", "Pipfile.lock",
    # Node / JS / TS
    "package.json", "package-lock.json", "yarn.lock", "pnpm-lock.yaml",
    "tsconfig.json", "jsconfig.json",
    "webpack.config.js", "webpack.config.ts",
    "vite.config.js", "vite.config.ts",
    "rollup.config.js", "rollup.config.ts",
    "babel.config.js", "babel.config.json",
    ".eslintrc.js", ".eslintrc.json", ".eslintrc.yaml",
    ".prettierrc", ".prettierrc.json",
    # Rust / Go / Java / C
    "Cargo.toml", "Cargo.lock",
    "go.mod", "go.sum",
    "pom.xml", "build.gradle", "build.gradle.kts", "settings.gradle",
    "CMakeLists.txt", "Makefile", "makefile", "GNUmakefile",
    # DevOps / containers
    "Dockerfile", "docker-compose.yml", "docker-compose.yaml",
    "Procfile",
    "nginx.conf", "apache.conf",
    ".gitlab-ci.yml", ".travis.yml",
    # Config
    ".env.example", ".env.sample", ".env.template",
    ".gitignore", ".gitattributes", ".gitmodules",
    "renovate.json", ".pre-commit-config.yaml",
})


def is_protected(filename: str) -> bool:
    """Return ``True`` if *filename* matches any protected-file pattern.

    Safe template files like ``.env.example`` are explicitly excluded even
    though they would otherwise match the ``\.env\..+`` pattern.
    """
    name = filename.strip()
    # Safe allow-list takes precedence
    if name.lower() in _SAFE_FILENAMES:
        return False
    for pattern in _PROTECTED:
        if pattern.fullmatch(name):
            return True
    return False


def is_important(filename: str) -> bool:
    """Return ``True`` if *filename* is flagged as an important project file."""
    return filename in _IMPORTANT

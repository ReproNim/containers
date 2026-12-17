"""Tests for scripts/changelog-release

Run with `nox -e test` under scripts/ .
"""
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parent.parent / "changelog-release"
loader = SourceFileLoader("changelog_release", str(SCRIPT))
spec = spec_from_loader(loader.name, loader)
assert spec is not None
cr = module_from_spec(spec)
loader.exec_module(cr)

CHANGELOG = """\
# Changelog

## 1.20261217.0 (2026-12-17)

Over 720 commits since 1.20260903.0.

### New and updated containers

- MRIQC 26.1.1

---

## 1.20260903.0 (2026-09-03)

751 commits since 0.20250527.0.
"""


@pytest.mark.ai_generated
def test_get_release() -> None:
    assert cr.get_release(CHANGELOG) == (
        "1.20261217.0",
        "Over 720 commits since 1.20260903.0.\n\n"
        "### New and updated containers\n\n- MRIQC 26.1.1\n",
    )
    # the last one
    assert cr.get_release(CHANGELOG[CHANGELOG.index("## 1.20260903.0"):]) == (
        "1.20260903.0",
        "751 commits since 0.20250527.0.\n",
    )


@pytest.mark.ai_generated
@pytest.mark.parametrize(
    "changelog,error",
    [
        ("# Changelog\n\nNothing yet\n", "found no"),
        ("## v1.0 (2026-12-17)\n", "is not MAJOR.YYYYMMDD.PATCH"),
        # must not fall through to the prior release
        ("## 1.20261217.0\n\n## 1.20260903.0 (2026-09-03)\n", "topmost heading"),
        ("## 1.20261217.0 (2026-12-17) WiP\n", "topmost heading"),
        ("## 1.20261216.0 (2026-12-17)\n", "is not of the date"),
    ],
)
def test_get_release_errors(changelog: str, error: str) -> None:
    with pytest.raises(ValueError, match=error):
        cr.get_release(changelog)


@pytest.mark.ai_generated
def test_unwrap() -> None:
    assert cr.unwrap(
        "Over 720 commits\nsince 1.0.\n"
        "\n"
        "### New\n"
        "- one\n"
        "  continued,\n"
        "  twice\n"
        "- two\n"
        "  - nested\n"
        "    continued\n"
        "1. numbered\n"
        "   continued\n"
        "\n"
        "```bash\n"
        "kept\n"
        "  as is\n"
        "```\n"
        "after\ncode\n"
    ) == (
        "Over 720 commits since 1.0.\n"
        "\n"
        "### New\n"
        "- one continued, twice\n"
        "- two\n"
        "  - nested continued\n"
        "1. numbered continued\n"
        "\n"
        "```bash\n"
        "kept\n"
        "  as is\n"
        "```\n"
        "after code\n"
    )


@pytest.mark.ai_generated
def test_get_citation_version() -> None:
    assert cr.get_citation_version("title: x\nversion: 1.20261217.0\n") == "1.20261217.0"
    assert cr.get_citation_version('cff-version: 1.2.0\nversion: "1.0"\n') == "1.0"
    with pytest.raises(ValueError):
        cr.get_citation_version("cff-version: 1.2.0\n")


@pytest.mark.ai_generated
def test_repo_changelog() -> None:
    # the changelog we have must always be releasable
    cr.get_release((SCRIPT.parent.parent / "CHANGELOG.md").read_text())

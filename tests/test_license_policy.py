"""Tests for the SBOM licence policy used to keep the project MIT-compatible."""

import json

import license_policy
import pytest


@pytest.mark.parametrize(
    ("expression", "allowed"),
    [
        ("MIT", True),
        ("MIT AND PSF-2.0", True),
        ("LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only", True),
        ("BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0", True),
        ("GPL-3.0-only", False),
        ("MIT AND GPL-3.0-only", False),
        ("AGPL-3.0-or-later", False),
        ("", False),
    ],
)
def test_expressions_are_checked_against_the_policy(expression, allowed):
    assert license_policy.is_allowed(expression) is allowed


def test_classifier_names_and_overrides_are_resolved():
    classifier = {
        "name": "reportlab",
        "licenses": [{"license": {"name": "License :: OSI Approved :: BSD License"}}],
    }
    assert license_policy.component_licence(classifier)[0] == "BSD-3-Clause"
    assert license_policy.component_licence({"name": "ImageHash"})[0] == "BSD-2-Clause"
    assert license_policy.component_licence({"name": "mystery"})[0] == ""


def test_main_fails_on_incompatible_licences_and_writes_notices(tmp_path, capsys):
    sbom = tmp_path / "sbom.json"
    sbom.write_text(
        json.dumps(
            {
                "metadata": {"component": {"name": "domain-intelligence"}},
                "components": [
                    {"name": "good", "version": "1", "licenses": [{"license": {"id": "MIT"}}]},
                    {"name": "bad", "version": "2", "licenses": [{"expression": "GPL-3.0-only"}]},
                ],
            }
        )
    )
    notices = tmp_path / "NOTICES.md"

    status = license_policy.main([str(sbom), "--notices", str(notices), "--set-version", "9.9"])

    assert status == 1
    assert "NO  bad" in capsys.readouterr().out
    assert "| good | 1 | MIT |" in notices.read_text(encoding="utf-8")
    assert json.loads(sbom.read_text())["metadata"]["component"]["version"] == "9.9"

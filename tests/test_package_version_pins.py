"""Schema 0.11.0: a pin may name a third-party Python package.

A campaign record is a lockfile, and a study that runs on a solver outside the
org (discopt, its plugins discopt-doe and discopt-mkm) has to be able to pin it.
Two things stopped that through 0.10.0: a pin's `version` had to be semver,
which Python packages are not (PEP 440: `0.17.1.dev0`), and the import name was
always the pin's name with '-' -> '_', which a plugin installed as a namespace
subpackage (`discopt.doe`) is not. Both are optional additions, so every 0.10.0
record means the same under 0.11.0.
"""

import copy
import json
from pathlib import Path

import pytest

from tcat_data import validate_campaign
from tcat_data.schema import CURRENT_SCHEMA_VERSION

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "campaign-example.json"


def _campaign(*pins, version=None):
    doc = copy.deepcopy(json.loads(EXAMPLE.read_text(encoding="utf-8")))
    if version:
        doc["schema_version"] = version
    doc["spokes"] = list(doc["spokes"]) + list(pins)
    return doc


def _lib(version="0.17.1.dev0", **extra):
    return {"name": "discopt-doe", "kind": "library", "version": version, "digest": "0123abcd", **extra}


@pytest.mark.parametrize("version", [
    "0.17.1.dev0", "0.17.1", "2.0", "1", "2.0a1", "2.0b3", "2.0rc1", "1.4.post2",
    "1.0a1.post2.dev3", "1!3.0", "2026.12.21",
])
def test_a_library_pin_accepts_a_canonical_pep440_version(version):
    assert validate_campaign(_campaign(_lib(version))).ok, validate_campaign(_campaign(_lib(version))).render()


@pytest.mark.parametrize("version", ["0.14.0", "1.0.0-rc.1", "0.1.0-alpha"])
def test_a_semver_version_is_still_accepted(version):
    """Every tcat package is semver, including the pre-release form PEP 440 lacks."""
    assert validate_campaign(_campaign(_lib(version))).ok


@pytest.mark.parametrize("version", [
    "0.17.1.dev0+g1234abc",  # a local label names a build, not a release
    "01.2",                   # leading zero: not the canonical string the installer reports
    "1.0-dev0", "1.0_post1", "1.0.RC1", "v1.0", "1.0.", "", "latest",
])
def test_a_version_that_is_not_canonical_is_refused(version):
    """A pin is compared as the literal string it was written from, so a spelling
    that is not the one the installed package reports could never match."""
    assert not validate_campaign(_campaign(_lib(version))).ok


def test_a_pep440_pin_is_refused_under_the_schema_it_did_not_exist_in():
    """0.10.0 is frozen: what it refused it still refuses."""
    assert not validate_campaign(_campaign(_lib(), version="0.10.0")).ok
    assert validate_campaign(_campaign(_lib("0.17.1"), version="0.10.0")).ok


@pytest.mark.parametrize("name", ["discopt.doe", "discopt.mkm", "discopt", "_private.sub_pkg2"])
def test_a_library_pin_may_name_its_import(name):
    report = validate_campaign(_campaign(_lib(**{"import": name})))
    assert report.ok, report.render()
    assert not report.warnings or all("/import" not in w.pointer for w in report.warnings)


@pytest.mark.parametrize("name", ["discopt-doe", "discopt.", ".doe", "discopt..doe", "2opt", "discopt/doe", ""])
def test_an_import_that_is_not_a_dotted_module_path_is_refused(name):
    assert not validate_campaign(_campaign(_lib(**{"import": name}))).ok


def test_import_did_not_exist_before_0_11_0():
    assert not validate_campaign(_campaign(_lib("0.17.1", **{"import": "discopt.doe"}), version="0.10.0")).ok


@pytest.mark.parametrize("kind", ["tool", "data", None])
def test_import_on_a_pin_that_is_not_a_library_is_a_warning_not_an_error(kind):
    """Nothing reads it there, and a field nobody reads is one its writer thinks
    is working -- but it is not wrong about anything, so it never fails CI."""
    pin = {"name": "tcat-fit", "version": "0.1.0", "digest": "fd0cf215", "import": "tcat_fit"}
    if kind:
        pin["kind"] = kind
    report = validate_campaign(_campaign(pin))
    assert report.ok, report.render()
    assert any(w.pointer.endswith("/import") for w in report.warnings)


def test_the_example_campaign_declares_the_schema_that_ships():
    assert json.loads(EXAMPLE.read_text(encoding="utf-8"))["schema_version"] == CURRENT_SCHEMA_VERSION

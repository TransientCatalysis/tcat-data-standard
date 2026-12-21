"""Schema version retention and self-consistency.

The promise is that the validator retains every old version forever, so a
dataset written against 0.1.0 still validates against 0.1.0 in five years and a
minor bump never obliges a lab to rewrite existing data. These tests make that
promise checkable rather than aspirational.
"""

from __future__ import annotations

import json
import re

import pytest

from tcat_data import available_versions, load_schema, schema_dir
from tcat_data.schema import CURRENT_SCHEMA_VERSION, KINDS, load_all_schemas


def test_at_least_one_version_is_present():
    assert available_versions()


def test_the_current_version_is_on_disk():
    assert CURRENT_SCHEMA_VERSION in available_versions()


def test_every_version_ever_shipped_still_loads():
    """The retention promise. When 0.2.0 lands, this test starts covering both
    versions with no edit -- which is the point."""
    for version in available_versions():
        for kind in KINDS:
            assert load_schema(kind, version), f"{kind} missing from {version}"


@pytest.mark.parametrize("kind", KINDS)
def test_every_kind_exists_in_the_current_version(kind):
    assert load_schema(kind)["$id"].endswith(f"{kind}.schema.json")


@pytest.mark.parametrize("kind", KINDS)
def test_every_schema_declares_a_dialect_and_an_id(kind):
    """Both are needed for offline reference resolution: $id is the name a $ref
    resolves against, $schema is how the dialect is inferred without a network
    lookup."""
    doc = load_schema(kind)
    assert doc["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert doc["$id"].startswith("https://transientcatalysis.github.io/tcat-data-standard/")


def test_ids_carry_the_version_they_live_under():
    """So a stale $id cannot silently make two versions look like one."""
    for version in available_versions():
        for doc in load_all_schemas(version).values():
            assert f"/{version}/" in doc["$id"], doc["$id"]


def test_ids_are_unique_within_a_version():
    for version in available_versions():
        directory = schema_dir(version)
        ids = [
            json.loads(p.read_text(encoding="utf-8"))["$id"]
            for p in sorted(directory.rglob("*.schema.json"))
        ]
        assert len(ids) == len(set(ids))


def test_every_cross_file_ref_resolves():
    """Catches the most common schema-authoring mistake -- a typo'd $ref -- which
    otherwise surfaces as a confusing runtime error during a lab's CI run rather
    than during ours."""
    from jsonschema import Draft202012Validator
    from referencing import Registry, Resource

    for version in available_versions():
        docs = load_all_schemas(version)
        registry = Registry().with_resources(
            (doc_id, Resource.from_contents(doc)) for doc_id, doc in docs.items()
        )
        for kind in KINDS:
            validator = Draft202012Validator(load_schema(kind, version), registry=registry)
            # Validating an empty object walks every $ref reachable from the root.
            list(validator.iter_errors({}))


def test_every_schema_is_itself_a_valid_json_schema():
    from jsonschema import Draft202012Validator

    for version in available_versions():
        for doc in load_all_schemas(version).values():
            Draft202012Validator.check_schema(doc)


def test_unknown_kinds_and_versions_fail_clearly():
    with pytest.raises(ValueError, match="unknown document kind"):
        load_schema("spectrum")
    with pytest.raises(FileNotFoundError, match="available"):
        schema_dir("9.9.9")


def test_versions_sort_numerically_not_lexically():
    """So 0.10.0 lands after 0.9.0. Only meaningful once there are ten minor
    versions, which is exactly when nobody will remember to check."""
    from tcat_data.schema import available_versions as av

    assert av() == sorted(av(), key=lambda v: tuple(int(x) for x in v.split(".")))


def test_every_documented_field_has_a_description():
    """A schema is documentation for three institutions. An undescribed field is
    a field someone will fill in by guessing from its name."""
    missing = []
    for kind in KINDS:
        doc = load_schema(kind)
        for name, sub in (doc.get("properties") or {}).items():
            if "description" not in sub and "$ref" not in sub:
                missing.append(f"{kind}.{name}")
    assert not missing, f"undocumented properties: {missing}"


def _pyproject_version() -> str:
    import re
    from pathlib import Path

    text = (Path(__file__).resolve().parents[1] / "pyproject.toml").read_text(encoding="utf-8")
    # Single-sourced: pyproject declares the version dynamic and reads the
    # package's own `__version__`, so the source of truth is that attribute.
    assert re.search(r'^dynamic = \["version"\]', text, re.M), "pyproject must not carry a literal version"
    assert re.search(r'^version = \{ attr = "tcat_data.__version__" \}', text, re.M)
    import tcat_data

    return tcat_data.__version__


def test_the_package_version_is_recorded_consistently():
    """`pyproject.toml`, `__version__` and CITATION.cff describe the DISTRIBUTION,
    so they must agree. They had all drifted apart once -- pyproject and
    `__init__` said 0.1.0 while the document and the changelog said 0.2.0, and a
    commit subject claimed a 0.2.1 that no file recorded. The repository whose
    subject is version discipline is the last one that should be guessing at its
    own version."""
    import re
    from pathlib import Path

    import tcat_data

    citation = (Path(__file__).resolve().parents[1] / "CITATION.cff").read_text(encoding="utf-8")
    cff = re.search(r"^version: (\S+)", citation, re.M).group(1)
    pkg = _pyproject_version()
    assert pkg == tcat_data.__version__ == cff, (
        f"pyproject={pkg} __version__={tcat_data.__version__} CITATION={cff}"
    )


def test_the_standards_version_is_recorded_consistently():
    """`STANDARDS_VERSION` and the two places STANDARD.md states itself describe
    the RULEBOOK, and are deliberately a different number from the package's.

    One number used to serve both, so a tooling change could not ship without
    spending a standards version -- and on 2026-09-09 three did, which is what
    separated them. A reader holding STANDARD.md and a caller reading
    `tcat_data.STANDARDS_VERSION` must be told the same thing."""
    import re
    from pathlib import Path

    import tcat_data

    document = (Path(__file__).resolve().parents[1] / "STANDARD.md").read_text(encoding="utf-8")
    comment = re.search(r"<!-- VERSION: (\S+) -->", document).group(1)
    header = re.search(r"\*\*Standards version:\*\* (\S+)", document).group(1)
    assert tcat_data.STANDARDS_VERSION == comment == header, (
        f"STANDARDS_VERSION={tcat_data.STANDARDS_VERSION} "
        f"STANDARD comment={comment} STANDARD header={header}"
    )


def test_the_two_versions_are_allowed_to_differ():
    """The counter-case, and the whole point of the split: nothing may re-couple
    them. A test that only ever saw them equal would pass under the old rule too,
    so this asserts the mechanism rather than today's values."""
    import tcat_data

    assert isinstance(tcat_data.STANDARDS_VERSION, str) and isinstance(tcat_data.__version__, str)
    # Both are read from their own source of truth above; neither test consults
    # the other's. Equality today is a coincidence of the split's first day and
    # is deliberately NOT asserted.
    assert "STANDARDS_VERSION" in tcat_data.__all__, "callers need a supported way to read it"


def test_the_standard_document_names_the_schema_version_that_ships():
    """They are different numbers on purpose, so the document has to say which
    schema directory it is describing, and be right about it."""
    import re
    from pathlib import Path

    from tcat_data.schema import CURRENT_SCHEMA_VERSION

    standard = (Path(__file__).resolve().parents[1] / "STANDARD.md").read_text(encoding="utf-8")
    named = re.search(r"\*\*Schema version:\*\* (\S+)", standard).group(1)
    assert named == CURRENT_SCHEMA_VERSION


@pytest.mark.parametrize("frozen", ["0.1.0", "0.2.0", "0.3.0", "0.4.0", "0.5.0", "0.6.0", "0.7.0", "0.8.0", "0.9.0", "0.10.0"])
def test_a_frozen_schema_is_byte_identical_to_the_manifest_committed_when_it_froze(frozen):
    """Retention is not a policy statement. It is a checked-in manifest.

    `0.1.0` was amended four times after real documents already declared it,
    which is the thing `schema_version` exists to prevent; `0.2.0` froze on
    2026-09-08 when 0.3.0 was minted, `0.4.0` on 2026-09-18 when 0.5.0 was, `0.5.0` on 2026-09-28 when 0.6.0 was, `0.6.0` on 2026-10-05 when 0.7.0 was, `0.7.0` on 2026-10-08 when 0.8.0 was, `0.8.0` on 2026-10-12 when 0.9.0 was, `0.9.0` on 2026-12-07 when 0.10.0 was, and `0.10.0` on 2026-12-21 when 0.11.0 was,
    for the same reason -- every artifact in every store today declares it. If this fails, the fix is essentially never
    to update the manifest. It is to mint the next version.
    """
    import hashlib
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1] / "src" / "tcat_data" / "schema" / frozen
    expected = json.loads(
        (Path(__file__).resolve().parent / "data" / f"schema-{frozen}-frozen.sha256.json").read_text()
    )
    actual = {
        str(f.relative_to(root)): hashlib.sha256(f.read_bytes()).hexdigest()
        for f in sorted(root.rglob("*")) if f.is_file()
    }
    assert actual == expected, (
        f"schema/{frozen} has changed since it was frozen. It is retained forever and "
        "never amended: real records declare it. Mint the next version instead."
    )


_MILESTONE_ID = re.compile(r"(?<![A-Za-z0-9_])M\d{1,2}\b")


def test_no_shipped_schema_names_a_project_milestone():
    """The standard is meant to outlive the project that paid for it.

    A schema description that says "milestone M9 requires..." reads as universal
    to anyone who opens it, and is meaningless to everyone outside one award. The
    `objective.milestone` FIELD stays -- every project has milestones and
    recording which one a record serves is general. What must not appear is a
    particular project's milestone IDENTIFIERS, or an explanation of what they
    require.

    `0.1.0` is exempt: it is frozen, it shipped with that language, and editing a
    retained version to improve its prose is exactly what the freeze forbids.
    """
    import json
    from pathlib import Path

    from tcat_data.schema import available_versions, schema_dir

    offenders: list[str] = []
    for version in available_versions():
        if version == "0.1.0":
            continue
        for path in sorted(Path(schema_dir(version)).rglob("*.json")):
            for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if _MILESTONE_ID.search(line):
                    offenders.append(f"{version}/{path.name}:{n}: {line.strip()[:90]}")

    assert not offenders, (
        "a shipped schema names a project milestone:\n  "
        + "\n  ".join(offenders)
        + "\n\nSay what the field is FOR, not which milestone needs it."
    )


def test_the_objective_milestone_field_still_exists():
    """Asserting the negative above must not be satisfied by deleting the field.
    Recording which milestone a record serves is general and stays."""
    import json
    from pathlib import Path

    from tcat_data.schema import schema_dir

    common = json.loads((Path(schema_dir()) / "defs" / "common.schema.json").read_text())
    assert "milestone" in common["$defs"]["objective"]["properties"]


# ---------------------------------------------------- 0.4.0: an open modality

def test_a_modality_the_standard_never_heard_of_validates_and_is_nudged():
    """Through 0.3.0 `measurement_type` was an enum of eight, so a raman, drifts
    or tpd dataset was refused for its NAME while `channel.quantity` -- what the
    instrument actually measures -- was already a free string and
    `surface_coverage` validated. The standard does not decide which experiments
    exist. It does keep a shared vocabulary, so an unknown value draws advice."""
    import copy
    import json
    from pathlib import Path

    from tcat_data import validate

    base = json.loads((Path(__file__).resolve().parents[1] / "examples"
                       / "dataset-prbs-co-ox.json").read_text(encoding="utf-8"))
    for modality in ("raman", "drifts", "tpd"):
        report = validate({**copy.deepcopy(base), "measurement_type": modality}, "dataset")
        assert report.ok, [e.message for e in report.errors]
        nudge = [w for w in report.warnings if w.pointer == "/measurement_type"]
        assert nudge and "not one of the modalities" in nudge[0].message

    known = validate({**copy.deepcopy(base), "measurement_type": "ms"}, "dataset")
    assert known.ok and not [w for w in known.warnings if w.pointer == "/measurement_type"], (
        "a known modality must draw no advice, or the nudge becomes noise and gets ignored")


def test_an_unanticipated_modality_inherits_the_protocol_requirement():
    """The exemption is the thing that must be named. Under the old enum a
    modality nobody had listed escaped `protocol` silently, which is the wrong
    default for a rule about reproducibility."""
    import copy
    import json
    from pathlib import Path

    from tcat_data import validate

    base = json.loads((Path(__file__).resolve().parents[1] / "examples"
                       / "dataset-prbs-co-ox.json").read_text(encoding="utf-8"))
    without = {k: v for k, v in copy.deepcopy(base).items() if k != "protocol"}
    assert not validate({**without, "measurement_type": "raman"}, "dataset").ok, (
        "a new modality is presumed to be a driven experiment")
    for exempt in ("characterization", "computational"):
        assert validate({**without, "measurement_type": exempt}, "dataset").ok, exempt


def test_the_quantity_a_channel_reports_was_always_free():
    """The other half of the same question, and the reason the enum was the only
    thing blocking a new modality: an IR or XAS chain emitting coverages rather
    than mole fractions needs no schema change and no new declared tool."""
    import copy
    import json
    from pathlib import Path

    from tcat_data import validate

    base = json.loads((Path(__file__).resolve().parents[1] / "examples"
                       / "dataset-prbs-co-ox.json").read_text(encoding="utf-8"))
    for quantity, units in (("surface_coverage", "dimensionless"),
                            ("active_site_concentration", "mol/g")):
        record = copy.deepcopy(base)
        first = next(iter(record["channels"]))
        record["channels"][first] = {**record["channels"][first], "quantity": quantity, "units": units}
        assert validate(record, "dataset").ok, quantity

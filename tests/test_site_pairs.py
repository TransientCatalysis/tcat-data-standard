"""Schema 0.10.0: `mechanism.site_pairs`, pair fractions between site types.

A mechanism on several site types needs, for every step that occupies two
sites, the fraction of neighbour pairs of that kind. The field records ordered
pair COUNTS per total site rather than per-site neighbour shares, because
shares balance against each other only when the types have the same
coordination. These tests hold the two rules a pair table must satisfy to
describe any lattice at all -- symmetry and normalisation -- and that the field
exists only from 0.10.0.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from tcat_data import validate_model_spec

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
TWO_SITE = "model-spec-rwgs-two-site.json"


def _example() -> dict:
    return json.loads((EXAMPLES / TWO_SITE).read_text(encoding="utf-8"))


def _with_pairs(pairs) -> dict:
    doc = _example()
    doc["mechanism"]["site_pairs"] = pairs
    return doc


def _messages(report) -> str:
    return " | ".join(f"{p.pointer}: {p.message}" for p in report.errors)


def test_the_two_site_example_validates():
    report = validate_model_spec(_example(), source=TWO_SITE)
    assert report.ok, report.render()


def test_the_two_site_example_declares_the_current_schema():
    from tcat_data.schema import CURRENT_SCHEMA_VERSION

    assert _example()["schema_version"] == CURRENT_SCHEMA_VERSION == "0.10.0"


@pytest.mark.parametrize("f_s", [0.2, 0.5, 0.3])
def test_random_mixing_is_a_valid_pair_table(f_s):
    """c_ab = f_a f_b, the hetero pair given once: sums to f_s^2 + 2 f_s f_h + f_h^2 = 1."""
    f_h = 1.0 - f_s
    doc = _with_pairs([{"sites": ["*s", "*s"], "fraction": f_s * f_s},
                       {"sites": ["*s", "*h"], "fraction": f_s * f_h},
                       {"sites": ["*h", "*h"], "fraction": f_h * f_h}])
    assert validate_model_spec(doc).ok


def test_segregated_types_are_a_valid_pair_table():
    """No contact between the types: c_ss = f_s, c_hh = f_h, c_sh absent (zero)."""
    doc = _with_pairs([{"sites": ["*s", "*s"], "fraction": 0.2},
                       {"sites": ["*h", "*h"], "fraction": 0.8}])
    assert validate_model_spec(doc).ok


def test_both_orders_may_be_given_when_they_agree():
    doc = _with_pairs([{"sites": ["*s", "*s"], "fraction": 0.125},
                       {"sites": ["*s", "*h"], "fraction": 0.125},
                       {"sites": ["*h", "*s"], "fraction": 0.125},
                       {"sites": ["*h", "*h"], "fraction": 0.625}])
    assert validate_model_spec(doc).ok


def test_an_asymmetric_pair_table_is_an_error_naming_both_orders():
    """Every a-b contact is one ordered pair each way. A table with c_sh != c_hs
    is the per-site-share mistake (w(h|s) vs w(s|h) on unequal coordination)."""
    doc = _with_pairs([{"sites": ["*s", "*s"], "fraction": 0.1},
                       {"sites": ["*s", "*h"], "fraction": 0.1},
                       {"sites": ["*h", "*s"], "fraction": 0.1333},
                       {"sites": ["*h", "*h"], "fraction": 0.6667}])
    report = validate_model_spec(doc)
    assert not report.ok
    assert "symmetric" in _messages(report)
    assert "/mechanism/site_pairs/2" in _messages(report)


def test_a_pair_table_that_does_not_sum_to_one_is_an_error():
    """The hetero pair given once counts in both orders: 0.04 + 2(0.16) + 0.5 = 0.86."""
    doc = _with_pairs([{"sites": ["*s", "*s"], "fraction": 0.04},
                       {"sites": ["*s", "*h"], "fraction": 0.16},
                       {"sites": ["*h", "*h"], "fraction": 0.5}])
    report = validate_model_spec(doc)
    assert not report.ok
    assert "sum to 0.86" in _messages(report)


def test_an_unordered_pair_fraction_is_the_mistake_the_sum_catches():
    """Random mixing written as UNORDERED pair fractions (f_s^2, 2 f_s f_h, f_h^2)
    puts both orders into the one hetero entry, which then counts twice: 1.32 at
    0.2/0.8, refused."""
    doc = _with_pairs([{"sites": ["*s", "*s"], "fraction": 0.04},
                       {"sites": ["*s", "*h"], "fraction": 0.32},
                       {"sites": ["*h", "*h"], "fraction": 0.64}])
    report = validate_model_spec(doc)
    assert not report.ok
    assert "sum to 1.32" in _messages(report)


def test_a_pair_naming_an_undeclared_site_is_an_error():
    doc = _with_pairs([{"sites": ["*s", "*t"], "fraction": 0.5},
                       {"sites": ["*s", "*s"], "fraction": 0.0}])
    report = validate_model_spec(doc)
    assert not report.ok
    assert "*t" in _messages(report) and "/mechanism/site_pairs/0/sites" in _messages(report)


def test_an_ordered_pair_given_twice_is_an_error():
    doc = _with_pairs([{"sites": ["*s", "*s"], "fraction": 0.125},
                       {"sites": ["*s", "*s"], "fraction": 0.125},
                       {"sites": ["*s", "*h"], "fraction": 0.125},
                       {"sites": ["*h", "*h"], "fraction": 0.625}])
    report = validate_model_spec(doc)
    assert not report.ok
    assert "given twice" in _messages(report)


@pytest.mark.parametrize("fraction", [-0.1, 1.5])
def test_a_fraction_outside_zero_one_is_a_schema_error(fraction):
    doc = _with_pairs([{"sites": ["*s", "*s"], "fraction": fraction},
                       {"sites": ["*h", "*h"], "fraction": 1.0 - fraction}])
    assert not validate_model_spec(doc).ok


@pytest.mark.parametrize("pair", [["*s"], ["*s", "*h", "*h"]])
def test_a_pair_has_exactly_two_sites(pair):
    doc = _with_pairs([{"sites": pair, "fraction": 1.0}])
    assert not validate_model_spec(doc).ok


def test_the_field_does_not_exist_under_the_frozen_0_9_0():
    """Additive: a 0.9.0 document cannot carry it, so no 0.9.0 record changes meaning."""
    doc = _example()
    doc["schema_version"] = "0.9.0"
    report = validate_model_spec(doc)
    assert not report.ok
    assert any("site_pairs" in p.message for p in report.errors)


def test_every_model_spec_example_without_the_field_also_validates_under_0_9_0():
    """The bump is minor: every other example spec means the same under both versions."""
    for path in sorted(EXAMPLES.glob("model-spec-*.json")):
        if path.name == TWO_SITE:
            continue
        doc = json.loads(path.read_text(encoding="utf-8"))
        old = copy.deepcopy(doc)
        old["schema_version"] = "0.9.0"
        assert validate_model_spec(doc).ok, path.name
        assert validate_model_spec(old).ok, path.name


def test_a_one_site_mechanism_may_omit_the_field():
    doc = json.loads((EXAMPLES / "model-spec-co-ox-reversible.json").read_text(encoding="utf-8"))
    assert "site_pairs" not in doc["mechanism"]
    assert validate_model_spec(doc).ok

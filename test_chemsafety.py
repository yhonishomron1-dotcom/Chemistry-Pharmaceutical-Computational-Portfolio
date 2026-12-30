import pytest
from datetime import date
import chemsafety as c

ASOF = date(2026, 12, 28)

@pytest.fixture(scope="module")
def res(): return c.run(ASOF)

def test_h_parsing_handles_combined_codes():
    assert c.parse_h("H301+H311+H331 H314") == ["H301", "H311", "H314", "H331"]

def test_pictogram_mapping_and_hazard_score():
    h = c.parse_h("H225 H302+H312+H332 H319")
    assert {"GHS02 Flammable", "GHS07 Harmful/irritant"} == set(c.pictograms(h)) and c.hazard_score(h) == 3

def test_ventilation_reduces_exposure_score():
    assert c.exposure_score(2.5, "high", "weekly", "fume_hood") == c.exposure_score(2.5, "high", "weekly", "bench") - 1

def test_register_ranks_highly_toxic_chemicals_above_salt(res):
    r = res["reg"].set_index("name"); assert r.loc["Sodium azide", "H"] == 5 and r.loc["Sodium azide", "level"] in ("High", "Very high") and r.loc["Sodium chloride", "level"] == "Low"
    assert r.loc["Methanol", "risk"] > r.loc["Sodium chloride", "risk"]

def test_segregation_conflicts_detected_and_resolved(res):
    pairs = set(res["seg"].pair); assert {"azide / acid", "acid / base"} <= pairs
    fixed = res["reg"].copy(); fixed.loc[fixed.name.isin(["Sodium azide", "Ammonia solution 25%"]), "cabinet"] = ["Toxics-1" if n == "Sodium azide" else "Bases-1" for n in fixed[fixed.name.isin(["Sodium azide", "Ammonia solution 25%"])].name]
    assert c.segregation_findings(fixed).empty

def test_sds_review_and_capa_rule(res):
    assert "Sodium azide" in set(res["sds"].name) and "Sodium chloride" not in set(res["sds"].name)
    inc = res["inc"]; assert (inc[inc.severity >= 2].capa_id.notna()).all() and inc[inc.severity < 2].capa_id.isna().all()

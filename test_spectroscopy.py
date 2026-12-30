import pytest, spectroscopy as s

@pytest.fixture(scope="module")
def res(): return s.run()

def test_classification_and_clustering(res):
    assert res["acc"] > 0.9 and res["ari"] > 0.5

def test_pca_variance(res):
    assert res["ratio"][:3].sum() > 0.6

def test_pet_carbonyl_band_found_and_assigned(res):
    hits = [(w, a) for w, h, a in res["peaks"]["PET"] if abs(w - 1715) < 15]
    assert hits and "C=O" in hits[0][1]

def test_uvvis_beer_lambert(res):
    uv = res["uv"]
    assert abs(uv["lam_max"] - 520) <= 3 and uv["eps"] == pytest.approx(5.0e4, rel=0.03) and uv["r2"] > 0.999
    assert uv["dev40"] > 3   # stray-light non-linearity visible at high absorbance

import pytest, materials as m

@pytest.fixture(scope="module")
def res(): return m.run()

def test_balanced_classes_and_no_perfect_score(res):
    assert set(res["counts"].values()) == {100}
    assert 0.75 < res["acc"] < 0.995 and res["acc"] > res["dummy"] + 0.4

def test_external_set_is_evaluated_separately(res):
    assert res["cm_ext"].sum() == 160 and res["ext_acc"] > 0.6

def test_anomaly_detection_recall(res):
    assert res["rec"] > 0.6 and res["prec"] > 0.25 and res["rec"] > res["rec_if"]

def test_density_correlates_with_modulus(res):
    assert res["corr"].loc["density", "modulus_GPa"] > 0.3

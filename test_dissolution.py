import numpy as np, pytest, dissolution as d

@pytest.fixture(scope="module")
def res(): return d.run()

def test_f2_identical_is_100_and_known_value():
    a = np.array([30, 50, 70, 85, 95, 98, 99, 100.0]); assert d.f2(a, a)[0] == pytest.approx(100.0)
    assert d.f2(a, a - 10)[0] == pytest.approx(50 * np.log10(100 / np.sqrt(1 + 100)) , rel=0.05)

def test_similarity_decisions(res):
    A, B = res["comp"]; assert A["f2"] >= 50 and A["f2_boot_p5"] >= 50 and B["f2"] < 50

def test_weibull_selected_by_aic(res):
    m = res["models"]; full = {k: v for k, v in m.items() if v["n_points"] == 8}
    assert min(full, key=lambda k: full[k]["aic"]) == "Weibull" and "Korsmeyer-Peppas" not in full

def test_acceptance_stages(res):
    assert res["acc"]["Reference"] == "S1 pass" and res["acc"]["Test B"] == "Fail"

def test_shelf_life_logic(res):
    assert 18 <= res["claim"] <= 36
    t = np.arange(0, 25, 3.0); y = 100 - 0.2 * t + np.random.default_rng(0).normal(0, .3, t.size)
    s = d.shelf_life(t, y, 95.0, cap=48.0); cross = s["grid"][np.where(s["mean"] < 95)[0][0]]
    assert s["shelf"] < cross       # confidence bound reaches the limit before the fitted mean line does

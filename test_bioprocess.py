import pytest, bioprocess as b

@pytest.fixture(scope="module")
def res(): return b.run()

def test_thomas_limits():
    assert b.thomas(0.0, 45, .1, 1.25) < 1e-3 and b.thomas(300.0, 45, .1, 1.25) > 0.999

def test_dbc_fit_recovers_truth_and_rises_with_residence_time(res):
    for x in res["bt"]: assert x["dbc_fit"] == pytest.approx(x["dbc_true"], abs=1.5)
    d = [x["dbc_true"] for x in res["bt"]]; assert d[0] < d[1] < d[2]

def test_resin_ageing_trend_detected(res):
    assert res["reg"].slope < 0 and res["reg"].pvalue < 1e-6 and 40 < res["n80"] < 100

def test_cycle_performance_plausible(res):
    c = res["cyc"]; assert 75 < c.yield_pct.mean() < 96 and c.lrv.mean() == pytest.approx(2.5, abs=.1)

def test_iex_resolution_and_pooling(res):
    i = res["iex"]; assert 0.5 < i["rs_acidic"] < 2.0 and i["pool"]["purity"] >= 0.90
    assert i["pct"][1] == pytest.approx(68, abs=3)

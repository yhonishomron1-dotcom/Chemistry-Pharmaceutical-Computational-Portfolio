import numpy as np, pytest, analytical as a

@pytest.fixture(scope="module")
def res(): return a.run()

def test_peak_area_matches_theory_noise_free():
    y = 50 * a.gauss(a.T, 4.0, a.SIGMA) + 1 + 0.12 * a.T - 0.008 * a.T ** 2
    area = a.process(y)[2]["Analyte"]["area"]
    assert area == pytest.approx(50 * a.SIGMA * np.sqrt(2 * np.pi), rel=0.02)

def test_retention_times_found(res):
    for n, rt in a.PEAKS.items(): assert res["example"]["table"][n]["rt"] == pytest.approx(rt, abs=0.05)

def test_calibration_slope_and_limits(res):
    c = res["cal"]
    assert c["slope"] == pytest.approx(a.SIGMA * np.sqrt(2 * np.pi), rel=0.03)
    assert c["r2"] > 0.999 and 0 < c["lod_reg"] < c["loq_reg"] < 10

def test_precision_and_recovery(res):
    assert res["prec"]["rep_rsd"] < 2.5 and res["prec"]["ip_rsd"] < 3.5
    assert 97 < res["rec"]["mean"] < 103

def test_oos_detection(res):
    b = res["batches"].set_index("batch").status
    assert b["Batch C"] == "OOS" and b["Batch A"] == "Pass" and b["Batch D"].startswith("Pass, within")

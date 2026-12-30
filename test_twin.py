import numpy as np, pytest, twin as t

@pytest.fixture(scope="module")
def out(): return t.run()

def test_design_duty():
    assert t.Q_NOM == pytest.approx(1254.0)

def test_open_loop_matches_analytic_solution(out):
    s = out["clean"]["s"]; k0 = 150 * 60; tt = np.arange(len(s) - k0)
    tss = t.T_IN + t.Q_NOM * 0.75 / (t.F * t.CP)
    ana = tss + (t.SP - tss) * np.exp(-tt / t.TAU)
    assert np.abs(s.true_T.values[k0:] - ana).max() < 0.2

def test_steady_state_energy_balance(out):
    r = out["res"]["capacity"]["m"].iloc[-20:]
    assert r.temp.mean() == pytest.approx(t.T_IN + 0.75 * t.QMAX / (t.F * t.CP), abs=0.3)

def test_no_false_alarms_in_normal_operation(out):
    m = out["res"]["normal"]["m"]
    assert not (m.spc3.any() or m.resid_alert.any() or m.low_alarm.any())

def test_fault_detection_paths(out):
    R = out["res"]
    assert t.first_after(R["efficiency"]["m"], "resid_alert", 150) is not None      # control masks it, energy residual sees it
    assert not R["efficiency"]["m"].low_alarm.any()
    assert t.first_after(R["capacity"]["m"], "spc3", 150) is not None and t.first_after(R["capacity"]["m"], "sat", 150) is not None
    assert t.first_after(R["open_loop_fault"]["m"], "low_alarm", 150) is not None

def test_capability_and_effectiveness(out):
    assert out["res"]["normal"]["cpk"] > 1.33
    assert out["res"]["efficiency"]["heater_effectiveness"] == pytest.approx(0.85, abs=0.03)

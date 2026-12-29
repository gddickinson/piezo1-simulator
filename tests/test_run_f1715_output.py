"""The F1715 runner's printed line carries the failed percolation control."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("run_f1715", ROOT / "scripts" / "run_f1715.py")
run_f1715 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run_f1715)

RES = {"verdict": "V", "route": "r", "firm_null": False, "control_state": "pass",
       "percolation": {"state": "fail"}, "seconds": 1.0}


def test_percolation_state_reaches_printed_line():
    assert "percolation: fail" in run_f1715.summary_line(RES, "x.json")


def test_line_changes_with_percolation_state():
    # able to fail: a line that dropped the state would not differ
    other = dict(RES, percolation={"state": "pass"})
    assert run_f1715.summary_line(RES, "x") != run_f1715.summary_line(other, "x")


def test_main_prints_summary_line(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(run_f1715, "run_f1715", lambda *a: dict(RES))
    monkeypatch.setattr("sys.argv", ["run", "--out", str(tmp_path / "o.json")])
    run_f1715.main()
    assert "percolation: fail" in capsys.readouterr().out

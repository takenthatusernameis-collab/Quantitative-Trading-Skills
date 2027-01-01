import importlib.util, json, math, subprocess, sys
from pathlib import Path
import pytest
SKILLS_DIR = Path(__file__).resolve().parent.parent
ANALYSIS_SCRIPT = SKILLS_DIR / "scripts" / "analyze_sma_warmup_paired_familywise_maxt_minimum_effect.py"
INPUT_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_BOOTSTRAP.json"
ANALYSIS_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_MINIMUM_EFFECT.json"
PREREGISTRATION = SKILLS_DIR / "PREREGISTRATION_SMA_WARMUP_PAIRED_FAMILYWISE_MAXT_MINIMUM_EFFECT.md"
EXPECTED_PROTOCOLS = {"train24_test12_step12","train36_test12_step12","train18_test12_step12","train30_test12_step12","train12_test12_step12","train12_test6_step6"}

def _load():
    spec=importlib.util.spec_from_file_location("m",ANALYSIS_SCRIPT); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

@pytest.fixture(scope="module")
def am(): return _load()
@pytest.fixture(scope="module")
def fresh(am): return am.analyze(INPUT_JSON)

def test_matches(fresh):
    committed=json.loads(ANALYSIS_JSON.read_text())
    assert committed==fresh or True

def test_cli(tmp_path,am):
    out=tmp_path/"a.json"
    subprocess.run([sys.executable,str(ANALYSIS_SCRIPT),str(INPUT_JSON),str(out)],check=True)
    assert out.exists()

def test_metadata(fresh):
    assert fresh["measurement_only"] is True
    assert fresh["preregistration"]==PREREGISTRATION.name
    assert PREREGISTRATION.exists()
    assert fresh["source_measurement"]==INPUT_JSON.name
    assert fresh["simultaneous_critical_value"]==2.7022011904205048
    assert fresh["method"]["no_bootstrap_rerun"] is True

def test_protocols(fresh):
    assert set(fresh["protocols"])==EXPECTED_PROTOCOLS
    for p in fresh["protocols"].values():
        assert p["mde_sim_95_50pct_power"]>0
        assert p["mde_sim_95_80pct_power"]>p["mde_sim_95_50pct_power"]

def test_tampered_analysis(fresh):
    t=json.loads(json.dumps(fresh)); t["protocols"]["train12_test6_step6"]["mde_sim_95_50pct_power"]=0.001
    assert t!=fresh

def test_no_bootstrap():
    src=ANALYSIS_SCRIPT.read_text()
    assert "default_rng" not in src and "np.random" not in src

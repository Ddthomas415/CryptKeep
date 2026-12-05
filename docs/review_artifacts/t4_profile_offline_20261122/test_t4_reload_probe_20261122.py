import pytest
import sqlite3
def test_t4_paper_engine_refuses_corrupt_profile_without_initialising_ledger(tmp_path, monkeypatch):
    """T4 / BA-60: a corrupt user.yaml must raise ConfigLoadError before initialize_account runs."""
    monkeypatch.setenv("CBP_STATE_DIR", str(tmp_path))
    cfg_dir = tmp_path / "runtime" / "config"; cfg_dir.mkdir(parents=True)
    (cfg_dir / "user.yaml").write_text("paper_trading: [unclosed\n")
    (tmp_path / "data").mkdir()
    from services.admin.config_editor import ConfigLoadError
    import importlib
    import services.os.app_paths as ap
    importlib.reload(ap)
    import services.admin.config_editor as ce
    importlib.reload(ce)
    import services.execution.paper_engine as pe
    importlib.reload(pe)
    assert ConfigLoadError is not ce.ConfigLoadError
    with pytest.raises(ce.ConfigLoadError):
        pe.PaperEngine()
    db = tmp_path / "data" / "paper_trading.sqlite"
    if db.exists():
        rows = sqlite3.connect(db).execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
        assert rows == 0, "ledger was initialised from defaults before the profile error"

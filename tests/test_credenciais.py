import json


def test_config_existente_fica_so_para_o_dono(t, tmp_path, monkeypatch):
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"api_id": "1", "api_hash": "h"}))
    cfg.chmod(0o644)
    monkeypatch.setattr(t, "CONFIG_FILE", cfg)
    assert t.load_credentials() == ("1", "h")
    assert cfg.stat().st_mode & 0o777 == 0o600


def test_config_novo_nasce_so_para_o_dono(t, tmp_path, monkeypatch):
    cfg = tmp_path / "config.json"
    monkeypatch.setattr(t, "CONFIG_FILE", cfg)
    respostas = iter(["1", "h"])
    monkeypatch.setattr("builtins.input", lambda *_: next(respostas))
    assert t.load_credentials() == ("1", "h")
    assert cfg.stat().st_mode & 0o777 == 0o600

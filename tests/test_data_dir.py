from pathlib import Path

import telegram_downloader as t


def test_sem_variavel_usa_a_pasta_do_script():
    assert t.resolver_data_dir({}) == Path(t.__file__).parent


def test_variavel_vazia_equivale_a_ausente():
    assert t.resolver_data_dir({"TMD_DATA_DIR": ""}) == Path(t.__file__).parent


def test_variavel_define_o_diretorio():
    assert t.resolver_data_dir({"TMD_DATA_DIR": "/data"}) == Path("/data")


def test_constantes_de_estado_derivam_de_data_dir():
    assert t.CONFIG_FILE == t.DATA_DIR / "config.json"
    assert t.LOG_FILE == t.DATA_DIR / "download_log.json"
    assert t.LOTE_FILE == t.DATA_DIR / "ultimo_lote.json"
    assert t.LOGS_DIR == t.DATA_DIR / "logs"
    assert t.SESSION_NAME == str(t.DATA_DIR / "telegram_session")
    assert t.DESTINOS_FILE == t.DATA_DIR / "ultimos_destinos.json"


def test_arquivos_do_drive_seguem_tmd_data_dir(monkeypatch):
    import importlib
    import google_drive_upload as g
    monkeypatch.setenv("TMD_DATA_DIR", "/data")
    g = importlib.reload(g)
    assert g.TOKEN_FILE == Path("/data/drive_token.json")
    assert g.CREDENTIALS_FILE == Path("/data/drive_credentials.json")
    monkeypatch.delenv("TMD_DATA_DIR")
    g = importlib.reload(g)
    assert g.TOKEN_FILE == Path(g.__file__).parent / "drive_token.json"


def test_arquivos_de_estado_seguem_tmd_data_dir(monkeypatch):
    import importlib
    monkeypatch.setenv("TMD_DATA_DIR", "/data")
    try:
        m = importlib.reload(t)
        assert m.DESTINOS_FILE == Path("/data/ultimos_destinos.json")
        assert m.COURSE_STRUCTURE_FILE == Path("/data/course_structure.json")
    finally:
        monkeypatch.delenv("TMD_DATA_DIR")
        importlib.reload(t)

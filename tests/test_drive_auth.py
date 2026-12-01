from types import SimpleNamespace

import pytest

import google_drive_upload as g


@pytest.fixture
def drive(tmp_path, monkeypatch):
    monkeypatch.setattr(g, "TOKEN_FILE", tmp_path / "drive_token.json")
    monkeypatch.setattr(g, "CREDENTIALS_FILE", tmp_path / "drive_credentials.json")
    monkeypatch.setattr(g, "DOCKERENV", tmp_path / ".dockerenv")
    monkeypatch.setattr(g, "build", lambda *a, **k: object())
    monkeypatch.setattr(g, "AuthorizedSession", lambda creds: object())
    return tmp_path


def test_token_gravado_so_para_o_dono(drive, monkeypatch):
    (drive / "drive_token.json").write_text("{}")
    (drive / "drive_token.json").chmod(0o644)
    creds = SimpleNamespace(valid=True, expired=False, to_json=lambda: '{"x": 1}')
    monkeypatch.setattr(g.Credentials, "from_authorized_user_file", lambda *a: creds)
    assert g.GoogleDriveService().authenticate() is True
    assert (drive / "drive_token.json").stat().st_mode & 0o777 == 0o600


def test_sem_credenciais_mostra_caminho_completo(drive, capsys):
    assert g.GoogleDriveService().authenticate() is False
    assert str(drive / "drive_credentials.json") in capsys.readouterr().out


def test_no_container_nao_tenta_login_pelo_navegador(drive, monkeypatch, capsys):
    (drive / "drive_credentials.json").write_text("{}")
    (drive / ".dockerenv").write_text("")
    monkeypatch.setattr(g.InstalledAppFlow, "from_client_secrets_file",
                        lambda *a, **k: pytest.fail("abriu o fluxo OAuth no container"))
    assert g.GoogleDriveService().authenticate() is False
    assert "fora do container" in capsys.readouterr().out

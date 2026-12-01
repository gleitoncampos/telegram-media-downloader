"""Fluxo interativo do main de ponta a ponta, com Telegram e download falsos."""
import asyncio
from types import SimpleNamespace

import pytest


class ClienteFalso:
    def __init__(self, *a, **k):
        self.desconectado = False

    async def start(self):
        pass

    async def get_me(self):
        return SimpleNamespace(first_name="Teste", username=None)

    async def disconnect(self):
        self.desconectado = True


class MonitorSempreLento:
    def __init__(self, *a, **k):
        self.avisado = False
        self.vazao_bps = 1234.0
        self.aumentos = 0
        self.teto = 1

    def registrar(self, *a):
        pass

    def lento(self):
        return True

    def liberar(self, rodando):
        return False


RESPOSTAS = {
    "Escolha (1-4)": "4",
    "Limite": "todas",
    "Google Drive": "n",
    "outro grupo": "n",
}


@pytest.fixture
def ambiente(t, tmp_path, monkeypatch):
    grupo = SimpleNamespace(id=1, name="G", entity=object())
    perguntas = []
    chamadas = []

    def fake_input(prompt=""):
        perguntas.append(prompt)
        for trecho, resposta in RESPOSTAS.items():
            if trecho in prompt:
                return resposta
        assert "(s/n)" in prompt, f"pergunta inesperada: {prompt!r}"
        return "s"

    async def lista(*a, **k):
        return [grupo]

    async def nada(*a, **k):
        return None

    async def destino():
        return str(tmp_path / "dl")

    async def fake_scan(*a, **k):
        stats = {"total_size": 0, "counts": {"video": 2, "photo": 0, "document": 0}}
        pending = [(i, "video", f"{i}.mp4", tmp_path / "dl" / "G" / f"{i}.mp4", 1) for i in (11, 12)]
        return stats, pending, 0

    async def fake_download(client, entity, message_id, caminho, expected_size, **kw):
        chamadas.append(message_id)
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_bytes(b"x")
        return True

    for nome, valor in {
        "TelegramClient": ClienteFalso,
        "load_credentials": lambda: ("1", "h"),
        "setup_logging": lambda: None,
        "check_cryptg": lambda: True,
        "list_groups": lista,
        "completar_scans_legados": nada,
        "escolher_grupos": lista,
        "pedir_destino": destino,
        "load_course_structure": lambda: None,
        "ask_post_actions": lambda: {"1"},
        "scan_group_media": fake_scan,
        "download_with_retry": fake_download,
        "DESTINOS_FILE": tmp_path / "ultimos_destinos.json",
        "LOTE_FILE": tmp_path / "ultimo_lote.json",
        "DOWNLOAD_DELAY": 0,
    }.items():
        monkeypatch.setattr(t, nome, valor)
    monkeypatch.setattr("builtins.input", fake_input)
    return SimpleNamespace(perguntas=perguntas, chamadas=chamadas)


def test_baixa_o_grupo_e_pergunta_por_outro(t, ambiente):
    asyncio.run(t.main([]))
    assert sorted(ambiente.chamadas) == [11, 12]
    assert len(t.load_download_log()["G"]["downloaded"]) == 2
    assert [g["estado"] for g in t.carregar_lote()["grupos"]] == ["concluido"]
    assert any("outro grupo" in p for p in ambiente.perguntas)


def test_freio_encerra_sem_perguntar_por_outro_grupo(t, ambiente, monkeypatch, capsys):
    monkeypatch.setattr(t, "MonitorVazao", MonitorSempreLento)
    asyncio.run(t.main([]))
    assert ambiente.chamadas == []
    assert not any("outro grupo" in p for p in ambiente.perguntas)
    assert "Interrompido por rate limit" in capsys.readouterr().out


def test_sessao_fica_so_para_o_dono(t, ambiente, tmp_path, monkeypatch):
    sessao = tmp_path / "sess"
    (tmp_path / "sess.session").write_bytes(b"")
    (tmp_path / "sess.session").chmod(0o644)
    monkeypatch.setattr(t, "SESSION_NAME", str(sessao))
    asyncio.run(t.main([]))
    assert (tmp_path / "sess.session").stat().st_mode & 0o777 == 0o600

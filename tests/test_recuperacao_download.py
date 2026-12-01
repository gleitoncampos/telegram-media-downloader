import asyncio
from types import SimpleNamespace


class MonitorRecupera:
    """Freia depois do primeiro download iniciar; libera uma vaga na 3ª consulta."""

    def __init__(self):
        self.avisado = False
        self.vazao_bps = 1234.0
        self.teto = 1
        self.aumentos = 0
        self.consultas_lento = 0
        self.consultas_liberar = []

    def lento(self):
        self.consultas_lento += 1
        return self.consultas_lento > 1

    def liberar(self, rodando):
        self.consultas_liberar.append(rodando)
        if len(self.consultas_liberar) == 3:
            self.teto = 2
            self.aumentos += 1
            return True
        return False


def test_espera_vaga_e_inicia_quando_vazao_volta(t, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(t, "DOWNLOAD_DELAY", 0)
    monkeypatch.setattr(t, "ESPERA_VAGA_S", 0)
    grupo = SimpleNamespace(name="G", entity=object(), id=1)
    monitor = MonitorRecupera()

    async def fake_scan(*a, **k):
        stats = {"total_size": 0, "counts": {"video": 3, "photo": 0, "document": 0}}
        pending = [(i, "video", f"{i}.mp4", tmp_path / f"{i}.mp4", 1) for i in (11, 12, 13)]
        return stats, pending, 0

    chamadas = []
    segundo = asyncio.Event()

    async def fake_download(client, entity, message_id, caminho, expected_size, **kw):
        chamadas.append(message_id)
        if message_id == 11:
            await asyncio.wait_for(segundo.wait(), 2)
        else:
            segundo.set()
        caminho.write_bytes(b"x")
        return True

    monkeypatch.setattr(t, "scan_group_media", fake_scan)
    monkeypatch.setattr(t, "download_with_retry", fake_download)

    asyncio.run(t.download_media_from_group(
        None, grupo, ["video"], None, base_dir=tmp_path, interactive=False, monitor=monitor,
    ))

    assert chamadas[0] == 11 and len(chamadas) == 2
    assert all(r == 1 for r in monitor.consultas_liberar[:3])
    log = t.load_download_log()
    assert len(log["G"]["downloaded"]) == 2
    assert log["G"]["failed"] == {}
    assert log["G"]["scan"]["pendentes"] == 1
    assert "libero mais 1 download" in capsys.readouterr().out

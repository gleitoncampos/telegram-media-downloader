class MonitorFalso:
    def __init__(self):
        self.chamadas = []

    def registrar(self, delta_bytes, ativos):
        self.chamadas.append((delta_bytes, ativos))


def test_update_envia_delta_ao_monitor(t):
    lp = t.LiveProgress()
    fake = MonitorFalso()
    lp.monitor = fake
    task_id, cb = lp.start("a.mp4")
    cb(1000, 5000)
    cb(3500, 5000)
    assert fake.chamadas == [(1000, 1), (2500, 1)]


def test_nova_tentativa_conta_do_zero(t):
    lp = t.LiveProgress()
    fake = MonitorFalso()
    lp.monitor = fake
    task_id, cb = lp.start("a.mp4")
    cb(1000, 5000)
    lp.finish(task_id)
    task_id, cb = lp.start("a.mp4")
    cb(400, 5000)
    assert fake.chamadas[-1] == (400, 1)


def test_total_zero_ainda_conta_bytes(t):
    lp = t.LiveProgress()
    fake = MonitorFalso()
    lp.monitor = fake
    task_id, cb = lp.start("a.mp4")
    cb(700, 0)
    assert fake.chamadas == [(700, 1)]


def test_sem_monitor_nao_quebra(t):
    lp = t.LiveProgress()
    task_id, cb = lp.start("a.mp4")
    cb(10, 100)


def test_bloco_termina_com_a_linha_do_freio(t):
    lp = t.LiveProgress()
    lp.monitor = t.MonitorVazao()
    lp.start("a.mp4")
    linhas = lp._linhas(120)
    assert len(linhas) == 2
    assert linhas[-1].startswith("  Freio:")


def test_sem_monitor_nao_tem_linha_do_freio(t):
    lp = t.LiveProgress()
    lp.start("a.mp4")
    assert len(lp._linhas(120)) == 1


def test_velocidade_do_arquivo_e_a_media_real_com_rajadas(t, monkeypatch):
    # padrão medido em 05/12: 16 pedaços de 256 KB a cada 0,18 s, depois ~11,5 s parado
    relogio = [1000.0]
    monkeypatch.setattr(t.time, "time", lambda: relogio[0])
    lp = t.LiveProgress()
    task_id, cb = lp.start("a.mp4")
    total, atual = 10**9, 0
    while relogio[0] < 1000 + 300:
        for _ in range(16):
            relogio[0] += 0.18
            atual += 262144
            cb(atual, total)
        relogio[0] += 11.5
    janela = lp.JANELA_VELOCIDADE_S
    real = atual / (relogio[0] - 1000)
    vista = lp._velocidade(lp.active[task_id], relogio[0])
    assert janela == t.MonitorVazao.JANELA_RECUPERACAO_S
    assert abs(vista - real) / real < 0.1


def test_velocidade_cai_durante_a_pausa(t, monkeypatch):
    relogio = [0.0]
    monkeypatch.setattr(t.time, "time", lambda: relogio[0])
    lp = t.LiveProgress()
    task_id, cb = lp.start("a.mp4")
    for i in range(1, 11):
        relogio[0] = i
        cb(i * 100_000, 10**9)
    antes = lp._velocidade(lp.active[task_id], relogio[0])
    assert lp._velocidade(lp.active[task_id], relogio[0] + 10) < antes / 1.5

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

class Relogio:
    agora = 0.0

    def __call__(self):
        return self.agora


def alimentar(m, relogio, minutos, bps, ativos):
    for _ in range(int(minutos * 6)):
        relogio.agora += 10
        m.registrar(int(bps * 10), ativos)


def novo(t):
    relogio = Relogio()
    m = t.MonitorVazao(limite_bps=500_000, janela_s=600, min_ativos=5, relogio=relogio,
                       limite_recuperacao_bps=800_000)
    return m, relogio


def test_vazao_alta_nunca_dispara(t):
    m, relogio = novo(t)
    alimentar(m, relogio, 15, 2_000_000, 10)
    assert m.lento() is False


def test_vazao_baixa_dispara_apos_janela(t):
    m, relogio = novo(t)
    alimentar(m, relogio, 11, 30_000, 10)
    assert m.lento() is True
    assert m.vazao_bps < 500_000


def test_antes_da_janela_nao_dispara(t):
    m, relogio = novo(t)
    alimentar(m, relogio, 9, 30_000, 10)
    assert m.lento() is False


def test_poucos_ativos_nunca_dispara(t):
    m, relogio = novo(t)
    alimentar(m, relogio, 15, 30_000, 3)
    assert m.lento() is False


def test_buracos_sem_ativos_nao_contam(t):
    m, relogio = novo(t)
    alimentar(m, relogio, 6, 2_000_000, 10)
    relogio.agora += 5 * 60
    alimentar(m, relogio, 2, 2_000_000, 10)
    assert m.lento() is False


def test_lento_sozinho_nao_encerra_freio(t):
    m, relogio = novo(t)
    alimentar(m, relogio, 11, 30_000, 10)
    assert m.lento() is True
    alimentar(m, relogio, 5, 5_000_000, 10)
    assert m.lento() is True


def freado(t):
    m, relogio = novo(t)
    alimentar(m, relogio, 11, 30_000, 5)
    assert m.lento() is True
    return m, relogio


def test_disparo_fixa_teto_nos_ativos(t):
    m, _ = freado(t)
    assert m.teto == 5


def test_download_que_termina_nao_abre_vaga(t):
    m, relogio = freado(t)
    alimentar(m, relogio, 2, 30_000, 4)
    assert m.liberar(4) is False
    assert m.teto == 4


def test_vazao_voltou_libera_um_por_vez(t):
    m, relogio = freado(t)
    alimentar(m, relogio, 2, 900_000, 3)
    assert m.liberar(3) is True
    assert m.teto == 4
    assert m.liberar(4) is False


def test_vazao_abaixo_do_limite_de_recuperacao_nao_libera(t):
    m, relogio = freado(t)
    alimentar(m, relogio, 2, 700_000, 3)
    assert m.liberar(3) is False
    assert m.teto == 3


def test_reavalia_no_maximo_a_cada_60s(t):
    m, relogio = freado(t)
    alimentar(m, relogio, 2, 900_000, 3)
    assert m.liberar(3) is True
    alimentar(m, relogio, 0.5, 900_000, 4)
    assert m.liberar(4) is False
    alimentar(m, relogio, 0.5, 900_000, 4)
    assert m.liberar(4) is True
    assert m.teto == 5 or m.teto is None


def test_teto_no_maximo_encerra_freio(t):
    m, relogio = freado(t)
    alimentar(m, relogio, 2, 900_000, 3)
    assert m.liberar(3) is True
    alimentar(m, relogio, 1, 900_000, 4)
    assert m.liberar(4) is True
    assert m.teto is None
    assert m.lento() is False


def test_apos_encerrar_redeteccao_exige_janela_nova(t):
    m, relogio = freado(t)
    alimentar(m, relogio, 2, 900_000, 3)
    m.liberar(3)
    alimentar(m, relogio, 1, 900_000, 4)
    m.liberar(4)
    alimentar(m, relogio, 5, 30_000, 5)
    assert m.lento() is False


def test_um_ativo_lento_nao_libera(t):
    m, relogio = freado(t)
    alimentar(m, relogio, 2, 300_000, 1)
    assert m.liberar(1) is False


def test_sem_ativos_e_vazao_baixa_mantem_um_download(t):
    m, relogio = freado(t)
    alimentar(m, relogio, 2, 30_000, 1)
    assert m.liberar(0) is True
    assert m.teto == 1
    assert m.liberar(1) is False


def test_sem_ativos_e_vazao_boa_sobe_acima_do_piso_mesmo_apos_pausa(t):
    m, relogio = freado(t)
    alimentar(m, relogio, 2, 900_000, 1)
    relogio.agora += 600
    assert m.liberar(0) is True
    assert m.teto == 2
    assert m.liberar(0) is True


def test_linha_antes_da_janela_diz_medindo(t):
    m, relogio = novo(t)
    alimentar(m, relogio, 3, 30_000, 10)
    assert "medindo" in m.linha_status(10)


def test_linha_mostra_a_mesma_vazao_que_dispara_o_freio(t):
    m, relogio = novo(t)
    alimentar(m, relogio, 8, 300_000, 10)
    alimentar(m, relogio, 3, 2_000_000, 3)
    linha = m.linha_status(3)
    assert m.lento() is True
    assert f"{m.vazao_bps / 1024 / 1024:.2f} MB/s" in linha
    assert "média 10 min" in linha


def test_linha_freado_mostra_a_mesma_vazao_da_recuperacao(t):
    m, relogio = novo(t)
    alimentar(m, relogio, 11, 30_000, 10)
    assert m.lento() is True
    alimentar(m, relogio, 2, 700_000, 3)
    linha = m.linha_status(3)
    m.liberar(3)
    assert f"{m.vazao_bps / 1024 / 1024:.2f} MB/s" in linha
    assert "média 2 min" in linha and "teto 3" in linha

"""Sensibilidade ao v (cálculo próprio), estabilidade dos pesos e trade-offs ([B], Tabelas 3 a 5)."""
import math

import pytest
from conftest import confere, diferencas

from vikor_sad import Problema, vikor
from vikor_sad.sensitivity import (estabilidade_peso, estabilidade_pesos, eventos_v, pesos_de_tradeoffs,
                                   reavaliar_com_tradeoffs, segmentos_v, tradeoffs, varredura_v)

NOMES = ("A1", "A2", "A3", "A4", "A5", "A6")
FOLGA = 0.0015    # [B] varreu o peso em grade desconhecida; diferenças de até 0,0015 são esperadas


def confere_com_folga(calc, pub):
    return confere(calc, pub) or abs(calc - float(pub)) <= 0.5 * 10 ** -(len(pub.split(".")[1])) + FOLGA


# ---- sensibilidade ao v ----------------------------------------------------------------------

def test_q_e_linear_em_v(drina):
    p = drina["W4"]
    q0, q1, q3 = vikor(p, v=0.0).Q, vikor(p, v=1.0).Q, vikor(p, v=0.3).Q
    for a, b, c in zip(q0, q1, q3):
        assert c == pytest.approx(0.7 * a + 0.3 * b, abs=1e-12)


@pytest.mark.parametrize("pesos", ["W1", "W2", "W3", "W4", "W5"])
def test_segmentos_cobrem_0_a_1_e_conferem_com_o_vikor(drina, pesos):
    p = drina[pesos]
    segs = segmentos_v(p)
    assert segs[0].v_ini == 0.0 and segs[-1].v_fim == 1.0
    for a, b in zip(segs, segs[1:]):
        assert a.v_fim == b.v_ini
    for s in segs:
        r = vikor(p, v=(s.v_ini + s.v_fim) / 2)
        assert (r.ranking_Q, r.c1, r.c2, r.conjunto) == (s.ranking, s.c1, s.c2, s.conjunto)


def test_w1_a5_lidera_em_todo_v_e_c1_falha_a_partir_de_v_exato(drina):
    p = drina["W1"]
    segs = segmentos_v(p)
    assert all(NOMES[s.lider] == "A5" for s in segs)
    # C1 falha quando Q(A3) - Q(A5) < DQ; Q(A5) = 0 em todo v nesta matriz
    q0, q1 = vikor(p, v=0.0).Q, vikor(p, v=1.0).Q
    esperado = (q0[2] - 0.2) / (q0[2] - q1[2])
    primeiro_sem_c1 = next(s for s in segs if not s.c1)
    assert primeiro_sem_c1.v_ini == pytest.approx(esperado, abs=1e-12)
    assert esperado == pytest.approx(0.8034, abs=5e-5)         # ~0,80, não 0,81
    assert segs[0].c1 and segs[0].conjunto == (4,)


def test_w4_a5_e_a3_trocam_de_posicao_em_v_exato(drina):
    p = drina["W4"]
    q0, q1 = vikor(p, v=0.0).Q, vikor(p, v=1.0).Q
    d0, d1 = q0[4] - q0[2], q1[4] - q1[2]                       # Q(A5) - Q(A3)
    esperado = d0 / (d0 - d1)
    assert esperado == pytest.approx(0.4654, abs=5e-5)
    ev = [e for e in eventos_v(segmentos_v(p)) if e["lider_mudou"]]
    assert len(ev) == 1
    assert ev[0]["v"] == pytest.approx(esperado, abs=1e-12)
    assert (NOMES[ev[0]["lider_antes"]], NOMES[ev[0]["lider_depois"]]) == ("A5", "A3")


def test_v_meio_cai_na_faixa_em_que_a3_lidera_em_w4(drina):
    seg = next(s for s in segmentos_v(drina["W4"]) if s.v_ini <= 0.5 <= s.v_fim)
    assert NOMES[seg.lider] == "A3" and not seg.c1


def test_alpinista_a2_lidera_em_todo_v(alpinista):
    segs = segmentos_v(alpinista["f"])
    assert all(s.lider == 1 for s in segs)
    assert eventos_v(segs) == [] or not any(e["lider_mudou"] for e in eventos_v(segs))


def test_varredura_v_tem_grade_uniforme(drina):
    grade = varredura_v(drina["W1"], passos=20)
    assert len(grade) == 21 and grade[0][0] == 0.0 and grade[-1][0] == 1.0
    assert grade[10][1].Q == vikor(drina["W1"], v=0.5).Q


# ---- estabilidade de pesos: Tabela 3 de [B] --------------------------------------------------------

@pytest.mark.parametrize("pesos", ["W1", "W4"])
def test_tabela_3_estabilidade_confere(drina, referencias, pesos):
    ref = referencias["drina_estabilidade_pesos"][pesos]
    intervalos = estabilidade_pesos(drina[pesos], modo=ref["modo"])
    fora = []
    for i, iv in enumerate(intervalos):
        if not confere_com_folga(iv.w_inf, ref["w_inf"][i]):
            fora.append((i, "inf", iv.w_inf, ref["w_inf"][i]))
        if not confere_com_folga(iv.w_sup, ref["w_sup"][i]):
            fora.append((i, "sup", iv.w_sup, ref["w_sup"][i]))
    assert fora == []


def test_modo_errado_nao_reproduz_a_tabela_3_de_w4(drina, referencias):
    """[B] não declara a definição de estabilidade: W4 só confere com o modo "lider"."""
    ref = referencias["drina_estabilidade_pesos"]["W4"]
    iv = estabilidade_pesos(drina["W4"], modo="conjunto")
    assert any(not confere_com_folga(x.w_sup, ref["w_sup"][i]) for i, x in enumerate(iv))


def test_fronteira_e_exata_dentro_estavel_fora_muda(drina):
    p = drina["W1"]
    iv = estabilidade_peso(p, 0, "conjunto")
    base = vikor(p).conjunto
    for delta, mesmo in ((-1e-6, True), (+1e-6, False)):
        w_novo = iv.w_sup + delta
        lam = w_novo / iv.peso_inicial
        phi = (1 - w_novo) / (1 - iv.peso_inicial)
        pesos = [w_novo] + [phi * w for w in [1 / 8] * 7]
        r = vikor(Problema(matriz=p.matriz, tipos=p.tipos, pesos=pesos), normalizar_pesos=False)
        assert (r.conjunto == base) is mesmo


def test_estabilidade_entradas_invalidas(drina):
    with pytest.raises(ValueError):
        estabilidade_peso(drina["W1"], 0, modo="nenhum")
    with pytest.raises(ValueError):
        estabilidade_peso(drina["W1"], 99)
    unico = Problema(matriz=[[1, 2, 3]], tipos=["beneficio"], pesos=[1])
    with pytest.raises(ValueError):
        estabilidade_peso(unico, 0)


# ---- estabilidade de pesos: alpinista ([A] p. 452) -------------------------------------------------

def _faixa(alpinista, i, **kw):
    iv = estabilidade_peso(alpinista["f"], i, **kw)
    return iv.w_inf, iv.w_sup


@pytest.mark.parametrize("i,chave", [(0, "w1"), (1, "w2")])
def test_alpinista_a2_em_primeiro_confere(alpinista, referencias, i, chave):
    lo, hi = _faixa(alpinista, i, modo="lider")
    pub = referencias["alpinista_estabilidade_pesos"]["a2_em_primeiro"][chave]
    assert confere_com_folga(lo, pub[0]) and confere_com_folga(hi, pub[1])


def test_alpinista_solucao_unica_valores_calculados(alpinista):
    """Valores que o algoritmo como impresso produz (DQ = 0,5)."""
    lo, hi = _faixa(alpinista, 0, modo="conjunto")
    assert (lo, hi) == (pytest.approx(0.4488, abs=1e-3), pytest.approx(0.5645, abs=1e-3))


@pytest.mark.xfail(strict=True, reason="Divergência conhecida: intervalo de solução única do alpinista (notas, item 1)")
def test_alpinista_solucao_unica_confere_com_o_publicado(alpinista, referencias):
    lo, hi = _faixa(alpinista, 0, modo="conjunto")
    pub = referencias["alpinista_estabilidade_pesos"]["solucao_unica"]["w1"]
    assert confere_com_folga(lo, pub[0]) and confere_com_folga(hi, pub[1])


def test_alpinista_com_dq_025_fica_perto_do_publicado_mas_nao_igual(alpinista):
    lo, hi = _faixa(alpinista, 0, modo="conjunto", dq=0.25)
    assert abs(lo - 0.415) < 0.003 and abs(hi - 0.630) < 0.003
    assert abs(lo - 0.415) > 0.0005 or abs(hi - 0.630) > 0.0005


# ---- trade-offs: Tabelas 4 e 5 de [B] ---------------------------------------------------------------

@pytest.mark.parametrize("pesos", ["W1", "W4"])
def test_tabela_4_tradeoffs_do_criterio_2(drina, referencias, pesos):
    tr = tradeoffs(drina[pesos], 1)
    assert diferencas(tr, referencias["drina_tradeoffs_tr2k"][pesos]) == []
    assert tr[1] == 1.0


def test_tradeoff_de_criterio_constante_e_infinito():
    p = Problema(matriz=[[1, 2, 3], [5, 5, 5]], tipos=["beneficio", "beneficio"], pesos=[1, 1])
    assert tradeoffs(p, 0)[1] == math.inf
    with pytest.raises(ValueError):
        tradeoffs(p, 1)


def test_tabela_5_novos_pesos_a_partir_dos_tradeoffs_do_decisor(drina, referencias):
    ref = referencias["drina_tradeoffs_decisor"]
    pesos = pesos_de_tradeoffs(drina["W1"], 1, tuple(ref["tr2k"]))
    assert sum(pesos) == pytest.approx(1.0)
    assert diferencas(pesos, ref["pesos_novos"]) == []
    relativos = [w / pesos[1] for w in pesos]
    assert diferencas(relativos, ref["pesos_novos_w2_igual_1"]) == []


def test_formula_impressa_com_tr_ki_nao_reproduz_a_tabela_5(drina, referencias):
    """[B] §2(h) imprime tr_ki; com tr_ki = 1/tr_ik o primeiro peso sai ~2,0 em vez de 0,87."""
    ref = referencias["drina_tradeoffs_decisor"]
    p = drina["W1"]
    D = [max(l) - min(l) for l in p.matriz]
    literal_w1 = D[0] * 1.0 * (1 / ref["tr2k"][0]) / D[1]
    assert literal_w1 == pytest.approx(2.0, abs=0.05)
    assert abs(literal_w1 - 0.87) > 1


def test_reavaliar_com_tradeoffs_leva_a_a5(drina, referencias):
    ref = referencias["drina_tradeoffs_decisor"]
    novo, r = reavaliar_com_tradeoffs(drina["W1"], 1, tuple(ref["tr2k"]))
    assert tuple(NOMES[j] for j in r.ranking_Q) == tuple(ref["ranking"])
    assert r.solucao == tuple(ref["conjunto"])
    assert sum(novo.pesos) == pytest.approx(1.0)


def test_pesos_de_tradeoffs_entradas_invalidas(drina):
    with pytest.raises(ValueError):
        pesos_de_tradeoffs(drina["W1"], 1, (1, 1))
    with pytest.raises(ValueError):
        pesos_de_tradeoffs(drina["W1"], 1, (1, 1, 1, 1, 1, 1, 1, -1))
    with pytest.raises(ValueError):
        pesos_de_tradeoffs(drina["W1"], 1, (1, 1, 1, 1, 1, 1, 1, math.inf))

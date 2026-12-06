"""Invariâncias do VIKOR e sinais das medidas.

O contraste com o TOPSIS vetorial e as identidades de PROMETHEE e ELECTRE II
ficam em test_benchmarks.py, porque dependem de benchmarks.py.
"""
import random

import pytest

from vikor_sad import Problema, vikor

SEMENTE = 20260
MEDIDAS = ("S", "R", "Q")


def casos(alpinista, drina):
    """Alpinista e Drina com todos os conjuntos de pesos."""
    return [alpinista["f"]] + list(drina.values())


def transformar(p, afins, trocar_sinal=False):
    """Aplica f -> a*f + b por critério; com a < 0 troca o tipo para manter o significado."""
    matriz, tipos = [], []
    for linha, tipo, (a, b) in zip(p.matriz, p.tipos, afins):
        matriz.append([a * x + b for x in linha])
        if a < 0:
            tipos.append("custo" if tipo == "beneficio" else "beneficio")
        else:
            tipos.append(tipo)
    return Problema(matriz=matriz, tipos=tipos, pesos=p.pesos,
                    alternativas=p.alternativas, criterios=p.criterios)


def iguais(r1, r2, tol=1e-9):
    return all(abs(x - y) <= tol for m in MEDIDAS for x, y in zip(getattr(r1, m), getattr(r2, m)))


# ---- invariância a transformações lineares nas unidades --------------------------------------

def test_transformacao_positiva_nao_altera_s_r_q(alpinista, drina):
    rnd = random.Random(SEMENTE)
    for p in casos(alpinista, drina):
        for _ in range(5):
            afins = [(rnd.uniform(0.01, 100), rnd.uniform(-1000, 1000)) for _ in range(p.n_criterios)]
            base, mudado = vikor(p), vikor(transformar(p, afins))
            assert iguais(base, mudado, tol=1e-7)
            assert base.conjunto == mudado.conjunto


def test_exemplo_do_artigo_phi_igual_f(alpinista):
    """[A] §5: phi1 = f1 + 5 e phi2 = f2/1000 - 1."""
    assert iguais(vikor(alpinista["f"]), vikor(alpinista["phi"]))


def test_inverter_sinal_e_trocar_o_tipo_nao_altera_o_resultado(alpinista, drina):
    for p in casos(alpinista, drina):
        afins = [(-1.0, 0.0)] * p.n_criterios
        assert iguais(vikor(p), vikor(transformar(p, afins)))


def test_escala_dos_pesos_nao_importa_com_normalizacao(drina):
    p = drina["W4"]
    dobrado = Problema(matriz=p.matriz, tipos=p.tipos, pesos=[7 * w for w in p.pesos],
                       alternativas=p.alternativas, criterios=p.criterios)
    assert iguais(vikor(p), vikor(dobrado))


def test_ordem_das_alternativas_nao_muda_o_resultado(drina):
    p = drina["W3"]
    ordem = [3, 0, 5, 2, 1, 4]
    embaralhado = Problema(matriz=[[linha[j] for j in ordem] for linha in p.matriz], tipos=p.tipos,
                           pesos=p.pesos, alternativas=[p.alternativas[j] for j in ordem], criterios=p.criterios)
    r, r2 = vikor(p), vikor(embaralhado)
    for k, j in enumerate(ordem):
        assert r2.Q[k] == pytest.approx(r.Q[j])
    assert set(r2.solucao) == set(r.solucao)
    assert r2.alternativas[r2.ranking_Q[0]] == r.alternativas[r.ranking_Q[0]]


# ---- sinais, limites e convenção "menor é melhor" --------------------------------------------

def test_limites_das_medidas_com_pesos_normalizados(alpinista, drina):
    for p in casos(alpinista, drina):
        r = vikor(p)
        wmax = max(r.pesos)
        for s, rr, q in zip(r.S, r.R, r.Q):
            assert 0 <= rr <= s + 1e-12            # R é o maior termo; S é a soma deles
            assert s <= 1 + 1e-12                   # soma dos pesos = 1
            assert rr <= wmax + 1e-12
            assert -1e-12 <= q <= 1 + 1e-12


def test_ranking_e_crescente_e_o_primeiro_tem_o_menor_valor(drina):
    r = vikor(drina["W1"])
    for rank, valores in ((r.ranking_Q, r.Q), (r.ranking_S, r.S), (r.ranking_R, r.R)):
        seq = [valores[j] for j in rank]
        assert seq == sorted(seq)
        assert valores[rank[0]] == min(valores)


def test_alternativa_dominante_tem_s_r_q_zero():
    p = Problema(matriz=[[9, 5, 1], [1, 4, 8]], tipos=["beneficio", "custo"], pesos=[1, 1])
    r = vikor(p)
    assert (r.S[0], r.R[0], r.Q[0]) == (0.0, 0.0, 0.0)
    assert r.alternativas[r.ranking_Q[0]] == "A1"   # pode não ser solução única: C1 depende de DQ e de A(2)


def test_sentido_de_beneficio_e_custo():
    """Benefício: valor maior reduz a distância ao ideal. Custo: valor menor reduz."""
    ben = vikor(Problema(matriz=[[1, 2, 3]], tipos=["beneficio"], pesos=[1]))
    cus = vikor(Problema(matriz=[[1, 2, 3]], tipos=["custo"], pesos=[1]))
    assert ben.S == pytest.approx((1.0, 0.5, 0.0))
    assert cus.S == pytest.approx((0.0, 0.5, 1.0))

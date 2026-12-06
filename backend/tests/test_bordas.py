"""Casos de borda e validação de entrada."""
import dataclasses
import math

import pytest

from vikor_sad import Problema, vikor


def problema(matriz, tipos=None, pesos=None, **kw):
    n = len(matriz)
    return Problema(matriz=matriz, tipos=tipos or ["beneficio"] * n, pesos=pesos or [1] * n, **kw)


# ---- validação de entrada -------------------------------------------------------------------

@pytest.mark.parametrize("kwargs", [
    dict(matriz=[], tipos=[], pesos=[]),                                        # sem critérios
    dict(matriz=[[1.0]], tipos=["beneficio"], pesos=[1]),                       # J = 1
    dict(matriz=[[1, 2], [3]], tipos=["beneficio"] * 2, pesos=[1, 1]),          # linhas desiguais
    dict(matriz=[[1, 2]], tipos=["beneficio", "custo"], pesos=[1]),             # tipos a mais
    dict(matriz=[[1, 2]], tipos=["beneficio"], pesos=[1, 1]),                   # pesos a mais
    dict(matriz=[[1, 2]], tipos=["max"], pesos=[1]),                            # tipo inválido
    dict(matriz=[[1, math.nan]], tipos=["beneficio"], pesos=[1]),               # NaN
    dict(matriz=[[1, math.inf]], tipos=["beneficio"], pesos=[1]),               # infinito
    dict(matriz=[[1, 2]], tipos=["beneficio"], pesos=[-1]),                     # peso negativo
    dict(matriz=[[1, 2]], tipos=["beneficio"], pesos=[0]),                      # soma zero
    dict(matriz=[[1, 2]], tipos=["beneficio"], pesos=[math.nan]),               # peso NaN
    dict(matriz=[[1, 2]], tipos=["beneficio"], pesos=[1], alternativas=["A"]),  # nomes a menos
    dict(matriz=[[1, 2]], tipos=["beneficio"], pesos=[1], criterios=["a", "b"]),
])
def test_problema_invalido_levanta_erro(kwargs):
    with pytest.raises(ValueError):
        Problema(**kwargs)


@pytest.mark.parametrize("kwargs", [dict(v=-0.1), dict(v=1.1), dict(c2="talvez")])
def test_parametros_invalidos(kwargs):
    with pytest.raises(ValueError):
        vikor(problema([[1, 2, 3]]), **kwargs)


def test_ideal_fixo_com_tamanho_errado():
    with pytest.raises(ValueError):
        vikor(problema([[1, 2, 3]]), ideal_fixo=([3, 3], [1, 1]))


def test_problema_e_imutavel_e_converte_para_tuplas():
    p = problema([[1, 2], [3, 4]])
    assert p.alternativas == ("A1", "A2") and p.criterios == ("f1", "f2")
    assert isinstance(p.matriz, tuple) and isinstance(p.matriz[0], tuple)
    with pytest.raises(dataclasses.FrozenInstanceError):
        p.pesos = (1, 1)


# ---- J = 2 e empates --------------------------------------------------------------------------

def test_j2_dominante_tem_dq_1_e_vence():
    r = vikor(problema([[1, 2], [3, 5]]))          # A2 é melhor nos dois critérios
    assert r.DQ == 1.0
    assert r.Q == (1.0, 0.0)
    assert r.c1 and r.c2 and r.solucao == ("A2",)


def test_j2_com_conflito_e_v_meio_empata_e_c1_falha():
    # A1 vence no critério 1, A2 no critério 2, com pesos iguais: S empata, R empata.
    r = vikor(problema([[2, 1], [1, 2]]))
    assert r.Q[0] == pytest.approx(r.Q[1])
    assert not r.c1
    assert set(r.solucao) == {"A1", "A2"}


def test_alternativas_duplicadas_empatam_e_formam_conjunto():
    r = vikor(problema([[1, 1, 5], [2, 2, 1]], tipos=["custo", "beneficio"]))
    assert r.Q[0] == r.Q[1]
    assert not r.c1
    assert {"A1", "A2"} <= set(r.solucao)
    # empate resolvido pela ordem original, sem erro
    assert r.ranking_Q[:2] == (0, 1)


def test_s_igual_em_todas_as_alternativas_nao_divide_por_zero():
    # S e R idênticos para as três alternativas: os termos de Q valem 0.
    r = vikor(problema([[1, 1, 1], [2, 2, 2]]))
    assert r.Q == (0.0, 0.0, 0.0)
    assert not r.c1                                # gap 0 < DQ


# ---- critérios constantes e pesos zero ------------------------------------------------------

def test_criterio_constante_contribui_zero_e_gera_aviso():
    r = vikor(problema([[1, 2, 3], [7, 7, 7]], pesos=[1, 1]))
    assert any("constante" in a for a in r.avisos)
    # S = 0,5 * d1 (o segundo critério não contribui)
    assert r.S == pytest.approx((0.5 * 1.0, 0.5 * 0.5, 0.0))


def test_peso_zero_equivale_a_remover_o_criterio():
    com = vikor(problema([[1, 4, 2], [9, 3, 5]], tipos=["beneficio", "custo"], pesos=[1, 0]))
    sem = vikor(problema([[1, 4, 2]], pesos=[1]))
    assert com.Q == pytest.approx(sem.Q)
    assert com.S == pytest.approx(sem.S)


# ---- parâmetros -------------------------------------------------------------------------------

def test_v_extremos_usam_so_s_ou_so_r():
    p = problema([[1, 2, 3], [3, 1, 2]], tipos=["custo", "custo"])
    r0, r1 = vikor(p, v=0.0), vikor(p, v=1.0)
    rn = lambda xs: [(x - min(xs)) / (max(xs) - min(xs)) for x in xs]
    assert r0.Q == pytest.approx(rn(r0.R))
    assert r1.Q == pytest.approx(rn(r1.S))


def test_dq_opcional_muda_o_resultado_de_c1():
    # Q(A2) - Q(A1) = 0,3 aproximadamente: falha com dq padrão 0,5 e passa com dq = 0,25.
    p = problema([[10, 8, 0], [10, 7, 0]])
    padrao, folga = vikor(p), vikor(p, dq=0.25)
    assert padrao.DQ == 0.5 and folga.DQ == 0.25
    gap = padrao.Q[padrao.ranking_Q[1]] - padrao.Q[padrao.ranking_Q[0]]
    assert 0.25 <= gap < 0.5
    assert not padrao.c1 and folga.c1


def test_c2_s_e_r_e_mais_exigente_que_s_ou_r():
    # A(1) é a melhor em S, mas não em R: "S_ou_R" aceita, "S_e_R" rejeita e devolve {A(1), A(2)}.
    p = problema([[7, 4, 0], [6, 8, 10], [1, 2, 10]])
    ou = vikor(p, v=0.9, dq=0.0)
    e = vikor(p, v=0.9, dq=0.0, c2="S_e_R")
    a1 = ou.ranking_Q[0]
    assert ou.S[a1] == min(ou.S) and ou.R[a1] > min(ou.R)
    assert ou.c2 and ou.conjunto == (a1,)
    assert not e.c2 and e.conjunto == (a1, e.ranking_Q[1])


def test_c2_falha_gera_conjunto_a1_a2():
    # A(1) não é a melhor nem em S nem em R: C2 falha (com C1 relaxada por dq=0) e o conjunto é {A(1), A(2)}.
    p = problema([[5, 2, 6, 10], [8, 3, 3, 1], [3, 1, 4, 10]])
    r = vikor(p, v=0.5, dq=0.0)
    a1 = r.ranking_Q[0]
    assert r.c1 and not r.c2
    assert r.S[a1] > min(r.S) and r.R[a1] > min(r.R)
    assert r.conjunto == (r.ranking_Q[0], r.ranking_Q[1]) == (0, 2)


def test_normalizar_pesos_false_usa_pesos_como_dados_e_avisa():
    p = problema([[1, 2, 3]], pesos=[4])
    r = vikor(p, normalizar_pesos=False)
    assert r.pesos == (4.0,)
    assert r.S == pytest.approx((4.0, 2.0, 0.0))
    assert any("não normalizados" in a for a in r.avisos)


# ---- ideal fixo e dependência do conjunto -------------------------------------------------

def test_ideal_fixo_igual_aos_extremos_reproduz_o_resultado():
    p = problema([[1, 2, 5], [3000, 3750, 4500]], tipos=["custo", "beneficio"], pesos=[1, 1])
    livre = vikor(p)
    fixo = vikor(p, ideal_fixo=(livre.f_estrela, livre.f_menos))
    assert fixo.Q == pytest.approx(livre.Q) and fixo.conjunto == livre.conjunto


def test_sem_ideal_fixo_incluir_alternativa_muda_s_das_demais():
    base = problema([[1, 2, 5], [3000, 3750, 4500]], tipos=["custo", "beneficio"])
    com_nova = problema([[1, 2, 5, 0.5], [3000, 3750, 4500, 5000]], tipos=["custo", "beneficio"])
    s_base, s_nova = vikor(base).S, vikor(com_nova).S
    assert s_nova[:3] != pytest.approx(s_base)       # f* e f- mudaram: S das antigas mudou


def test_com_ideal_fixo_incluir_alternativa_nao_muda_s_das_demais():
    ideal = ((0.5, 5000.0), (6.0, 2000.0))           # (f*, f-) escolhidos pelo decisor
    base = problema([[1, 2, 5], [3000, 3750, 4500]], tipos=["custo", "beneficio"])
    com_nova = problema([[1, 2, 5, 3], [3000, 3750, 4500, 4000]], tipos=["custo", "beneficio"])
    s_base = vikor(base, ideal_fixo=ideal).S
    s_nova = vikor(com_nova, ideal_fixo=ideal).S
    assert s_nova[:3] == pytest.approx(s_base)

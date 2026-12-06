"""Caso do rio Drina: Opricovic & Tzeng (2007), §5, Tabelas 1 e 2.

Os pesos de W1 a W4 são impressos sem normalizar; o código normaliza (ver docs/notas_metodologicas.md).
"""
import pytest
from conftest import diferencas

from vikor_sad import vikor

CONJUNTOS_COM_PESOS_EXATOS = ["W1", "W2", "W3", "W4"]


@pytest.mark.parametrize("pesos", CONJUNTOS_COM_PESOS_EXATOS)
@pytest.mark.parametrize("medida", ["Q", "S", "R"])
def test_tabela_2_confere_apos_arredondamento(drina, referencias, pesos, medida):
    r = vikor(drina[pesos])
    assert diferencas(getattr(r, medida), referencias["drina"][pesos][medida]) == []


@pytest.mark.parametrize("pesos", ["W1", "W2", "W3", "W4", "W5"])
def test_conjunto_de_compromisso(drina, referencias, pesos):
    r = vikor(drina[pesos])
    assert r.solucao == tuple(referencias["drina"][pesos]["conjunto"])


def test_w3_conjunto_a5_a3_a6_porque_c1_falha(drina):
    r = vikor(drina["W3"])
    assert r.DQ == pytest.approx(0.2)
    assert not r.c1 and r.c2
    assert r.solucao == ("A5", "A3", "A6")
    assert r.Q[2] - r.Q[4] == pytest.approx(0.106, abs=5e-4)    # Q(A3) - Q(A5)


def test_w4_a3_lidera_mas_sem_vantagem(drina):
    r = vikor(drina["W4"])
    assert r.alternativas[r.ranking_Q[0]] == "A3"
    assert not r.c1
    # Q(A5) - Q(A3): 0,058 - 0,051 = 0,007 nos valores impressos; o valor exato é 0,0076
    assert r.Q[4] - r.Q[2] == pytest.approx(0.0076, abs=1e-4)
    assert r.Q[4] - r.Q[2] < r.DQ


def test_w1_a5_unica_com_c1_e_c2(drina):
    r = vikor(drina["W1"])
    assert r.unica and r.solucao == ("A5",)
    assert r.c1 and r.c2
    assert r.Q[4] == 0.0 and r.S[4] == min(r.S) and r.R[4] == min(r.R)


def test_pesos_sao_normalizados_e_ha_aviso(drina):
    r = vikor(drina["W1"])
    assert sum(r.pesos) == pytest.approx(1.0)
    assert r.pesos[0] == pytest.approx(0.125)
    assert any("normalizados" in a for a in r.avisos)


def test_pesos_nao_normalizados_nao_reproduzem_a_tabela_2(drina, referencias):
    """Com pesos 1 (soma 8), S sai 8 vezes maior: confirma que [B] usa pesos normalizados."""
    r = vikor(drina["W1"], normalizar_pesos=False)
    assert diferencas(r.S, referencias["drina"]["W1"]["S"]) != []


# ---- W5: divergência conhecida ------------------------------------------------------------
# Com os pesos da Tabela 5 (3 casas), alguns valores diferem do publicado por até 0,0035.
# Com pesos exatos derivados dos trade-offs a diferença não some. Causa não identificada.

def test_w5_ranking_e_diferencas_dentro_de_0_004(drina, referencias):
    ref = referencias["drina"]["W5"]
    r = vikor(drina["W5"])
    assert tuple(r.alternativas[j] for j in r.ranking_Q) == tuple(ref["ranking"])
    for medida in ("Q", "S", "R"):
        for calc, pub in zip(getattr(r, medida), ref[medida]):
            assert abs(calc - float(pub)) <= 0.004


@pytest.mark.xfail(strict=True, reason="Divergência conhecida em W5 (docs/notas_metodologicas.md, item 2)")
def test_w5_confere_apos_arredondamento(drina, referencias):
    r = vikor(drina["W5"])
    for medida in ("Q", "S", "R"):
        assert diferencas(getattr(r, medida), referencias["drina"]["W5"][medida]) == []

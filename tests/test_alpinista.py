"""Exemplo do alpinista: Opricovic & Tzeng (2004), §5, Tabela 3."""
from conftest import diferencas

from vikor_sad import vikor


def test_s_r_q_conferem_com_a_tabela_3(alpinista, referencias):
    ref = referencias["alpinista"]
    r = vikor(alpinista["f"])
    for medida in ("S", "R", "Q"):
        assert diferencas(getattr(r, medida), ref[medida]) == [], medida


def test_conjunto_de_compromisso_e_a2(alpinista, referencias):
    r = vikor(alpinista["f"])
    assert r.solucao == tuple(referencias["alpinista"]["conjunto"])
    assert r.unica


def test_c1_c2_e_dq(alpinista):
    r = vikor(alpinista["f"])
    assert r.DQ == 0.5                       # 1/(J-1) com J = 3
    assert r.c1 and r.c2
    assert r.Q[0] - r.Q[1] >= r.DQ            # Q(A1) - Q(A2) = 1


def test_extremos(alpinista):
    r = vikor(alpinista["f"])
    assert r.f_estrela == (1.0, 4500.0)      # risco é custo, altitude é benefício
    assert r.f_menos == (5.0, 3000.0)


def test_a1_e_a3_empatam_e_ranking_por_q(alpinista):
    r = vikor(alpinista["f"])
    assert r.alternativas[r.ranking_Q[0]] == "A2"
    assert r.Q[0] == r.Q[2] == 1.0


def test_problema_phi_da_o_mesmo_resultado(alpinista):
    """phi = a*f + b não altera S, R e Q no VIKOR (normalização linear)."""
    rf, rphi = vikor(alpinista["f"]), vikor(alpinista["phi"])
    for medida in ("S", "R", "Q"):
        for a, b in zip(getattr(rphi, medida), getattr(rf, medida)):
            assert abs(a - b) < 1e-12
    assert rphi.solucao == rf.solucao

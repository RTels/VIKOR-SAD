"""TOPSIS, PROMETHEE (linear) e ELECTRE II contra os valores publicados e contra o VIKOR."""
import pytest
from conftest import confere, confere_ou_trunca, diferencas, truncadas

from vikor_sad import distancias_normalizadas, electre_ii, promethee_linear, topsis, vikor

NOMES = ("A1", "A2", "A3", "A4", "A5", "A6")


# ---- TOPSIS: alpinista ([A], Tabela 3) -----------------------------------------------------------

@pytest.mark.parametrize("campo", ["D_estrela", "D_menos", "C_estrela"])
def test_topsis_alpinista_vetorial_f(alpinista, referencias, campo):
    r = topsis(alpinista["f"], "vetorial")
    assert diferencas(getattr(r, campo), referencias["alpinista_topsis"]["vetorial_f"][campo]) == []


@pytest.mark.parametrize("campo", ["D_estrela", "D_menos", "C_estrela"])
def test_topsis_alpinista_vetorial_phi(alpinista, referencias, campo):
    r = topsis(alpinista["phi"], "vetorial")
    assert diferencas(getattr(r, campo), referencias["alpinista_topsis"]["vetorial_phi"][campo]) == []


@pytest.mark.parametrize("campo", ["D_estrela", "D_menos", "C_estrela"])
def test_topsis_alpinista_linear(alpinista, referencias, campo):
    r = topsis(alpinista["f"], "linear")
    assert diferencas(getattr(r, campo), referencias["alpinista_topsis"]["linear"][campo]) == []


def test_topsis_vetorial_depende_da_unidade_e_vikor_nao(alpinista):
    """[A] §4.2: com phi = a*f + b o TOPSIS vetorial muda de A1 para A2; o VIKOR escolhe A2 nos dois."""
    melhor = lambda r: r.ranking[0]
    assert melhor(topsis(alpinista["f"], "vetorial")) == 0      # A1
    assert melhor(topsis(alpinista["phi"], "vetorial")) == 1    # A2
    assert vikor(alpinista["f"]).solucao == vikor(alpinista["phi"]).solucao == ("A2",)


def test_topsis_linear_nao_depende_da_unidade(alpinista):
    rf, rphi = topsis(alpinista["f"], "linear"), topsis(alpinista["phi"], "linear")
    assert rf.C_estrela == pytest.approx(rphi.C_estrela)


def test_topsis_vetorial_so_e_invariante_a_escala_pura(alpinista):
    """[A]: r(phi) = r(f) vale apenas se phi = alfa*f (sem deslocamento b)."""
    from vikor_sad import Problema
    p = alpinista["f"]
    escalado = Problema(matriz=[[3 * x for x in l] for l in p.matriz], tipos=p.tipos, pesos=p.pesos)
    assert topsis(escalado).C_estrela == pytest.approx(topsis(p).C_estrela)


def test_topsis_eq7_a1_vence_sem_ser_a_mais_proxima_do_ideal(alpinista):
    """[A], Eq. (7) e §5: no problema f, A1 tem maior C*, mas A2 está mais perto do ideal (D*)."""
    r = topsis(alpinista["f"], "vetorial")
    assert r.D_estrela[0] > r.D_estrela[1]
    assert r.D_estrela[0] < r.D_estrela[1] * r.D_menos[0] / r.D_menos[1]


def test_topsis_normalizacao_invalida(alpinista):
    with pytest.raises(ValueError):
        topsis(alpinista["f"], "outra")


# ---- TOPSIS: Drina ([B], Tabela 6) ---------------------------------------------------------------

PARES = [(p, n) for p in ("W1", "W2", "W4") for n in ("vetorial", "linear")]
# Divergência conhecida: W1, linear, A6 -> calculado 0,5848; publicado 0,59 (docs/notas_metodologicas.md, item 3)
DIVERGENTE = ("W1", "linear", 5)


@pytest.mark.parametrize("pesos,norma", PARES)
def test_topsis_drina_tabela_6(drina, referencias, pesos, norma):
    r = topsis(drina[pesos], norma)
    pub = referencias["drina_topsis_C_estrela"][pesos][norma]
    fora = [k for k, _, _ in diferencas(r.C_estrela, pub)]
    esperado = [DIVERGENTE[2]] if (pesos, norma) == DIVERGENTE[:2] else []
    assert fora == esperado


@pytest.mark.xfail(strict=True, reason="Divergência conhecida: TOPSIS W1 linear A6 (notas, item 3)")
def test_topsis_w1_linear_a6_confere_apos_arredondamento(drina, referencias):
    r = topsis(drina["W1"], "linear")
    assert confere(r.C_estrela[5], referencias["drina_topsis_C_estrela"]["W1"]["linear"][5])


def test_topsis_w1_linear_a6_diferenca_pequena(drina):
    assert abs(topsis(drina["W1"], "linear").C_estrela[5] - 0.59) < 0.006


def test_topsis_w2_vetorial_escolhe_a3_mas_a5_esta_mais_perto_do_ideal(drina):
    """[B] §5.3."""
    r = topsis(drina["W2"], "vetorial")
    assert NOMES[r.ranking[0]] == "A3"
    assert NOMES[min(range(6), key=lambda j: r.D_estrela[j])] == "A5"


# ---- PROMETHEE ([B], Tabela 7 e Apêndice A) ---------------------------------------------------------

def test_promethee_w1_confere_com_a_tabela_7(drina, referencias):
    ref = referencias["drina_promethee_W1"]
    r = promethee_linear(drina["W1"])
    assert diferencas(r.Phi_mais, ref["Phi_mais"]) == []
    assert diferencas(r.Phi_menos, ref["Phi_menos"]) == []
    assert diferencas(r.Phi, ref["Phi"]) == []
    for j in range(6):
        fora = [(m, c, p) for m, (c, p) in enumerate(zip(r.Pi[j], ref["Pi"][j])) if not confere_ou_trunca(c, p)]
        assert fora == [], f"Pi linha A{j+1}"
    assert tuple(NOMES[j] for j in r.ranking) == tuple(ref["ranking"])


@pytest.mark.parametrize("pesos", ["W1", "W2", "W3", "W4", "W5"])
def test_identidade_phi_igual_menos_j_s_mais_c(drina, pesos):
    """Φ_j = -J S_j + c, com c = soma dos S_m. O sinal é negativo: Φ maior é melhor, S menor é melhor."""
    p = drina[pesos]
    J = p.n_criterios and p.n_alternativas
    s = vikor(p).S
    c = sum(s)
    phi = promethee_linear(p).Phi
    for j in range(J):
        assert phi[j] == pytest.approx(-J * s[j] + c, abs=1e-9)


def test_constante_c_do_exemplo_e_ranking_igual_ao_de_s(drina, referencias):
    r, v = promethee_linear(drina["W1"]), vikor(drina["W1"])
    assert sum(v.S) == pytest.approx(float(referencias["drina_promethee_W1"]["constante_c"]), abs=5e-4)
    assert r.ranking == v.ranking_S


def test_identidade_promethee_no_alpinista(alpinista):
    p = alpinista["f"]
    s = vikor(p).S
    phi = promethee_linear(p).Phi
    assert phi == pytest.approx(tuple(-3 * x + sum(s) for x in s))


# ---- ELECTRE II ([B], Tabela 8 e Apêndice B) -------------------------------------------------------

def test_electre_w1_matrizes_c_jm_e_d_jm(drina, referencias):
    ref = referencias["drina_electre_II"]["W1"]
    r = electre_ii(drina["W1"])
    for j in range(6):
        c_pub = [x for m, x in enumerate(ref["c_jm"][j]) if m != j]
        d_pub = [x for m, x in enumerate(ref["d_jm"][j]) if m != j]
        c_calc = [x for m, x in enumerate(r.c_jm[j]) if m != j]
        d_calc = [x for m, x in enumerate(r.d_jm[j]) if m != j]
        assert diferencas(c_calc, c_pub) == [], f"c_jm linha A{j+1}"
        fora = [k for k, (c, p) in enumerate(zip(d_calc, d_pub)) if not confere_ou_trunca(c, p)]
        assert fora == [], f"d_jm linha A{j+1}"


def test_tabelas_7_e_8_truncam_seis_entradas_em_vez_de_arredondar(drina, referencias):
    """Divergência conhecida (notas, item 7): 4 entradas de Pi e 2 de d_jm saem 0,0005 a 0,0006 acima do
    publicado, e o publicado coincide com o truncamento na terceira casa. Fixa o comportamento."""
    pi_pub = referencias["drina_promethee_W1"]["Pi"]
    d_pub = referencias["drina_electre_II"]["W1"]["d_jm"]
    pi, d = promethee_linear(drina["W1"]).Pi, electre_ii(drina["W1"]).d_jm
    achadas_pi = [(j, m) for j in range(6) for m in range(6) if j != m and m in truncadas(pi[j], pi_pub[j])]
    achadas_d = [(j, m) for j in range(6) for m in range(6) if j != m and m in truncadas(d[j], d_pub[j])]
    assert achadas_pi == [(0, 2), (3, 4), (5, 2), (5, 4)]     # A1-A3, A4-A5, A6-A3, A6-A5
    assert achadas_d == [(3, 2), (4, 0)]                       # A4-A3, A5-A1


@pytest.mark.parametrize("pesos", ["W1", "W2", "W4"])
def test_electre_c_j_e_d_j_conferem_com_a_tabela_8(drina, referencias, pesos):
    ref = referencias["drina_electre_II"][pesos]
    r = electre_ii(drina[pesos])
    assert diferencas(r.c, ref["c"]) == []
    assert diferencas(r.d_estrela, ref["d"]) == []


@pytest.mark.parametrize("pesos", ["W1", "W2", "W3", "W4", "W5"])
def test_identidade_d_estrela_igual_r_sobre_c(drina, pesos):
    """d*_j = R_j / C, com C = max w_i (pesos normalizados)."""
    p = drina[pesos]
    r = vikor(p)
    d = electre_ii(p).d_estrela
    for dj, rj in zip(d, r.R):
        assert dj == pytest.approx(rj / max(r.pesos), abs=1e-9)


def test_ranking_por_d_estrela_igual_ao_ranking_por_r(drina):
    r = vikor(drina["W1"])
    d = electre_ii(drina["W1"]).d_estrela
    assert [round(x, 9) for x in sorted(d)] == [round(r.R[j] / max(r.pesos), 9) for j in r.ranking_R]


# ---- Tabela 9 de [B]: distâncias normalizadas de A5 e A3 --------------------------------------------

def test_tabela_9_distancias_normalizadas_a5_e_a3(drina, referencias):
    d = distancias_normalizadas(drina["W1"])
    ref = referencias["drina_tabela9"]
    assert diferencas([d[i][4] for i in range(8)], ref["A5"]) == []
    assert diferencas([d[i][2] for i in range(8)], ref["A3"]) == []
    # A5 está mais perto do ideal nos critérios econômicos (f1 a f4); A3 nos sociais (f5 a f8)
    assert all(d[i][4] < d[i][2] for i in range(0, 4))
    assert all(d[i][2] <= d[i][4] for i in range(4, 8))

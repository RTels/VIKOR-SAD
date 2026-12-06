"""Métodos de comparação: TOPSIS, PROMETHEE (função linear) e ELECTRE II.

Seguem Opricovic & Tzeng (2004), §3 e Eq. (10), e (2007), §4 e Apêndices A e B.
Todos normalizam os pesos para somar 1.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Tuple

from .models import BENEFICIO, Problema

Matriz = Tuple[Tuple[float, ...], ...]


def _pesos_normalizados(problema: Problema):
    soma = sum(problema.pesos)
    return tuple(w / soma for w in problema.pesos)


def _faixa(linha):
    return max(linha) - min(linha)


# ---------------------------------------------------------------- TOPSIS ----------------------

@dataclass(frozen=True)
class ResultadoTopsis:
    normalizacao: str
    D_estrela: Tuple[float, ...]      # distância ao ideal
    D_menos: Tuple[float, ...]        # distância ao anti-ideal
    C_estrela: Tuple[float, ...]      # proximidade relativa: maior = melhor
    ranking: Tuple[int, ...]          # por C*, decrescente


def topsis(problema: Problema, normalizacao: str = "vetorial") -> ResultadoTopsis:
    """TOPSIS com normalização "vetorial" (r = f / raiz(soma f^2)) ou "linear" (Eq. (10) de [A]).

    Linear: r = f / (f* - f-) para benefício e r = f / (f- - f*) para custo; nos dois casos
    o denominador é a amplitude do critério. Critério sem amplitude (ou coluna nula) dá r = 0.
    """
    if normalizacao not in ("vetorial", "linear"):
        raise ValueError('normalizacao deve ser "vetorial" ou "linear".')
    pesos = _pesos_normalizados(problema)
    n, J = problema.n_criterios, problema.n_alternativas

    ponderada = []
    for i, linha in enumerate(problema.matriz):
        if normalizacao == "vetorial":
            den = math.sqrt(sum(x * x for x in linha))
        else:
            den = _faixa(linha)
        ponderada.append([pesos[i] * (x / den if den else 0.0) for x in linha])

    ideal, anti = [], []
    for i, linha in enumerate(ponderada):
        melhor, pior = (max, min) if problema.tipos[i] == BENEFICIO else (min, max)
        ideal.append(melhor(linha))
        anti.append(pior(linha))

    d_ast = tuple(math.sqrt(sum((ponderada[i][j] - ideal[i]) ** 2 for i in range(n))) for j in range(J))
    d_men = tuple(math.sqrt(sum((ponderada[i][j] - anti[i]) ** 2 for i in range(n))) for j in range(J))
    c = tuple(dm / (da + dm) if (da + dm) else 0.0 for da, dm in zip(d_ast, d_men))
    ranking = tuple(sorted(range(J), key=lambda j: (-c[j], j)))
    return ResultadoTopsis(normalizacao, d_ast, d_men, c, ranking)


# ------------------------------------------------------------- PROMETHEE ----------------------

@dataclass(frozen=True)
class ResultadoPromethee:
    Pi: Matriz                        # Pi[j][m]: preferência de j sobre m (diagonal 0)
    Phi_mais: Tuple[float, ...]
    Phi_menos: Tuple[float, ...]
    Phi: Tuple[float, ...]            # fluxo líquido: maior = melhor
    ranking: Tuple[int, ...]          # por Phi, decrescente


def promethee_linear(problema: Problema) -> ResultadoPromethee:
    """PROMETHEE com função de preferência linear (tipo III) e rho_i = |f*_i - f-_i|.

    P_i(j, m) = min(max(delta, 0) / rho_i, 1), com delta = f_ij - f_im (benefício) ou f_im - f_ij (custo).
    """
    pesos = _pesos_normalizados(problema)
    n, J = problema.n_criterios, problema.n_alternativas
    rho = [_faixa(linha) for linha in problema.matriz]

    Pi = [[0.0] * J for _ in range(J)]
    for j in range(J):
        for m in range(J):
            if j == m:
                continue
            total = 0.0
            for i in range(n):
                delta = problema.matriz[i][j] - problema.matriz[i][m]
                if problema.tipos[i] != BENEFICIO:
                    delta = -delta
                if rho[i] and delta > 0:
                    total += pesos[i] * min(delta / rho[i], 1.0)
            Pi[j][m] = total
    mais = tuple(sum(Pi[j]) for j in range(J))
    menos = tuple(sum(Pi[m][j] for m in range(J)) for j in range(J))
    phi = tuple(a - b for a, b in zip(mais, menos))
    ranking = tuple(sorted(range(J), key=lambda j: (-phi[j], j)))
    return ResultadoPromethee(tuple(tuple(l) for l in Pi), mais, menos, phi, ranking)


# ------------------------------------------------------------ ELECTRE II ----------------------

@dataclass(frozen=True)
class ResultadoElectre:
    c_jm: Matriz                      # concordância de j sobre m
    d_jm: Matriz                      # discordância de j sobre m
    c: Tuple[float, ...]              # concordância global: média de c_jm sobre m != j
    d_estrela: Tuple[float, ...]      # discordância global: máximo de d_jm; = R_j / max(w)


def electre_ii(problema: Problema) -> ResultadoElectre:
    """Índices de concordância e discordância de [B] §4.3 e Apêndice B.

    c_jm = soma dos pesos dos critérios em que j é pelo menos tão bom quanto m.
    d_jm = (1/C) * max, nos critérios em que j é pior que m, de |s_i(j) - s_i(m)|,
    com s_i(j) = w_i |f_ij - f-_i| / D_i e C = max_i w_i.
    """
    pesos = _pesos_normalizados(problema)
    n, J = problema.n_criterios, problema.n_alternativas
    C = max(pesos)
    D = [_faixa(linha) for linha in problema.matriz]
    f_menos = [min(l) if t == BENEFICIO else max(l) for l, t in zip(problema.matriz, problema.tipos)]
    s = [[(pesos[i] * abs(problema.matriz[i][j] - f_menos[i]) / D[i]) if D[i] else 0.0 for j in range(J)]
         for i in range(n)]

    def pelo_menos_tao_bom(i, j, m):
        a, b = problema.matriz[i][j], problema.matriz[i][m]
        return a >= b if problema.tipos[i] == BENEFICIO else a <= b

    c_jm = [[0.0] * J for _ in range(J)]
    d_jm = [[0.0] * J for _ in range(J)]
    for j in range(J):
        for m in range(J):
            if j == m:
                continue
            c_jm[j][m] = sum(pesos[i] for i in range(n) if pelo_menos_tao_bom(i, j, m))
            piores = [i for i in range(n) if not pelo_menos_tao_bom(i, j, m)]
            d_jm[j][m] = max((abs(s[i][j] - s[i][m]) for i in piores), default=0.0) / C
    c = tuple(sum(c_jm[j][m] for m in range(J) if m != j) / (J - 1) for j in range(J))
    d_est = tuple(max(d_jm[j][m] for m in range(J) if m != j) for j in range(J))
    return ResultadoElectre(tuple(tuple(l) for l in c_jm), tuple(tuple(l) for l in d_jm), c, d_est)

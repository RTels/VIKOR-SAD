"""Núcleo do VIKOR: biblioteca padrão apenas.

Fórmulas conforme Opricovic & Tzeng (2004), Eq. (1)-(3) e §2(e), e (2007), Eq. (2)-(4).
Convenção: em S, R e Q, MENOR valor = MELHOR posição.
"""
from __future__ import annotations

from typing import Optional, Sequence, Tuple

from .models import BENEFICIO, Problema, Resultado

TOL_PADRAO = 1e-9


def _extremos(problema: Problema, ideal_fixo) -> Tuple[Tuple[float, ...], Tuple[float, ...]]:
    """Melhor (f*) e pior (f-) valor de cada critério."""
    if ideal_fixo is not None:
        f_estrela, f_menos = ideal_fixo
        n = problema.n_criterios
        if len(f_estrela) != n or len(f_menos) != n:
            raise ValueError("ideal_fixo deve ter (f_estrela, f_menos) com um valor por critério.")
        return tuple(float(x) for x in f_estrela), tuple(float(x) for x in f_menos)
    f_estrela, f_menos = [], []
    for linha, tipo in zip(problema.matriz, problema.tipos):
        if tipo == BENEFICIO:
            f_estrela.append(max(linha))
            f_menos.append(min(linha))
        else:
            f_estrela.append(min(linha))
            f_menos.append(max(linha))
    return tuple(f_estrela), tuple(f_menos)


def _ranking(valores: Sequence[float]) -> Tuple[int, ...]:
    """Índices em ordem crescente do valor (empates mantêm a ordem original)."""
    return tuple(sorted(range(len(valores)), key=lambda j: (valores[j], j)))


def _normalizado(valor: float, minimo: float, maximo: float, tol: float) -> float:
    """(valor - minimo) / (maximo - minimo); 0 se todos os valores forem iguais."""
    faixa = maximo - minimo
    return 0.0 if abs(faixa) <= tol else (valor - minimo) / faixa


def vikor(
    problema: Problema,
    v: float = 0.5,
    dq: Optional[float] = None,
    c2: str = "S_ou_R",
    tol: float = TOL_PADRAO,
    normalizar_pesos: bool = True,
    ideal_fixo=None,
) -> Resultado:
    """Executa o VIKOR.

    v: peso da estratégia de máxima utilidade de grupo, em [0, 1]; (1 - v) pesa o arrependimento.
    dq: limiar de C1. Padrão 1/(J - 1), como nos artigos.
    c2: "S_ou_R" (A(1) é a melhor em S ou em R) ou "S_e_R" (melhor nos dois).
    normalizar_pesos: se True, divide os pesos pela soma.
    ideal_fixo: None ou (f_estrela, f_menos) definidos pelo decisor, no lugar dos extremos do conjunto.
    """
    if not 0.0 <= v <= 1.0:
        raise ValueError("v deve estar em [0, 1].")
    if c2 not in ("S_ou_R", "S_e_R"):
        raise ValueError('c2 deve ser "S_ou_R" ou "S_e_R".')

    avisos = []
    n, J = problema.n_criterios, problema.n_alternativas

    soma = sum(problema.pesos)
    if normalizar_pesos:
        pesos = tuple(w / soma for w in problema.pesos)
        if abs(soma - 1.0) > 1e-9:
            avisos.append(f"Pesos normalizados (soma original {soma:g}).".replace(".", ","))
    else:
        pesos = problema.pesos
        if abs(soma - 1.0) > 1e-9:
            avisos.append(f"Pesos não normalizados (soma {soma:g}); S, R e Q usam os pesos como dados.".replace(".", ","))

    f_estrela, f_menos = _extremos(problema, ideal_fixo)

    # Distância normalizada linear ponderada: w_i (f*_i - f_ij) / (f*_i - f-_i)
    termos = []
    for i in range(n):
        faixa = f_estrela[i] - f_menos[i]
        if abs(faixa) <= tol:
            avisos.append(f'Critério "{problema.criterios[i]}" é constante: contribui com 0.')
            termos.append([0.0] * J)
        else:
            termos.append([pesos[i] * (f_estrela[i] - problema.matriz[i][j]) / faixa for j in range(J)])

    S = tuple(sum(termos[i][j] for i in range(n)) for j in range(J))
    R = tuple(max(termos[i][j] for i in range(n)) for j in range(J))

    S_min, S_max, R_min, R_max = min(S), max(S), min(R), max(R)
    Q = tuple(
        v * _normalizado(S[j], S_min, S_max, tol) + (1 - v) * _normalizado(R[j], R_min, R_max, tol)
        for j in range(J)
    )

    ranking_Q, ranking_S, ranking_R = _ranking(Q), _ranking(S), _ranking(R)
    a1, a2 = ranking_Q[0], ranking_Q[1]
    limiar = (1.0 / (J - 1)) if dq is None else float(dq)

    c1 = (Q[a2] - Q[a1]) >= limiar - tol
    melhor_S = S[a1] <= S_min + tol
    melhor_R = R[a1] <= R_min + tol
    c2_ok = (melhor_S or melhor_R) if c2 == "S_ou_R" else (melhor_S and melhor_R)

    if c1 and c2_ok:
        conjunto = (a1,)
    elif c1:                       # só C2 falha
        conjunto = (a1, a2)
    else:                          # C1 falha: A(1)..A(M) com Q(A(M)) - Q(A(1)) < DQ, mais A(2)
        conjunto = tuple(j for j in ranking_Q if Q[j] - Q[a1] < limiar - tol)
        if a2 not in conjunto:     # A(2) já está no conjunto de C1; mantido por clareza da regra
            conjunto = conjunto + (a2,)

    return Resultado(
        alternativas=problema.alternativas, v=v, pesos=pesos,
        f_estrela=f_estrela, f_menos=f_menos, S=S, R=R, Q=Q,
        ranking_Q=ranking_Q, ranking_S=ranking_S, ranking_R=ranking_R,
        DQ=limiar, c1=c1, c2=c2_ok, conjunto=conjunto, avisos=tuple(avisos),
    )


def distancias_normalizadas(problema: Problema, ideal_fixo=None, tol: float = TOL_PADRAO):
    """d_ij = (f*_i - f_ij)/(f*_i - f-_i), sem pesos. Retorna matriz [critério][alternativa].

    Critério constante dá 0. É a distância normalizada da Tabela 9 de Opricovic & Tzeng (2007).
    """
    f_estrela, f_menos = _extremos(problema, ideal_fixo)
    d = []
    for i in range(problema.n_criterios):
        faixa = f_estrela[i] - f_menos[i]
        d.append([0.0 if abs(faixa) <= tol else (f_estrela[i] - x) / faixa for x in problema.matriz[i]])
    return d

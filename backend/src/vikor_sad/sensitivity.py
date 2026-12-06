"""Sensibilidade ao parâmetro v, estabilidade dos pesos e trade-offs.

Estabilidade de pesos e trade-offs: Opricovic & Tzeng (2007), §2(f)-(h) e §3.3.
A sensibilidade ao v é cálculo próprio: os artigos usam só v = 0,5.
"""
from __future__ import annotations

import dataclasses
import math
from dataclasses import dataclass
from typing import List, Optional, Tuple

from .core import vikor
from .models import Problema

# ------------------------------------------------------------------ sensibilidade ao v ---------


@dataclass(frozen=True)
class Segmento:
    """Faixa de v em que o ranking, C1, C2 e o conjunto de compromisso não mudam."""

    v_ini: float
    v_fim: float
    ranking: Tuple[int, ...]        # por Q, menor = melhor
    c1: bool
    c2: bool
    conjunto: Tuple[int, ...]

    @property
    def lider(self) -> int:
        return self.ranking[0]


def segmentos_v(problema: Problema, **kw) -> Tuple[Segmento, ...]:
    """Divide [0, 1] em faixas de v com resultado constante, com cortes **exatos**.

    Q_j é linear em v: Q_j(v) = (1 - v) Q_j(0) + v Q_j(1), pois S*, S-, R* e R- não dependem de v.
    Os cortes são os v em que Q_a = Q_b (inversão) ou Q_a - Q_b = +-DQ (mudança de C1).
    kw repassa dq, c2, tol, normalizar_pesos e ideal_fixo ao vikor().
    """
    r0, r1 = vikor(problema, v=0.0, **kw), vikor(problema, v=1.0, **kw)
    q0, q1, dq = r0.Q, r1.Q, r0.DQ
    J = len(q0)
    cortes = {0.0, 1.0}
    for a in range(J):
        for b in range(a + 1, J):
            d0, d1 = q0[a] - q0[b], q1[a] - q1[b]
            if abs(d1 - d0) < 1e-12:
                continue
            for alvo in (0.0, dq, -dq):
                v = (alvo - d0) / (d1 - d0)
                if 0.0 < v < 1.0:
                    cortes.add(v)
    pontos = []
    for v in sorted(cortes):
        if not pontos or v - pontos[-1] > 1e-12:
            pontos.append(v)

    segmentos: List[Segmento] = []
    for ini, fim in zip(pontos, pontos[1:]):
        r = vikor(problema, v=(ini + fim) / 2, **kw)
        estado = (r.ranking_Q, r.c1, r.c2, r.conjunto)
        if segmentos and (segmentos[-1].ranking, segmentos[-1].c1, segmentos[-1].c2, segmentos[-1].conjunto) == estado:
            segmentos[-1] = dataclasses.replace(segmentos[-1], v_fim=fim)
        else:
            segmentos.append(Segmento(ini, fim, *estado))
    return tuple(segmentos)


def eventos_v(segmentos: Tuple[Segmento, ...]) -> List[dict]:
    """Pontos de v em que algo muda entre faixas vizinhas: ranking, líder, C1, C2 ou conjunto."""
    eventos = []
    for antes, depois in zip(segmentos, segmentos[1:]):
        eventos.append({
            "v": antes.v_fim,
            "lider_mudou": antes.lider != depois.lider,
            "c1_mudou": antes.c1 != depois.c1,
            "c2_mudou": antes.c2 != depois.c2,
            "conjunto_mudou": antes.conjunto != depois.conjunto,
            "lider_antes": antes.lider, "lider_depois": depois.lider,
            "c1_antes": antes.c1, "c1_depois": depois.c1,
        })
    return eventos


def varredura_v(problema: Problema, passos: int = 200, **kw):
    """Resultados em uma grade uniforme de v (para gráficos): lista de (v, Resultado)."""
    return [(k / passos, vikor(problema, v=k / passos, **kw)) for k in range(passos + 1)]


# ------------------------------------------------------------------ estabilidade de pesos ------

MODOS = ("conjunto", "lider")


@dataclass(frozen=True)
class IntervaloPeso:
    criterio: int
    peso_inicial: float
    w_inf: float
    w_sup: float
    modo: str


def _com_pesos(problema: Problema, pesos) -> Problema:
    return dataclasses.replace(problema, pesos=tuple(pesos))


def _pesos_ajustados(pesos, i: int, lam: float):
    """w'_i = lam * w_i; demais pesos multiplicados por phi = (1 - lam*w_i)/(1 - w_i)."""
    phi = (1 - lam * pesos[i]) / (1 - pesos[i])
    return [lam * w if k == i else phi * w for k, w in enumerate(pesos)]


def estabilidade_peso(problema: Problema, i: int, modo: str = "conjunto", passo: float = 0.001, **kw) -> IntervaloPeso:
    """Intervalo [w_inf, w_sup] do peso do critério i em que o resultado não muda.

    Um peso por vez; os demais mantêm suas razões e a soma continua 1. O resultado inicial usa os
    pesos normalizados. modo="conjunto": mesmo conjunto de compromisso. modo="lider": mesma alternativa
    em 1º por Q. Busca em passos de lambda e refina a fronteira por bisecção; supõe que a região estável
    é contínua (uma mudança que volte ao estado anterior dentro de um passo não é detectada).
    """
    if modo not in MODOS:
        raise ValueError('modo deve ser "conjunto" ou "lider".')
    soma = sum(problema.pesos)
    pesos = [w / soma for w in problema.pesos]
    if not 0 <= i < len(pesos):
        raise ValueError("Critério inexistente.")
    if 1 - pesos[i] < 1e-12:
        raise ValueError("Critério com peso 1: não há outros pesos para manter as razões.")
    kw = dict(kw, normalizar_pesos=False)

    def estado(lam):
        r = vikor(_com_pesos(problema, _pesos_ajustados(pesos, i, lam)), **kw)
        return frozenset(r.conjunto) if modo == "conjunto" else r.ranking_Q[0]

    base = estado(1.0)
    lam_max = 1.0 / pesos[i] if pesos[i] > 0 else 1.0

    def fronteira(destino):
        """Maior desvio estável a partir de lambda = 1 em direção a destino (0 ou lam_max)."""
        sentido = 1 if destino > 1 else -1
        estavel, lam = 1.0, 1.0
        while True:
            lam = lam + sentido * passo
            if (sentido > 0 and lam >= destino) or (sentido < 0 and lam <= destino):
                return destino if estado(destino) == base else _bisseccao(estavel, destino)
            if estado(lam) != base:
                return _bisseccao(estavel, lam)
            estavel = lam

    def _bisseccao(estavel, instavel):
        for _ in range(60):
            meio = (estavel + instavel) / 2
            if estado(meio) == base:
                estavel = meio
            else:
                instavel = meio
        return estavel

    lam_inf, lam_sup = fronteira(0.0), fronteira(lam_max)
    return IntervaloPeso(i, pesos[i], lam_inf * pesos[i], lam_sup * pesos[i], modo)


def estabilidade_pesos(problema: Problema, modo: str = "conjunto", **kw) -> Tuple[IntervaloPeso, ...]:
    """Intervalo de estabilidade de cada critério."""
    return tuple(estabilidade_peso(problema, i, modo, **kw) for i in range(problema.n_criterios))


# ------------------------------------------------------------------ trade-offs --------------


def _amplitudes(problema: Problema):
    return [max(linha) - min(linha) for linha in problema.matriz]


def tradeoffs(problema: Problema, i: int) -> Tuple[float, ...]:
    """tr_ik = |(D_i w_k) / (D_k w_i)| para cada critério k, com D_i = |f*_i - f-_i|.

    tr_ik é quantas unidades do critério i valem uma unidade do critério k. tr_ii = 1.
    Se D_k = 0 (critério constante) ou w_i = 0, o valor é infinito.
    """
    soma = sum(problema.pesos)
    w = [x / soma for x in problema.pesos]
    D = _amplitudes(problema)
    if D[i] == 0:
        raise ValueError("O critério de referência é constante.")
    return tuple(
        abs(D[i] * w[k]) / abs(D[k] * w[i]) if D[k] and w[i] else math.inf
        for k in range(problema.n_criterios)
    )


def pesos_de_tradeoffs(problema: Problema, i: int, tr: Tuple[float, ...], w_i: float = 1.0) -> Tuple[float, ...]:
    """Novos pesos a partir de trade-offs tr_ik escolhidos pelo decisor, já normalizados.

    w_k = tr_ik * D_k * w_i / D_i. A fórmula impressa em [B] §2(h) usa tr_ki; com ela a Tabela 5
    não se reproduz (docs/notas_metodologicas.md, item 5).
    """
    D = _amplitudes(problema)
    if len(tr) != problema.n_criterios:
        raise ValueError("tr deve ter um valor por critério.")
    if D[i] == 0 or any(not math.isfinite(x) or x < 0 for x in tr):
        raise ValueError("Trade-offs devem ser finitos e não negativos, com critério de referência não constante.")
    brutos = [tr[k] * D[k] * w_i / D[i] for k in range(len(tr))]
    brutos[i] = w_i
    soma = sum(brutos)
    return tuple(x / soma for x in brutos)


def reavaliar_com_tradeoffs(problema: Problema, i: int, tr: Tuple[float, ...], **kw):
    """Novos pesos a partir de tr e novo resultado do VIKOR (um passo do ciclo (g)-(h) de [B])."""
    novo = _com_pesos(problema, pesos_de_tradeoffs(problema, i, tr))
    return novo, vikor(novo, **kw)

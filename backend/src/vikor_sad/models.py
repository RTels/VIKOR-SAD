"""Estruturas de dados do SAD. Sem dependência de CLI ou de gráficos."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional, Sequence, Tuple

BENEFICIO = "beneficio"
CUSTO = "custo"


@dataclass(frozen=True)
class Problema:
    """Matriz de decisão.

    matriz[i][j] é o valor do critério i na alternativa j (n critérios x J alternativas).
    tipos[i] é "beneficio" (maior é melhor) ou "custo" (menor é melhor).
    Para mudar o conjunto de alternativas, crie um novo Problema: f* e f- dependem dele.
    """

    matriz: Sequence[Sequence[float]]
    tipos: Sequence[str]
    pesos: Sequence[float]
    alternativas: Optional[Sequence[str]] = None
    criterios: Optional[Sequence[str]] = None

    def __post_init__(self):
        matriz = tuple(tuple(float(x) for x in linha) for linha in self.matriz)
        tipos = tuple(self.tipos)
        pesos = tuple(float(w) for w in self.pesos)
        n = len(matriz)
        if n < 1:
            raise ValueError("É preciso ao menos 1 critério.")
        J = len(matriz[0])
        if J < 2:
            raise ValueError("É preciso ao menos 2 alternativas.")
        if any(len(linha) != J for linha in matriz):
            raise ValueError("Todas as linhas da matriz devem ter o mesmo número de alternativas.")
        if len(tipos) != n or len(pesos) != n:
            raise ValueError("tipos e pesos devem ter um item por critério.")
        if any(t not in (BENEFICIO, CUSTO) for t in tipos):
            raise ValueError('Cada tipo deve ser "beneficio" ou "custo".')
        if any(not math.isfinite(x) for linha in matriz for x in linha):
            raise ValueError("A matriz contém NaN ou infinito.")
        if any((not math.isfinite(w)) or w < 0 for w in pesos):
            raise ValueError("Os pesos devem ser finitos e não negativos.")
        if sum(pesos) <= 0:
            raise ValueError("A soma dos pesos deve ser positiva.")
        alternativas = tuple(self.alternativas) if self.alternativas else tuple(f"A{j + 1}" for j in range(J))
        criterios = tuple(self.criterios) if self.criterios else tuple(f"f{i + 1}" for i in range(n))
        if len(alternativas) != J or len(criterios) != n:
            raise ValueError("Os nomes devem ter um item por alternativa e por critério.")
        for nome, valor in (("matriz", matriz), ("tipos", tipos), ("pesos", pesos),
                            ("alternativas", alternativas), ("criterios", criterios)):
            object.__setattr__(self, nome, valor)

    @property
    def n_criterios(self) -> int:
        return len(self.matriz)

    @property
    def n_alternativas(self) -> int:
        return len(self.matriz[0])


@dataclass(frozen=True)
class Resultado:
    """Saída do VIKOR. Índices de alternativas começam em 0."""

    alternativas: Tuple[str, ...]
    v: float
    pesos: Tuple[float, ...]           # pesos efetivamente usados (já normalizados, se pedido)
    f_estrela: Tuple[float, ...]
    f_menos: Tuple[float, ...]
    S: Tuple[float, ...]
    R: Tuple[float, ...]
    Q: Tuple[float, ...]
    ranking_Q: Tuple[int, ...]         # menor valor = melhor posição
    ranking_S: Tuple[int, ...]
    ranking_R: Tuple[int, ...]
    DQ: float
    c1: bool
    c2: bool
    conjunto: Tuple[int, ...]          # solução única ou conjunto de compromisso
    avisos: Tuple[str, ...] = field(default_factory=tuple)

    @property
    def solucao(self) -> Tuple[str, ...]:
        """Nomes das alternativas do conjunto de compromisso, em ordem de Q."""
        return tuple(self.alternativas[j] for j in self.conjunto)

    @property
    def unica(self) -> bool:
        return len(self.conjunto) == 1

"""Gráficos diagnósticos (matplotlib é dependência opcional: pip install matplotlib).

Cores: vermelho = solução de compromisso, azul-petróleo = demais do conjunto, cinza = restantes.
A cor nunca é a única pista: marcadores, estilos de linha e rótulos também diferenciam.
"""
from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Dict, Optional, Sequence

from .core import vikor
from .io import ErroDeEntrada
from .models import Problema
from .sensitivity import eventos_v, segmentos_v

VERMELHO, PETROLEO, CINZA, CINZA_CLARO, CARVAO = "#B71C1C", "#1E3A5F", "#64748B", "#CBD5E1", "#1E293B"


def _plt():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        raise ErroDeEntrada("Para gerar gráficos instale o matplotlib: pip install matplotlib") from None
    plt.rcParams.update({"font.size": 12, "axes.titlesize": 14, "axes.labelsize": 12,
                         "text.color": CARVAO, "axes.labelcolor": CARVAO, "axes.edgecolor": CARVAO,
                         "xtick.color": CARVAO, "ytick.color": CARVAO,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "figure.facecolor": "white", "axes.facecolor": "white"})
    return plt


def _virgula(x, _pos=None):
    return f"{x:g}".replace(".", ",")


def _estilo(r, j):
    """(cor, marcador, papel) da alternativa j conforme o conjunto de compromisso."""
    if j == r.conjunto[0]:
        return VERMELHO, "o", "Solução de compromisso"
    if j in r.conjunto:
        return PETROLEO, "D", "Demais do conjunto de compromisso"
    return CINZA, "s", "Demais alternativas"


def _rotular(ax, nomes, xs, ys, fonte=12):
    """Rótulos junto aos pontos, escolhendo o canto que não encosta em outro ponto nem rótulo."""
    ax.figure.canvas.draw()
    ponto = [ax.transData.transform((x, y)) for x, y in zip(xs, ys)]
    candidatos = [(10, 8), (10, -18), (-30, 8), (-30, -18), (10, 24), (-30, 24)]
    caixas = []

    def caixa(p, dx, dy):
        return (p[0] + dx - 2, p[1] + dy - 2, p[0] + dx + 6 + 9 * len(nomes[0]), p[1] + dy + fonte + 4)

    def bate(c, o):
        return not (c[2] < o[0] or c[0] > o[2] or c[3] < o[1] or c[1] > o[3])

    for k, (nome, p) in enumerate(zip(nomes, ponto)):
        outros = [(q[0] - 9, q[1] - 9, q[0] + 9, q[1] + 9) for m, q in enumerate(ponto) if m != k] + caixas
        escolhido = next(((dx, dy) for dx, dy in candidatos if not any(bate(caixa(p, dx, dy), o) for o in outros)), candidatos[0])
        caixas.append(caixa(p, *escolhido))
        ax.annotate(nome, (xs[k], ys[k]), xytext=escolhido, textcoords="offset points", fontsize=fonte)


def _separar(alturas, minimo):
    """Afasta rótulos que ficariam a menos de `minimo` uns dos outros, mantendo a ordem vertical."""
    ordem = sorted(range(len(alturas)), key=lambda k: alturas[k])
    novas = list(alturas)
    for anterior, atual in zip(ordem, ordem[1:]):
        if novas[atual] - novas[anterior] < minimo:
            novas[atual] = novas[anterior] + minimo
    return novas


def _salvar(fig, caminho, sobrescrever, dpi):
    destino = Path(caminho)
    if destino.exists() and not sobrescrever:
        raise ErroDeEntrada(f'O arquivo "{destino}" já existe. Escolha outro nome ou use --sobrescrever.')
    if not destino.parent.exists():
        raise ErroDeEntrada(f'A pasta "{destino.parent}" não existe. Crie a pasta ou escolha outro caminho.')
    fig.savefig(destino, dpi=dpi, bbox_inches="tight")
    return destino


def grafico_s_r(problema: Problema, caminho, v: float = 0.5, titulo: Optional[str] = None,
                sobrescrever: bool = False, dpi: int = 200, **kw) -> Path:
    """Dispersão S x R com o ponto ideal das medidas (S*, R*)."""
    plt = _plt()
    r = vikor(problema, v=v, **kw)
    fig, ax = plt.subplots(figsize=(7.5, 5.5))
    ax.axvline(min(r.S), color=CINZA_CLARO, ls="--", lw=1.2, zorder=1)
    ax.axhline(min(r.R), color=CINZA_CLARO, ls="--", lw=1.2, zorder=1)
    ax.plot([min(r.S)], [min(r.R)], marker="+", ms=16, mew=2.2, color=CARVAO, ls="", label="Ponto ideal das medidas (S*, R*)", zorder=2)
    mostrados = set()
    for j, nome in enumerate(r.alternativas):
        cor, marcador, papel = _estilo(r, j)
        ax.scatter(r.S[j], r.R[j], s=150 if papel.startswith("Solução") else 90, color=cor, marker=marcador,
                   edgecolor=CARVAO, linewidth=1, zorder=3, label=None if papel in mostrados else papel)
        mostrados.add(papel)
    ax.autoscale_view()
    _rotular(ax, r.alternativas, r.S, r.R)
    ax.set_xlabel("S (utilidade de grupo; menor é melhor)")
    ax.set_ylabel("R (arrependimento individual; menor é melhor)")
    ax.set_title(titulo or f"S × R com v = {_virgula(v)}")
    for eixo in (ax.xaxis, ax.yaxis):
        eixo.set_major_formatter(plt.FuncFormatter(_virgula))
    ax.legend(frameon=False, fontsize=10, loc="best")
    destino = _salvar(fig, caminho, sobrescrever, dpi)
    plt.close(fig)
    return destino


def grafico_q_v(problema: Problema, caminho, v: float = 0.5, titulo: Optional[str] = None,
                sobrescrever: bool = False, dpi: int = 200, **kw) -> Path:
    """Q em função de v (retas exatas), com faixas em que C1 falha e pontos em que o líder muda."""
    plt = _plt()
    kw.pop("v", None)
    q0, q1 = vikor(problema, v=0.0, **kw).Q, vikor(problema, v=1.0, **kw).Q
    ref = vikor(problema, v=v, **kw)
    segs = segmentos_v(problema, **kw)
    fig, ax = plt.subplots(figsize=(8.5, 5.5))
    pos_rotulo = {}
    for s in segs:
        if not s.c1:
            ax.axvspan(s.v_ini, s.v_fim, color="#FEF2F2", zorder=0)
    for j, nome in enumerate(ref.alternativas):
        cor, _, papel = _estilo(ref, j)
        destaque = papel.startswith("Solução")
        ax.plot([0, 1], [q0[j], q1[j]], color=cor, lw=3.2 if destaque else 2 if j in ref.conjunto else 1.6,
                ls="-" if j in ref.conjunto else "--", zorder=3 if destaque else 2)
        pos_rotulo[j] = (nome, cor)
    alturas = _separar([q1[j] for j in sorted(pos_rotulo)], 0.055)
    for altura, j in zip(alturas, sorted(pos_rotulo)):
        nome, cor = pos_rotulo[j]
        ax.annotate(nome, (1.01, altura), va="center", fontsize=11, color=cor)
    for e in eventos_v(segs):
        if e["lider_mudou"]:
            ax.axvline(e["v"], color=CARVAO, ls="--", lw=1.2)
            ax.annotate(f"líder muda em v = {_virgula(round(e['v'], 4))}", (e["v"], 1.04), ha="center", fontsize=10)
    ax.axvline(v, color=CINZA, ls=":", lw=1.4)
    ax.set_xlim(-0.02, 1.08)
    ax.set_ylim(-0.04, 1.12)
    ax.set_xlabel("v  (0 = só arrependimento R; 1 = só utilidade de grupo S)")
    ax.set_ylabel("Q (menor é melhor)")
    ax.set_title(titulo or "Q em função de v")
    ax.annotate("Fundo rosado: C1 não atendida. Linha vertical tracejada: o líder muda. Pontilhada: v informado.",
                (0.0, -0.2), xycoords="axes fraction", fontsize=9, color=CINZA)
    for eixo in (ax.xaxis, ax.yaxis):
        eixo.set_major_formatter(plt.FuncFormatter(_virgula))
    destino = _salvar(fig, caminho, sobrescrever, dpi)
    plt.close(fig)
    return destino


def grafico_conjuntos_de_pesos(problema: Problema, conjuntos: Dict[str, Sequence[float]], caminho, v: float = 0.5,
                               titulo: Optional[str] = None, sobrescrever: bool = False, dpi: int = 200, **kw) -> Path:
    """Q de cada alternativa em cada conjunto de pesos (um painel por conjunto)."""
    if len(conjuntos) < 2:
        raise ErroDeEntrada("O comparativo precisa de ao menos 2 conjuntos de pesos no arquivo do caso.")
    plt = _plt()
    n = len(conjuntos)
    colunas = min(3, n)
    linhas = -(-n // colunas)
    fig, eixos = plt.subplots(linhas, colunas, figsize=(4.2 * colunas, 3.4 * linhas), sharey=True, squeeze=False)
    for k, (nome, pesos) in enumerate(conjuntos.items()):
        ax = eixos[k // colunas][k % colunas]
        r = vikor(dataclasses.replace(problema, pesos=tuple(pesos)), v=v, **kw)
        cores = [_estilo(r, j)[0] for j in range(len(r.Q))]
        barras = ax.bar(r.alternativas, r.Q, color=cores, edgecolor=CARVAO, linewidth=0.8)
        for barra, j in zip(barras, range(len(r.Q))):
            if j in r.conjunto:
                barra.set_hatch("" if j == r.conjunto[0] else "//")
            ax.annotate(_virgula(round(r.Q[j], 3)), (j, r.Q[j]), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=9)
        ax.set_title(f"{nome}: {', '.join(r.solucao)}", fontsize=12)
        ax.set_ylim(0, 1.15)
    for k in range(n, linhas * colunas):
        eixos[k // colunas][k % colunas].axis("off")
    for l in range(linhas):
        eixos[l][0].set_ylabel("Q (menor é melhor)")
    fig.suptitle(titulo or f"Q por conjunto de pesos (v = {_virgula(v)}). Vermelho: solução; azul com hachura: demais do conjunto",
                 fontsize=11, y=1.02)
    fig.tight_layout()
    destino = _salvar(fig, caminho, sobrescrever, dpi)
    plt.close(fig)
    return destino

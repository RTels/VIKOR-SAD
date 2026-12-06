"""Textos de saída em português: terminal (texto simples) ou relatório (Markdown).

Tabelas em colunas simples, com cabeçalho, sem desenho em ASCII e sem cor ou emoji: leem bem em leitor de tela.
Números com vírgula decimal. Todo texto de interface fica aqui, em um só lugar.
"""
from __future__ import annotations

import math
from typing import List, Sequence

from .benchmarks import electre_ii, promethee_linear, topsis
from .core import vikor
from .models import Problema, Resultado
from .sensitivity import eventos_v, estabilidade_pesos, segmentos_v, tradeoffs

TOL = 1e-9


def num(x: float, d: int = 3) -> str:
    if x == math.inf:
        return "infinito"
    return f"{x:.{d}f}".replace(".", ",")


def lista(nomes: Sequence[str]) -> str:
    return ", ".join(nomes)


def titulo(texto: str, md: bool, nivel: int = 2) -> str:
    return f"{'#' * nivel} {texto}\n" if md else f"{texto}\n"


def tabela(cabecalho: Sequence[str], linhas: Sequence[Sequence[str]], md: bool) -> str:
    linhas = [[str(c) for c in l] for l in linhas]
    if md:
        out = ["| " + " | ".join(cabecalho) + " |", "|" + "|".join(["---"] * len(cabecalho)) + "|"]
        out += ["| " + " | ".join(l) + " |" for l in linhas]
        return "\n".join(out) + "\n"
    larg = [max(len(str(c)) for c in col) for col in zip(cabecalho, *linhas)]
    fmt = lambda l: "  ".join(str(c).ljust(w) for c, w in zip(l, larg)).rstrip()
    return "\n".join([fmt(cabecalho)] + [fmt(l) for l in linhas]) + "\n"


# ---------------------------------------------------------------------------- resultado ------

def _melhor_em(r: Resultado, a1: int) -> str:
    em_s, em_r = r.S[a1] <= min(r.S) + TOL, r.R[a1] <= min(r.R) + TOL
    nome = r.alternativas[a1]
    if em_s and em_r:
        return f"{nome} é a melhor em S e em R."
    if em_s:
        return f"{nome} é a melhor em S, mas não em R."
    if em_r:
        return f"{nome} é a melhor em R, mas não em S."
    return f"{nome} não é a melhor nem em S nem em R."


def explicar_resultado(r: Resultado) -> dict:
    """Frases em português sobre o resultado: titulo, motivo (vazio se solução única), c1 e c2."""
    a1, a2 = r.ranking_Q[0], r.ranking_Q[1]
    nomes = r.alternativas
    gap = r.Q[a2] - r.Q[a1]
    if r.unica:
        titulo, motivo = f"Solução de compromisso: {nomes[r.conjunto[0]]} (solução única).", ""
    else:
        titulo = f"Conjunto de compromisso: {lista(r.solucao)}. Não há uma única vencedora."
        if not r.c1 and r.c2:
            motivo = (f"C1 não foi atendida. A vantagem de {nomes[a1]} sobre {nomes[a2]} é pequena demais; "
                      "entram no conjunto todas as alternativas a menos de DQ de distância em Q.")
        elif r.c1 and not r.c2:
            motivo = (f"C2 não foi atendida. {nomes[a1]} lidera em Q, mas não é a melhor em S nem em R; "
                      f"entram {nomes[a1]} e {nomes[a2]}.")
        else:
            motivo = ("C1 e C2 não foram atendidas. Vale a regra adotada neste sistema "
                      "(ver docs/notas_metodologicas.md).")
    return {
        "titulo": titulo, "motivo": motivo,
        "c1": f"{'atendida' if r.c1 else 'NÃO atendida'}. Q da 2ª menos Q da 1ª = {num(gap)}; mínimo DQ = {num(r.DQ)}.",
        "c2": f"{'atendida' if r.c2 else 'NÃO atendida'}. {_melhor_em(r, a1)}",
    }


def texto_resultado(nome_caso: str, problema: Problema, pesos_nome: str, r: Resultado, md: bool = False) -> str:
    n, J = problema.n_criterios, problema.n_alternativas
    nomes, e = r.alternativas, explicar_resultado(r)
    out = [f"Caso: {nome_caso} | {J} alternativas, {n} critérios | pesos: {pesos_nome} | v = {num(r.v, 2)}\n\n",
           e["titulo"] + "\n"]
    if e["motivo"]:
        out.append("Motivo: " + e["motivo"] + "\n")
    out.append("\nCondições:\n")
    out.append(f"  C1, vantagem aceitável: {e['c1']}\n")
    out.append(f"  C2, estabilidade: {e['c2']}\n")
    out.append("\nRanking por Q (em Q, S e R, menor valor é melhor):\n")
    linhas = [[str(k + 1), nomes[j], num(r.Q[j]), num(r.S[j]), num(r.R[j]),
               "sim" if j in r.conjunto else "não"] for k, j in enumerate(r.ranking_Q)]
    out.append(tabela(["Posição", "Alternativa", "Q", "S", "R", "No conjunto"], linhas, md))
    out.append("\nPesos usados (normalizados): " + "; ".join(f"{c} {num(w)}" for c, w in zip(problema.criterios, r.pesos)) + ".\n")
    if r.avisos:
        out.append("\nAvisos:\n" + "".join(f"  - {a}\n" for a in r.avisos))
    return "".join(out)


# ---------------------------------------------------------------------- sensibilidade ao v ----

def descrever_evento(nomes: Sequence[str], e: dict) -> str:
    """Frase sobre um ponto de mudança de `eventos_v` (sem o valor de v)."""
    partes = []
    if e["lider_mudou"]:
        partes.append(f"o líder passa de {nomes[e['lider_antes']]} para {nomes[e['lider_depois']]}")
    if e["c1_mudou"]:
        partes.append("C1 passa de " + ("atendida para não atendida" if e["c1_antes"] else "não atendida para atendida"))
    return "; ".join(partes) or "a ordem das alternativas ou o conjunto de compromisso muda"


def texto_sensibilidade_v(problema: Problema, md: bool = False, **kw) -> str:
    nomes = problema.alternativas
    segs = segmentos_v(problema, **kw)
    out = [titulo("Sensibilidade ao parâmetro v", md),
           "Cálculo próprio: os artigos usam só v = 0,5. Q é linear em v, então os pontos de mudança são exatos.\n",
           "Faixas de v com o mesmo resultado:\n"]
    linhas = [[f"{num(s.v_ini, 4)} a {num(s.v_fim, 4)}", nomes[s.lider], "atendida" if s.c1 else "NÃO atendida",
               lista(nomes[j] for j in s.conjunto)] for s in segs]
    out.append(tabela(["Faixa de v", "Líder", "C1", "Conjunto de compromisso"], linhas, md))
    eventos = eventos_v(segs)
    if not eventos:
        out.append("O resultado não muda em nenhum valor de v.\n")
    else:
        linhas_ev = ["Pontos exatos de mudança:\n"]
        for e in eventos:
            linhas_ev.append(f"  - v = {num(e['v'], 4)}: {descrever_evento(nomes, e)}.\n")
        out.append("".join(linhas_ev))
    return "\n".join(out)


# --------------------------------------------------------------------------- estabilidade -----

def texto_estabilidade(problema: Problema, modo: str, md: bool = False, **kw) -> str:
    significado = ("o conjunto de compromisso não muda" if modo == "conjunto"
                   else "a mesma alternativa continua em 1º lugar por Q")
    out = [titulo("Estabilidade dos pesos", md),
           f"Faixa em que cada peso pode variar, um de cada vez, enquanto {significado}. "
           "Os demais pesos mantêm suas proporções.\n"]
    linhas = [[problema.criterios[iv.criterio], num(iv.peso_inicial), f"{num(iv.w_inf)} a {num(iv.w_sup)}"]
              for iv in estabilidade_pesos(problema, modo=modo, **kw)]
    out.append(tabela(["Critério", "Peso inicial", "Faixa estável"], linhas, md))
    return "\n".join(out)


# ----------------------------------------------------------------------------- trade-offs ----

def texto_tradeoffs(problema: Problema, i: int, md: bool = False) -> str:
    ref = problema.criterios[i]
    out = [titulo(f"Trade-offs implícitos (referência: {ref})", md),
           f"Quantas unidades de {ref} o modelo considera equivalentes a 1 unidade de cada critério:\n"]
    linhas = [[c, num(t, 2)] for c, t in zip(problema.criterios, tradeoffs(problema, i))]
    out.append(tabela(["Critério", f"Unidades de {ref} por 1 unidade do critério"], linhas, md))
    return "\n".join(out)


def texto_pesos(problema: Problema, pesos: Sequence[float], md: bool = False) -> str:
    return tabela(["Critério", "Peso"], [[c, num(w)] for c, w in zip(problema.criterios, pesos)], md)


# ---------------------------------------------------------------------------- benchmarks ------

def texto_benchmarks(problema: Problema, md: bool = False, **kw) -> str:
    nomes, J = problema.alternativas, problema.n_alternativas
    r = vikor(problema, **kw)
    tv, tl = topsis(problema, "vetorial"), topsis(problema, "linear")
    pr, el = promethee_linear(problema), electre_ii(problema)
    out = [titulo("Comparação com outros métodos", md),
           "TOPSIS: C* maior é melhor. PROMETHEE: Φ maior é melhor. ELECTRE II: d* menor é melhor.\n"]
    linhas = [[nomes[j], num(r.Q[j]), num(tv.C_estrela[j]), num(tl.C_estrela[j]), num(pr.Phi[j]), num(el.d_estrela[j])]
              for j in range(J)]
    out.append(tabela(["Alternativa", "Q (VIKOR)", "C* vetorial", "C* linear", "Φ", "d*"], linhas, md))
    melhores = {
        "VIKOR": nomes[r.ranking_Q[0]], "TOPSIS vetorial": nomes[tv.ranking[0]],
        "TOPSIS linear": nomes[tl.ranking[0]], "PROMETHEE": nomes[pr.ranking[0]],
        "ELECTRE II (menor d*)": nomes[min(range(J), key=lambda j: el.d_estrela[j])],
    }
    out.append("Melhor alternativa por método: " + "; ".join(f"{k}: {v}" for k, v in melhores.items()) + ".\n")
    c = sum(r.S)
    dif_phi = max(abs(pr.Phi[j] - (-J * r.S[j] + c)) for j in range(J))
    Cmax = max(r.pesos)
    dif_d = max(abs(el.d_estrela[j] - r.R[j] / Cmax) for j in range(J))
    out.append("Identidades verificadas nos dados:\n"
               f"  - PROMETHEE: Φ = -J·S + c, diferença máxima {dif_phi:.1e} ({'confere' if dif_phi < 1e-9 else 'NÃO confere'}).\n"
               f"  - ELECTRE II: d* = R / max(w), diferença máxima {dif_d:.1e} ({'confere' if dif_d < 1e-9 else 'NÃO confere'}).\n")
    return "\n".join(out)


# ----------------------------------------------------------------------------- relatório ------

def relatorio_markdown(nome_caso: str, problema: Problema, pesos_nome: str, r: Resultado, modo_estabilidade: str = "conjunto", **kw) -> str:
    """Relatório completo em Markdown: resultado, sensibilidade ao v, estabilidade, trade-offs e comparação."""
    partes = [f"# Relatório VIKOR: {nome_caso}\n",
              "## Resultado\n", texto_resultado(nome_caso, problema, pesos_nome, r, md=True),
              texto_sensibilidade_v(problema, md=True, **kw),
              texto_estabilidade(problema, modo_estabilidade, md=True, **kw),
              texto_tradeoffs(problema, 1 if problema.n_criterios > 1 else 0, md=True),
              texto_benchmarks(problema, md=True, **kw),
              "Gerado por vikor-sad. Fórmulas conforme Opricovic & Tzeng (2004; 2007). Sensibilidade ao v é cálculo próprio.\n"]
    return "\n".join(partes)

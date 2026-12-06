"""Converte entrada da API em Problema e resultados do núcleo em JSON."""
from typing import Dict, List

from vikor_sad import Problema, electre_ii, promethee_linear, topsis, vikor
from vikor_sad.io import ErroDeEntrada
from vikor_sad.relatorio import descrever_evento, explicar_resultado
from vikor_sad.sensitivity import (estabilidade_pesos, eventos_v, reavaliar_com_tradeoffs, segmentos_v,
                                   tradeoffs)

from .schemas import ParametrosIn, ProblemaIn

LIMITE_CRITERIOS = 50
LIMITE_ALTERNATIVAS = 200
LIMITE_ESTABILIDADE_CRITERIOS = 15       # a busca de estabilidade custa alguns segundos por critério
LIMITE_ESTABILIDADE_ALTERNATIVAS = 50


def problema_de(p: ProblemaIn) -> Problema:
    n, J = len(p.matriz), len(p.matriz[0]) if p.matriz else 0
    if n > LIMITE_CRITERIOS or J > LIMITE_ALTERNATIVAS:
        raise ErroDeEntrada(f"O limite é {LIMITE_CRITERIOS} critérios e {LIMITE_ALTERNATIVAS} alternativas "
                            f"(recebido: {n} e {J}). Reduza o problema.")
    try:
        return Problema(matriz=p.matriz, tipos=p.tipos, pesos=p.pesos, alternativas=p.alternativas, criterios=p.criterios)
    except ValueError as e:
        raise ErroDeEntrada(f"Dados inválidos: {e} Confira a tabela de alternativas, critérios e pesos.") from None


def opcoes(par: ParametrosIn, com_v: bool = True) -> dict:
    kw = dict(dq=par.dq, c2=par.c2, normalizar_pesos=par.normalizar_pesos)
    if com_v:
        kw["v"] = par.v
    return kw


def problema_para_json(p: Problema) -> dict:
    return {"alternativas": list(p.alternativas), "criterios": list(p.criterios), "tipos": list(p.tipos),
            "matriz": [list(l) for l in p.matriz], "pesos": list(p.pesos)}


def resultado_json(problema: Problema, r) -> dict:
    a1, a2 = r.ranking_Q[0], r.ranking_Q[1]
    return {
        "v": r.v, "dq": r.DQ, "c1": r.c1, "c2": r.c2, "unica": r.unica,
        "solucao": list(r.solucao), "conjunto": list(r.conjunto),
        "diferenca_q": r.Q[a2] - r.Q[a1],
        "alternativas": list(r.alternativas), "criterios": list(problema.criterios),
        "pesos_usados": list(r.pesos), "f_estrela": list(r.f_estrela), "f_menos": list(r.f_menos),
        "ranking": [{"posicao": k + 1, "indice": j, "alternativa": r.alternativas[j], "Q": r.Q[j], "S": r.S[j],
                     "R": r.R[j], "no_conjunto": j in r.conjunto} for k, j in enumerate(r.ranking_Q)],
        "explicacao": explicar_resultado(r),
        "avisos": list(r.avisos),
    }


def resolver(entrada) -> dict:
    problema = problema_de(entrada.problema)
    return resultado_json(problema, vikor(problema, **opcoes(entrada.parametros)))


def sensibilidade_v(entrada) -> dict:
    problema = problema_de(entrada.problema)
    kw = opcoes(entrada.parametros, com_v=False)
    nomes = problema.alternativas
    segs = segmentos_v(problema, **kw)
    q0, q1 = vikor(problema, v=0.0, **kw).Q, vikor(problema, v=1.0, **kw).Q
    return {
        "v_informado": entrada.parametros.v,
        "retas": [{"alternativa": nomes[j], "q0": q0[j], "q1": q1[j]} for j in range(len(nomes))],
        "segmentos": [{"v_ini": s.v_ini, "v_fim": s.v_fim, "lider": nomes[s.lider], "c1": s.c1, "c2": s.c2,
                       "conjunto": [nomes[j] for j in s.conjunto]} for s in segs],
        "eventos": [{"v": e["v"], "lider_mudou": e["lider_mudou"], "c1_mudou": e["c1_mudou"],
                     "descricao": descrever_evento(nomes, e)} for e in eventos_v(segs)],
    }


def estabilidade(entrada) -> dict:
    problema = problema_de(entrada.problema)
    if (problema.n_criterios > LIMITE_ESTABILIDADE_CRITERIOS
            or problema.n_alternativas > LIMITE_ESTABILIDADE_ALTERNATIVAS):
        raise ErroDeEntrada(f"A análise de estabilidade aceita até {LIMITE_ESTABILIDADE_CRITERIOS} critérios e "
                            f"{LIMITE_ESTABILIDADE_ALTERNATIVAS} alternativas (recebido: {problema.n_criterios} e "
                            f"{problema.n_alternativas}). Use um problema menor para essa análise.")
    kw = opcoes(entrada.parametros)
    intervalos = estabilidade_pesos(problema, modo=entrada.modo, **kw)
    return {"modo": entrada.modo,
            "intervalos": [{"criterio": problema.criterios[i.criterio], "peso_inicial": i.peso_inicial,
                            "w_inf": i.w_inf, "w_sup": i.w_sup} for i in intervalos]}


def tradeoffs_json(entrada) -> dict:
    problema = problema_de(entrada.problema)
    i = entrada.criterio_referencia
    if i >= problema.n_criterios:
        raise ErroDeEntrada(f"Critério de referência {i + 1} não existe (o problema tem {problema.n_criterios}).")
    try:
        valores = tradeoffs(problema, i)
    except ValueError as e:
        raise ErroDeEntrada(f"{e} Escolha outro critério de referência.") from None
    saida = {"referencia": problema.criterios[i],
             "tradeoffs": [{"criterio": c, "valor": None if v == float("inf") else v}
                           for c, v in zip(problema.criterios, valores)],
             "novos_pesos": None, "resultado": None}
    if entrada.tr is not None:
        if len(entrada.tr) != problema.n_criterios:
            raise ErroDeEntrada(f"Informe {problema.n_criterios} trade-offs (um por critério); recebidos {len(entrada.tr)}.")
        try:
            novo, r = reavaliar_com_tradeoffs(problema, i, tuple(entrada.tr), **opcoes(entrada.parametros))
        except ValueError as e:
            raise ErroDeEntrada(f"Trade-offs inválidos: {e}") from None
        saida["novos_pesos"] = list(novo.pesos)
        saida["resultado"] = resultado_json(novo, r)
    return saida


def comparacao(entrada) -> dict:
    problema = problema_de(entrada.problema)
    r = vikor(problema, **opcoes(entrada.parametros))
    tv, tl = topsis(problema, "vetorial"), topsis(problema, "linear")
    pr, el = promethee_linear(problema), electre_ii(problema)
    nomes, J = problema.alternativas, problema.n_alternativas
    c, Cmax = sum(r.S), max(r.pesos)
    return {
        "tabela": [{"alternativa": nomes[j], "Q": r.Q[j], "C_vetorial": tv.C_estrela[j], "C_linear": tl.C_estrela[j],
                    "Phi": pr.Phi[j], "d_estrela": el.d_estrela[j]} for j in range(J)],
        "melhores": {"VIKOR": nomes[r.ranking_Q[0]], "TOPSIS vetorial": nomes[tv.ranking[0]],
                     "TOPSIS linear": nomes[tl.ranking[0]], "PROMETHEE": nomes[pr.ranking[0]],
                     "ELECTRE II": nomes[min(range(J), key=lambda j: el.d_estrela[j])]},
        "identidades": {
            "promethee_phi": max(abs(pr.Phi[j] - (-J * r.S[j] + c)) for j in range(J)),
            "electre_d": max(abs(el.d_estrela[j] - r.R[j] / Cmax) for j in range(J)),
        },
    }

"""Interface de linha de comando em português. Exemplos:

  vikor-sad rodar data/drina_hidreletricas.json --pesos W3
  vikor-sad sensibilidade data/drina_hidreletricas.json --pesos W4 --tipo v
  vikor-sad interativo data/drina_hidreletricas.json --pesos W1
"""
from __future__ import annotations

import argparse
import sys
from typing import List, Optional

from .core import vikor
from .io import (Caso, ErroDeEntrada, carregar_caso, nome_de_cenarios, resultado_para_dict, salvar_json,
                 salvar_texto)
from .models import Problema
from .relatorio import (num, relatorio_markdown, texto_benchmarks, texto_estabilidade, texto_pesos,
                        texto_resultado, texto_sensibilidade_v, texto_tradeoffs)
from .sensitivity import reavaliar_com_tradeoffs, tradeoffs

EXEMPLOS = """exemplos:
  vikor-sad rodar data/drina_hidreletricas.json --pesos W3
  vikor-sad sensibilidade data/drina_hidreletricas.json --pesos W4 --tipo v
  vikor-sad tradeoffs data/drina_hidreletricas.json --pesos W1 --criterio Custos
  vikor-sad interativo data/drina_hidreletricas.json --pesos W1
  vikor-sad graficos data/drina_hidreletricas.json --pesos W4 --pasta .
  vikor-sad relatorio data/alpinista.json --saida relatorio_alpinista.md
"""


class _Formatador(argparse.RawDescriptionHelpFormatter):
    def add_usage(self, usage, actions, groups, prefix=None):
        super().add_usage(usage, actions, groups, "uso: " if prefix is None else prefix)


class _Parser(argparse.ArgumentParser):
    def error(self, mensagem):
        raise ErroDeEntrada(f"{mensagem}. Veja as opções com: {self.prog} --ajuda")


def _decimal(texto: str) -> float:
    try:
        return float(texto.replace(",", "."))
    except ValueError:
        raise argparse.ArgumentTypeError(f'"{texto}" não é um número') from None


def _parser() -> argparse.ArgumentParser:
    p = _Parser(prog="vikor-sad", add_help=False, formatter_class=_Formatador,
                description="Apoio à decisão multicritério com o método VIKOR (solução de compromisso).",
                epilog=EXEMPLOS)
    p.add_argument("-h", "--ajuda", "--help", action="help", help="mostra esta ajuda")
    p._optionals.title, p._positionals.title = "opções", "comandos"

    comum = _Parser(add_help=False)
    comum.add_argument("caso", help="arquivo do caso (.json ou .csv)")
    comum.add_argument("--pesos", metavar="NOME", help="conjunto de pesos do arquivo JSON (ex.: W3)")
    comum.add_argument("--v", type=_decimal, default=0.5, metavar="V", help="peso da utilidade de grupo, de 0 a 1 (padrão 0,5)")
    comum.add_argument("--dq", type=_decimal, default=None, metavar="DQ", help="limiar de C1 (padrão 1/(J-1))")
    comum.add_argument("--c2", choices=["S_ou_R", "S_e_R"], default="S_ou_R", help="regra de C2 (padrão S_ou_R)")
    comum.add_argument("--sem-normalizar", action="store_true", help="usa os pesos como estão, sem somar 1")

    sub = p.add_subparsers(dest="comando", metavar="comando", parser_class=_Parser)
    sub.required = True

    def novo(nome, ajuda):
        s = sub.add_parser(nome, parents=[comum], add_help=False, formatter_class=_Formatador, help=ajuda, description=ajuda)
        s.add_argument("-h", "--ajuda", "--help", action="help", help="mostra esta ajuda")
        s._optionals.title, s._positionals.title = "opções", "argumentos"
        return s

    s = novo("rodar", "calcula S, R, Q e a solução de compromisso")
    s.add_argument("--saida", metavar="ARQ.json", help="grava o resultado em JSON")
    s.add_argument("--sobrescrever", action="store_true", help="permite substituir um arquivo existente")

    s = novo("sensibilidade", "mostra como o resultado muda com v ou com cada peso")
    s.add_argument("--tipo", choices=["v", "pesos"], default="v", help="o que variar (padrão v)")
    s.add_argument("--modo", choices=["conjunto", "lider"], default="conjunto",
                   help="para --tipo pesos: manter o conjunto de compromisso ou o 1º lugar")

    s = novo("tradeoffs", "mostra os trade-offs implícitos e, com --tr, recalcula os pesos")
    s.add_argument("--criterio", default="1", metavar="NOME|N", help="critério de referência: nome ou posição (padrão 1)")
    s.add_argument("--tr", nargs="+", type=_decimal, metavar="X",
                   help="trade-offs do decisor, um por critério (use 1 no critério de referência)")

    novo("benchmarks", "compara com TOPSIS, PROMETHEE e ELECTRE II")

    s = novo("relatorio", "grava um relatório completo em Markdown")
    s.add_argument("--saida", metavar="ARQ.md", help="arquivo de saída (padrão relatorio_<caso>.md)")
    s.add_argument("--sobrescrever", action="store_true", help="permite substituir um arquivo existente")

    s = novo("graficos", "grava gráficos em PNG: S x R, Q em função de v e comparativo de pesos (requer matplotlib)")
    s.add_argument("--pasta", default=".", metavar="PASTA", help="pasta de saída (padrão: pasta atual)")
    s.add_argument("--sobrescrever", action="store_true", help="permite substituir arquivos existentes")

    s = novo("interativo", "modo guiado: ver resultado, corrigir trade-offs e recalcular")
    s.add_argument("--cenarios", metavar="ARQ.json", help="arquivo onde as rodadas são salvas (padrão com data e hora)")
    return p


# ------------------------------------------------------------------------------- utilidades ----

def _kw(args) -> dict:
    return dict(v=args.v, dq=args.dq, c2=args.c2, normalizar_pesos=not args.sem_normalizar)


def _kw_sem_v(args) -> dict:
    k = _kw(args)
    k.pop("v")
    return k


def _criterio(problema: Problema, texto: str) -> int:
    t = str(texto).strip()
    if t.isdigit() and 1 <= int(t) <= problema.n_criterios:
        return int(t) - 1
    for i, nome in enumerate(problema.criterios):
        if nome.lower() == t.lower():
            return i
    opcoes = "; ".join(f"{i + 1} = {c}" for i, c in enumerate(problema.criterios))
    raise ErroDeEntrada(f'Critério "{texto}" não encontrado. Use o nome ou a posição. Opções: {opcoes}.')


# ------------------------------------------------------------------------------- comandos ------

def _rodar(args, caso: Caso):
    r = vikor(caso.problema, **_kw(args))
    print(texto_resultado(caso.nome, caso.problema, caso.pesos_nome, r))
    if args.saida:
        d = resultado_para_dict(caso.problema, r)
        d["caso"], d["pesos_nome"] = caso.nome, caso.pesos_nome
        print(f"Resultado gravado em {salvar_json(args.saida, d, args.sobrescrever)}.")
    else:
        print(f"Para ver o efeito de v: vikor-sad sensibilidade {args.caso} --tipo v")


def _sensibilidade(args, caso: Caso):
    kw = _kw_sem_v(args)
    if args.tipo == "v":
        print(texto_sensibilidade_v(caso.problema, **kw))
    else:
        print("Calculando as faixas de estabilidade (leva alguns segundos)...", file=sys.stderr)
        print(texto_estabilidade(caso.problema, args.modo, **kw))


def _tradeoffs(args, caso: Caso):
    p = caso.problema
    i = _criterio(p, args.criterio)
    print(texto_tradeoffs(p, i))
    if args.tr:
        if len(args.tr) != p.n_criterios:
            raise ErroDeEntrada(f"Informe {p.n_criterios} valores em --tr (um por critério, na ordem do arquivo); "
                                f"foram dados {len(args.tr)}. Use 1 no critério de referência.")
        try:
            novo, r = reavaliar_com_tradeoffs(p, i, tuple(args.tr), **_kw(args))
        except ValueError as e:
            raise ErroDeEntrada(f"Trade-offs inválidos: {e}") from None
        print("Novos pesos a partir dos trade-offs informados:\n")
        print(texto_pesos(p, novo.pesos))
        print(texto_resultado(caso.nome, novo, "trade-offs do decisor", r))


def _benchmarks(args, caso: Caso):
    print(texto_benchmarks(caso.problema, **_kw(args)))


def _relatorio(args, caso: Caso):
    r = vikor(caso.problema, **_kw(args))
    print("Calculando o relatório (leva alguns segundos)...", file=sys.stderr)
    texto = relatorio_markdown(caso.nome, caso.problema, caso.pesos_nome, r, **_kw_sem_v(args))
    destino = args.saida or f"relatorio_{caso.nome}.md"
    print(f"Relatório gravado em {salvar_texto(destino, texto, args.sobrescrever)}.")


def _graficos(args, caso: Caso):
    from pathlib import Path

    from . import viz
    pasta, kw, base = Path(args.pasta), _kw(args), caso.nome
    saidas = [viz.grafico_s_r(caso.problema, pasta / f"{base}_s_r.png", sobrescrever=args.sobrescrever, **kw),
              viz.grafico_q_v(caso.problema, pasta / f"{base}_q_v.png", sobrescrever=args.sobrescrever, **kw)]
    if len(caso.conjuntos_de_pesos) > 1:
        saidas.append(viz.grafico_conjuntos_de_pesos(caso.problema, caso.conjuntos_de_pesos, pasta / f"{base}_pesos.png",
                                                    sobrescrever=args.sobrescrever, **kw))
    else:
        print("Aviso: o caso tem um só conjunto de pesos; o comparativo de pesos não foi gerado.", file=sys.stderr)
    print("Gráficos gravados:\n" + "".join(f"  - {s}\n" for s in saidas))


# ----------------------------------------------------------------------- modo interativo -------

class _Fim(Exception):
    pass


def _perguntar(texto: str) -> str:
    try:
        resposta = input(texto).strip()
    except EOFError:
        raise _Fim() from None
    if resposta.lower() in ("q", "sair"):
        raise _Fim()
    return resposta


def _ler_tradeoff(rotulo: str, atual: float) -> Optional[float]:
    """Devolve o novo valor, ou None para manter o atual."""
    while True:
        resposta = _perguntar(f"{rotulo} [atual {num(atual, 2)}; Enter mantém]: ")
        if resposta == "":
            return None
        try:
            valor = float(resposta.replace(",", "."))
            if valor >= 0 and valor != float("inf"):
                return valor
        except ValueError:
            pass
        print("Valor inválido. Digite um número maior ou igual a zero, por exemplo 3,5, ou Enter para manter.")


def _interativo(args, caso: Caso):
    p = caso.problema
    kw = _kw(args)
    arquivo = args.cenarios or nome_de_cenarios(caso.nome)
    rodadas = []
    print("Modo interativo. Em qualquer pergunta, digite q para sair.\n")
    try:
        ref = _criterio(p, _perguntar("Critério de referência dos trade-offs (nome ou posição) [1]: ") or "1")
        pesos_nome = caso.pesos_nome
        while True:
            r = vikor(p, **kw)
            print()
            print(texto_resultado(caso.nome, p, pesos_nome, r))
            d = resultado_para_dict(p, r)
            d.update({"rodada": len(rodadas) + 1, "pesos_nome": pesos_nome})
            rodadas.append(d)
            salvar_json(arquivo, {"caso": caso.nome, "rodadas": rodadas}, sobrescrever=True)
            print(texto_tradeoffs(p, ref))
            if _perguntar("Deseja informar novos trade-offs? (s/N): ").lower() not in ("s", "sim"):
                break
            atuais = tradeoffs(p, ref)
            novos = []
            for k, nome in enumerate(p.criterios):
                if k == ref:
                    novos.append(1.0)
                elif atuais[k] == float("inf"):
                    print(f"{nome}: critério constante, sem trade-off.")
                    novos.append(0.0)
                else:
                    valor = _ler_tradeoff(f"1 unidade de {nome} vale quantas unidades de {p.criterios[ref]}?", atuais[k])
                    novos.append(atuais[k] if valor is None else valor)
            try:
                p, _ = reavaliar_com_tradeoffs(p, ref, tuple(novos))
            except ValueError as e:
                print(f"Não foi possível recalcular os pesos: {e} Tente de novo.")
                continue
            pesos_nome = "trade-offs do decisor"
            print("\nNovos pesos:\n")
            print(texto_pesos(p, p.pesos))
    except _Fim:
        print("\nSessão encerrada.")
    except ErroDeEntrada as e:
        print(f"Erro: {e}", file=sys.stderr)
        return 2
    print(f"{len(rodadas)} rodada(s) salva(s) em {arquivo}." if rodadas else "Nenhuma rodada foi salva.")
    return 0


# ----------------------------------------------------------------------------------- main -------

COMANDOS = {"rodar": _rodar, "sensibilidade": _sensibilidade, "tradeoffs": _tradeoffs,
            "benchmarks": _benchmarks, "relatorio": _relatorio, "graficos": _graficos}


def main(argv: Optional[List[str]] = None) -> int:
    try:
        args = _parser().parse_args(argv)
        caso = carregar_caso(args.caso, args.pesos)
        if args.comando == "interativo":
            return _interativo(args, caso)
        COMANDOS[args.comando](args, caso)
        return 0
    except ErroDeEntrada as e:
        print(f"Erro: {e}", file=sys.stderr)
        return 2
    except ValueError as e:                    # v fora de [0, 1] e outras validações do núcleo
        print(f"Erro: {e} Confira os valores informados.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())

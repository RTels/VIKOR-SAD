"""Leitura de casos (JSON ou CSV) e gravação de resultados, com mensagens de erro em português.

CSV: uma linha por critério, com as colunas  criterio, tipo, peso, <alternativa 1>, <alternativa 2>, ...
Aceita separador "," ou ";" (com ";" o decimal pode ser vírgula, como no Excel em português).
JSON: ver data/alpinista.json e data/drina_hidreletricas.json.
"""
from __future__ import annotations

import csv
import dataclasses
import json
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional, Tuple

from .models import Problema


class ErroDeEntrada(Exception):
    """Problema com arquivo ou dados do usuário. A mensagem diz o que houve e o que fazer."""


@dataclass(frozen=True)
class Caso:
    nome: str
    problema: Problema                       # com os pesos escolhidos
    pesos_nome: str
    pesos_disponiveis: Tuple[str, ...]
    conjuntos_de_pesos: Dict[str, Tuple[float, ...]] = dataclasses.field(default_factory=dict)


def _sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", str(texto)) if unicodedata.category(c) != "Mn").strip().lower()


def _tipo(texto: str, onde: str) -> str:
    t = _sem_acento(texto)
    if t in ("beneficio", "benefício", "max", "maximizar", "maior"):
        return "beneficio"
    if t in ("custo", "min", "minimizar", "menor"):
        return "custo"
    raise ErroDeEntrada(f'{onde}: tipo "{texto}" não reconhecido. Use "beneficio" (maior é melhor) ou "custo" (menor é melhor).')


def _numero(texto, onde: str, virgula_decimal: bool = False) -> float:
    try:
        bruto = str(texto).strip()
        return float(bruto.replace(",", ".") if virgula_decimal else bruto)
    except ValueError:
        raise ErroDeEntrada(f'{onde}: "{texto}" não é um número. Use ponto ou vírgula como separador decimal e deixe sem texto extra.') from None


def _montar(nome, matriz, tipos, pesos_por_nome, alternativas, criterios, pesos_escolhido) -> Caso:
    if not pesos_por_nome:
        raise ErroDeEntrada("Nenhum conjunto de pesos encontrado. Informe os pesos de cada critério.")
    if pesos_escolhido is None:
        pesos_escolhido = "padrao" if "padrao" in pesos_por_nome else next(iter(pesos_por_nome))
        if len(pesos_por_nome) > 1 and "padrao" not in pesos_por_nome:
            raise ErroDeEntrada("O caso tem vários conjuntos de pesos (" + ", ".join(pesos_por_nome)
                                + "). Escolha um com --pesos NOME.")
    if pesos_escolhido not in pesos_por_nome:
        raise ErroDeEntrada(f'Conjunto de pesos "{pesos_escolhido}" não existe. Disponíveis: ' + ", ".join(pesos_por_nome) + ".")
    try:
        problema = Problema(matriz=matriz, tipos=tipos, pesos=pesos_por_nome[pesos_escolhido],
                            alternativas=alternativas, criterios=criterios)
    except ValueError as e:
        raise ErroDeEntrada(f"Dados inválidos: {e} Confira a matriz, os tipos e os pesos no arquivo.") from None
    conjuntos = {k: tuple(float(x) for x in v) for k, v in pesos_por_nome.items()}
    return Caso(nome, problema, pesos_escolhido, tuple(pesos_por_nome), conjuntos)


def _ler_json(caminho: Path, pesos) -> Caso:
    try:
        d = json.loads(caminho.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ErroDeEntrada(f"O arquivo {caminho.name} não é um JSON válido (linha {e.lineno}, coluna {e.colno}: {e.msg}). "
                            "Corrija a sintaxe e tente de novo.") from None
    faltam = [k for k in ("matriz", "tipos", "pesos") if k not in d]
    if faltam:
        raise ErroDeEntrada(f"Faltam campos no JSON: {', '.join(faltam)}. Veja data/alpinista.json como modelo.")
    tipos = [_tipo(t, f"tipos[{i + 1}]") for i, t in enumerate(d["tipos"])]
    p = d["pesos"]
    pesos_por_nome = {"padrao": p} if isinstance(p, list) else dict(p)
    return _montar(caminho.stem, d["matriz"], tipos, pesos_por_nome, d.get("alternativas"), d.get("criterios"), pesos)


def caso_de_csv(texto: str, nome: str = "caso", pesos: Optional[str] = None, arquivo: str = "o CSV") -> Caso:
    """Monta um Caso a partir do texto de um CSV (formato descrito no topo do módulo)."""
    linhas_brutas = [l for l in texto.lstrip("\ufeff").splitlines() if l.strip()]
    if len(linhas_brutas) < 2:
        raise ErroDeEntrada(f"{arquivo} precisa de um cabeçalho e ao menos uma linha de critério.")
    sep = ";" if ";" in linhas_brutas[0] else ","
    linhas = list(csv.reader(linhas_brutas, delimiter=sep))
    cab = [c.strip() for c in linhas[0]]
    if _sem_acento(cab[0]) == "posicao" and "alternativa" in [_sem_acento(c) for c in cab]:
        raise ErroDeEntrada("Este arquivo é o resultado exportado (ranking), não os dados do problema. "
                            "Para reaproveitar os dados, use \"Baixar meus dados (CSV)\" ou o modelo de CSV.")
    if [_sem_acento(c) for c in cab[:3]] != ["criterio", "tipo", "peso"] or len(cab) < 5:
        raise ErroDeEntrada(f"O cabeçalho do CSV deve ser: criterio{sep}tipo{sep}peso{sep}A1{sep}A2{sep}... (ao menos 2 alternativas). "
                            f"Encontrado: {sep.join(cab)}.")
    alternativas = cab[3:]
    criterios, tipos, pesos_lista, matriz = [], [], [], []
    for n, linha in enumerate(linhas[1:], start=2):
        if len(linha) != len(cab):
            raise ErroDeEntrada(f"Linha {n}: tem {len(linha)} colunas e o cabeçalho tem {len(cab)}. Complete ou remova a linha.")
        criterios.append(linha[0].strip())
        tipos.append(_tipo(linha[1], f"Linha {n}"))
        pesos_lista.append(_numero(linha[2], f"Linha {n}, coluna peso", sep == ";"))
        matriz.append([_numero(v, f'Linha {n}, coluna "{a}"', sep == ";") for a, v in zip(alternativas, linha[3:])])
    return _montar(nome, matriz, tipos, {"padrao": pesos_lista}, alternativas, criterios, pesos)


def _ler_csv(caminho: Path, pesos) -> Caso:
    return caso_de_csv(caminho.read_text(encoding="utf-8-sig"), caminho.stem, pesos, f"O arquivo {caminho.name}")


def carregar_caso(caminho, pesos: Optional[str] = None) -> Caso:
    """Lê um caso de arquivo .json ou .csv. `pesos` escolhe o conjunto de pesos nomeado (JSON)."""
    p = Path(caminho)
    if not p.exists():
        raise ErroDeEntrada(f'Arquivo "{caminho}" não encontrado. Confira o caminho (pasta atual: {Path.cwd()}).')
    if p.suffix.lower() == ".json":
        return _ler_json(p, pesos)
    if p.suffix.lower() == ".csv":
        return _ler_csv(p, pesos)
    raise ErroDeEntrada(f'Formato "{p.suffix}" não suportado. Use um arquivo .json ou .csv.')


def _checar_saida(caminho: Path, sobrescrever: bool):
    if caminho.exists() and not sobrescrever:
        raise ErroDeEntrada(f'O arquivo "{caminho}" já existe. Escolha outro nome em --saida ou use --sobrescrever.')
    if not caminho.parent.exists():
        raise ErroDeEntrada(f'A pasta "{caminho.parent}" não existe. Crie a pasta ou escolha outro caminho.')


def salvar_texto(caminho, texto: str, sobrescrever: bool = False) -> Path:
    p = Path(caminho)
    _checar_saida(p, sobrescrever)
    p.write_text(texto, encoding="utf-8")
    return p


def salvar_json(caminho, objeto, sobrescrever: bool = False) -> Path:
    return salvar_texto(caminho, json.dumps(objeto, ensure_ascii=False, indent=2) + "\n", sobrescrever)


def nome_de_cenarios(nome_do_caso: str) -> str:
    """Nome padrão do arquivo de cenários, único por execução."""
    return f"cenarios_{nome_do_caso}_{datetime.now().strftime('%Y%m%d-%H%M%S')}.json"


def resultado_para_dict(problema: Problema, resultado) -> Dict:
    """Resultado serializável (JSON) com nomes de alternativas e critérios."""
    d = dataclasses.asdict(resultado)
    d["solucao"] = list(resultado.solucao)
    d["criterios"] = list(problema.criterios)
    d["tipos"] = list(problema.tipos)
    return d


def resultado_para_csv(resultado, separador: str = ";") -> str:
    """CSV do ranking. Com ";" usa vírgula decimal (Excel em português); com "," usa ponto."""
    def n(x):
        t = f"{x:.6f}".rstrip("0").rstrip(".") or "0"
        return t.replace(".", ",") if separador == ";" else t
    linhas = [separador.join(["posicao", "alternativa", "Q", "S", "R", "no_conjunto_de_compromisso"])]
    for k, j in enumerate(resultado.ranking_Q):
        linhas.append(separador.join([str(k + 1), resultado.alternativas[j], n(resultado.Q[j]), n(resultado.S[j]),
                                      n(resultado.R[j]), "sim" if j in resultado.conjunto else "nao"]))
    q = [resultado.Q[j] for j in resultado.ranking_Q]
    sim = lambda b: "sim" if b else "nao"
    linhas += ["", separador.join(["parametro_ou_conclusao", "valor"]),
               separador.join(["solucao", " ".join(resultado.solucao)]),
               separador.join(["solucao_unica", sim(resultado.unica)]),
               separador.join(["C1_vantagem_aceitavel", sim(resultado.c1)]),
               separador.join(["C2_estabilidade", sim(resultado.c2)]),
               separador.join(["v", n(resultado.v)]),
               separador.join(["DQ", n(resultado.DQ)]),
               separador.join(["Q2_menos_Q1", n(q[1] - q[0]) if len(q) > 1 else ""])]
    return "\r\n".join(linhas) + "\r\n"

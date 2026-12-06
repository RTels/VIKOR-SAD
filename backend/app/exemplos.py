"""Exemplos dos artigos e conferência dos resultados calculados com os valores publicados."""
import json
from pathlib import Path
from typing import Optional

from vikor_sad import vikor
from vikor_sad.io import ErroDeEntrada, carregar_caso

from .servicos import problema_para_json

DATA = Path(__file__).resolve().parent.parent / "data"

EXEMPLOS = {
    "alpinista": {
        "arquivo": "alpinista.json", "nome": "Alpinista iniciante",
        "descricao": "Três destinos de montanha, com risco (menor é melhor) e altitude (maior é melhor).",
        "fonte": "Opricovic & Tzeng (2004), seção 5, Tabelas 1 a 3",
    },
    "drina": {
        "arquivo": "drina_hidreletricas.json", "nome": "Usinas hidrelétricas do rio Drina",
        "descricao": "Seis projetos de reservatórios avaliados em 8 critérios econômicos, sociais e ambientais.",
        "fonte": "Opricovic & Tzeng (2007), seção 5, Tabelas 1 e 2",
    },
}
DIFERENCA_CONHECIDA_W5 = 0.004


def _referencias() -> dict:
    with open(DATA / "referencias_publicadas.json", encoding="utf-8") as f:
        return json.load(f)


def listar() -> list:
    saida = []
    for id_, meta in EXEMPLOS.items():
        caso = carregar_caso(DATA / meta["arquivo"], pesos=None if id_ == "alpinista" else "W1")
        saida.append({"id": id_, "nome": meta["nome"], "descricao": meta["descricao"], "fonte": meta["fonte"],
                      "pesos_escolhido": caso.pesos_nome, "conjuntos_de_pesos": {k: list(v) for k, v in caso.conjuntos_de_pesos.items()},
                      "problema": problema_para_json(caso.problema)})
    return saida


def _casas(texto: str) -> int:
    return len(texto.split(".")[1]) if "." in texto else 0


def conferir(id_: str, pesos: Optional[str] = None) -> dict:
    if id_ not in EXEMPLOS:
        raise ErroDeEntrada(f'Exemplo "{id_}" não existe. Disponíveis: ' + ", ".join(EXEMPLOS) + ".")
    ref_tudo = _referencias()
    meta = EXEMPLOS[id_]
    if id_ == "alpinista":
        caso, ref, pesos = carregar_caso(DATA / meta["arquivo"]), ref_tudo["alpinista"], "padrao"
    else:
        pesos = pesos or "W1"
        caso = carregar_caso(DATA / meta["arquivo"], pesos=pesos)
        if pesos not in ref_tudo["drina"] or pesos == "fonte":
            raise ErroDeEntrada(f'Conjunto de pesos "{pesos}" não existe. Disponíveis: W1, W2, W3, W4, W5.')
        ref = ref_tudo["drina"][pesos]
    r = vikor(caso.problema)
    itens = []
    for medida in ("Q", "S", "R"):
        for j, nome in enumerate(r.alternativas):
            publicado = ref[medida][j]
            calc = getattr(r, medida)[j]
            dif = abs(calc - float(publicado))
            if dif <= 0.5 * 10 ** (-_casas(publicado)) + 1e-9:
                status = "confere"
            elif id_ == "drina" and pesos == "W5" and dif <= DIFERENCA_CONHECIDA_W5:
                status = "diferença conhecida"
            else:
                status = "não confere"
            itens.append({"medida": medida, "alternativa": nome, "calculado": calc, "publicado": publicado,
                          "diferenca": dif, "status": status})
    resumo = {"confere": 0, "diferença conhecida": 0, "não confere": 0}
    for it in itens:
        resumo[it["status"]] += 1
    publicado_conjunto = list(ref["conjunto"])
    obs = ("Com os pesos impressos na Tabela 5 do artigo, alguns valores diferem do publicado por até 0,004. "
           "O ranking e o conjunto de compromisso coincidem; a causa da diferença não foi identificada."
           if (id_ == "drina" and pesos == "W5") else "")
    return {"exemplo": id_, "nome": meta["nome"], "pesos": pesos, "fonte": meta["fonte"], "itens": itens, "resumo": resumo,
            "conjunto": {"calculado": list(r.solucao), "publicado": publicado_conjunto,
                         "confere": list(r.solucao) == publicado_conjunto},
            "observacao": obs}

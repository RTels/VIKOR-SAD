"""Carrega os casos de data/ e compara valores calculados com os publicados."""
import json
import math
from pathlib import Path

import pytest

from vikor_sad import Problema

DATA = Path(__file__).resolve().parent.parent / "data"


def _json(nome):
    with open(DATA / nome, encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="session")
def referencias():
    return _json("referencias_publicadas.json")


@pytest.fixture(scope="session")
def alpinista():
    d = _json("alpinista.json")
    base = dict(tipos=d["tipos"], pesos=d["pesos"]["padrao"], alternativas=d["alternativas"], criterios=d["criterios"])
    return {"f": Problema(matriz=d["matriz"], **base),
            "phi": Problema(matriz=d["problema_phi"]["matriz"], **base)}


@pytest.fixture(scope="session")
def drina():
    """Dicionário com um Problema por conjunto de pesos (W1 a W5)."""
    d = _json("drina_hidreletricas.json")
    return {nome: Problema(matriz=d["matriz"], tipos=d["tipos"], pesos=pesos,
                           alternativas=d["alternativas"], criterios=d["criterios"])
            for nome, pesos in d["pesos"].items()}


def casas_decimais(texto):
    return len(texto.split(".")[1]) if "." in texto else 0


def confere(calculado, publicado):
    """True se o valor calculado coincide com o publicado após o arredondamento do impresso."""
    return abs(calculado - float(publicado)) <= 0.5 * 10 ** (-casas_decimais(publicado)) + 1e-9


def diferencas(calculados, publicados):
    """Lista (posição, calculado, publicado) dos valores fora do arredondamento."""
    return [(k, c, p) for k, (c, p) in enumerate(zip(calculados, publicados)) if not confere(c, p)]


def confere_ou_trunca(calculado, publicado):
    """Aceita arredondamento ou truncamento. [B] truncou 6 entradas das Tabelas 7 e 8 (notas, item 7)."""
    if confere(calculado, publicado):
        return True
    passo = 10 ** casas_decimais(publicado)
    return abs(math.floor(calculado * passo + 1e-9) / passo - float(publicado)) < 1e-12


def truncadas(calculados, publicados):
    """Posições em que o publicado coincide com o truncamento, mas não com o arredondamento."""
    return [k for k, (c, p) in enumerate(zip(calculados, publicados))
            if not confere(c, p) and confere_ou_trunca(c, p)]

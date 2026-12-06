"""Leitura de casos (JSON e CSV) e gravação, com mensagens de erro em português."""
import json
from pathlib import Path

import pytest

from vikor_sad import vikor
from vikor_sad.io import ErroDeEntrada, carregar_caso, resultado_para_dict, salvar_json, salvar_texto

DATA = Path(__file__).resolve().parent.parent / "data"


def test_json_alpinista_usa_pesos_padrao():
    caso = carregar_caso(DATA / "alpinista.json")
    assert caso.pesos_nome == "padrao" and caso.problema.n_alternativas == 3
    assert vikor(caso.problema).solucao == ("A2",)


def test_json_drina_exige_escolher_pesos_ou_usa_o_nome_dado():
    with pytest.raises(ErroDeEntrada, match="--pesos NOME"):
        carregar_caso(DATA / "drina_hidreletricas.json")
    caso = carregar_caso(DATA / "drina_hidreletricas.json", pesos="W3")
    assert caso.pesos_nome == "W3" and "W5" in caso.pesos_disponiveis
    assert vikor(caso.problema).solucao == ("A5", "A3", "A6")


def test_pesos_inexistentes_listam_as_opcoes():
    with pytest.raises(ErroDeEntrada, match="W1, W2, W3, W4, W5"):
        carregar_caso(DATA / "drina_hidreletricas.json", pesos="W9")


def test_csv_com_virgula(tmp_path):
    f = tmp_path / "carros.csv"
    f.write_text("criterio,tipo,peso,A,B,C\nPreço,custo,2,30,20,25\nConforto,beneficio,1,7,5,9\n", encoding="utf-8")
    caso = carregar_caso(f)
    assert caso.problema.alternativas == ("A", "B", "C")
    assert caso.problema.criterios == ("Preço", "Conforto")
    assert caso.problema.tipos == ("custo", "beneficio")


def test_csv_com_ponto_e_virgula_e_decimal_em_virgula_e_acentos(tmp_path):
    f = tmp_path / "excel.csv"
    f.write_text("Critério;Tipo;Peso;X;Y\nPreço;Custo;0,5;1,5;2,5\nQualidade;Benefício;0,5;8;6\n", encoding="utf-8-sig")
    caso = carregar_caso(f)
    assert caso.problema.matriz[0] == (1.5, 2.5)
    assert caso.problema.pesos == (0.5, 0.5)
    assert caso.problema.tipos == ("custo", "beneficio")


@pytest.mark.parametrize("conteudo,trecho", [
    ("criterio,tipo,peso,A,B\nX,custo,1,1,abc\n", 'Linha 2, coluna "B"'),
    ("criterio,tipo,peso,A,B\nX,talvez,1,1,2\n", "tipo"),
    ("criterio,tipo,peso,A,B\nX,custo,1,1\n", "Linha 2"),
    ("nome,tipo,peso,A,B\nX,custo,1,1,2\n", "cabeçalho"),
    ("criterio,tipo,peso,A,B\n", "cabeçalho e ao menos uma linha"),
    ("criterio,tipo,peso,A,B\nX,custo,-1,1,2\n", "Dados inválidos"),
])
def test_csv_invalido_da_mensagem_acionavel(tmp_path, conteudo, trecho):
    f = tmp_path / "ruim.csv"
    f.write_text(conteudo, encoding="utf-8")
    with pytest.raises(ErroDeEntrada, match=trecho):
        carregar_caso(f)


def test_arquivo_inexistente_extensao_e_json_quebrado(tmp_path):
    with pytest.raises(ErroDeEntrada, match="não encontrado"):
        carregar_caso(tmp_path / "nada.json")
    txt = tmp_path / "caso.txt"
    txt.write_text("x", encoding="utf-8")
    with pytest.raises(ErroDeEntrada, match=r"\.json ou \.csv"):
        carregar_caso(txt)
    quebrado = tmp_path / "q.json"
    quebrado.write_text('{"matriz": [1,', encoding="utf-8")
    with pytest.raises(ErroDeEntrada, match="JSON válido"):
        carregar_caso(quebrado)
    incompleto = tmp_path / "i.json"
    incompleto.write_text(json.dumps({"matriz": [[1, 2]]}), encoding="utf-8")
    with pytest.raises(ErroDeEntrada, match="Faltam campos"):
        carregar_caso(incompleto)


def test_salvar_nao_sobrescreve_sem_pedido(tmp_path):
    destino = tmp_path / "saida.json"
    salvar_json(destino, {"a": 1})
    with pytest.raises(ErroDeEntrada, match="--sobrescrever"):
        salvar_json(destino, {"a": 2})
    salvar_json(destino, {"a": 3}, sobrescrever=True)
    assert json.loads(destino.read_text(encoding="utf-8")) == {"a": 3}
    with pytest.raises(ErroDeEntrada, match="não existe"):
        salvar_texto(tmp_path / "pasta_inexistente" / "x.md", "t")


def test_resultado_serializavel_em_json():
    caso = carregar_caso(DATA / "alpinista.json")
    d = resultado_para_dict(caso.problema, vikor(caso.problema))
    assert d["solucao"] == ["A2"] and d["criterios"] == ["Risco", "Altitude (m)"]
    json.dumps(d)

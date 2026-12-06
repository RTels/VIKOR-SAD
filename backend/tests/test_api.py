"""API FastAPI: respostas, mensagens de erro em português, CSV e site estático."""
import io

import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from app.main import criar_app  # noqa: E402

cliente = TestClient(criar_app())


@pytest.fixture(scope="module")
def exemplos():
    return {e["id"]: e for e in cliente.get("/api/exemplos").json()}


def corpo(exemplo, pesos=None, **par):
    problema = dict(exemplo["problema"])
    if pesos:
        problema["pesos"] = exemplo["conjuntos_de_pesos"][pesos]
    return {"problema": problema, "parametros": par}


def test_saude():
    assert cliente.get("/api/saude").json() == {"status": "ok"}


def test_exemplos_trazem_problema_e_conjuntos_de_pesos(exemplos):
    assert set(exemplos) == {"alpinista", "drina"}
    assert list(exemplos["drina"]["conjuntos_de_pesos"]) == ["W1", "W2", "W3", "W4", "W5"]
    assert len(exemplos["drina"]["problema"]["matriz"]) == 8
    assert exemplos["alpinista"]["fonte"].startswith("Opricovic & Tzeng (2004)")


def test_resolver_alpinista_solucao_unica(exemplos):
    r = cliente.post("/api/resolver", json=corpo(exemplos["alpinista"])).json()
    assert r["solucao"] == ["A2"] and r["unica"] and r["c1"] and r["c2"]
    assert r["ranking"][0]["alternativa"] == "A2" and r["ranking"][0]["no_conjunto"]
    assert r["explicacao"]["titulo"] == "Solução de compromisso: A2 (solução única)."
    assert r["dq"] == 0.5 and r["diferenca_q"] == pytest.approx(1.0)


def test_resolver_drina_w3_conjunto_com_motivo(exemplos):
    r = cliente.post("/api/resolver", json=corpo(exemplos["drina"], "W3")).json()
    assert r["solucao"] == ["A5", "A3", "A6"] and not r["unica"] and not r["c1"] and r["c2"]
    assert "C1 não foi atendida" in r["explicacao"]["motivo"]
    assert any("normalizados" in a for a in r["avisos"])
    assert sum(r["pesos_usados"]) == pytest.approx(1.0)


def test_parametros_v_dq_e_c2(exemplos):
    r = cliente.post("/api/resolver", json=corpo(exemplos["alpinista"], v=0.3, dq=0.25, c2="S_e_R")).json()
    assert r["v"] == 0.3 and r["dq"] == 0.25


@pytest.mark.parametrize("mexer,trecho", [
    (lambda c: c["problema"].update(tipos=["max", "min"]), "tipo"),
    (lambda c: c["problema"].update(pesos=[1.0]), "pesos"),
    (lambda c: c["problema"].update(matriz=[[1.0, 2.0]], tipos=["custo"], pesos=[0.0]), "soma dos pesos"),
    (lambda c: c["parametros"].update(v=2), "v"),
    (lambda c: c["parametros"].update(c2="talvez"), "c2"),
    (lambda c: c["problema"].pop("matriz"), "matriz"),
])
def test_entradas_invalidas_dao_422_em_portugues(exemplos, mexer, trecho):
    c = corpo(exemplos["alpinista"])
    mexer(c)
    r = cliente.post("/api/resolver", json=c)
    assert r.status_code == 422
    detalhe = r.json()["detail"]
    assert isinstance(detalhe, str) and trecho in detalhe and ("Confira" in detalhe or "Dados inválidos" in detalhe)


def test_limite_de_tamanho(exemplos):
    c = corpo(exemplos["alpinista"])
    c["problema"] = {"matriz": [[float(j) for j in range(3)] for _ in range(60)], "tipos": ["custo"] * 60, "pesos": [1.0] * 60}
    r = cliente.post("/api/resolver", json=c)
    assert r.status_code == 422 and "limite" in r.json()["detail"]


def test_sensibilidade_v_pontos_exatos_do_drina(exemplos):
    w4 = cliente.post("/api/sensibilidade/v", json=corpo(exemplos["drina"], "W4")).json()
    lider = [e for e in w4["eventos"] if e["lider_mudou"]]
    assert len(lider) == 1 and lider[0]["v"] == pytest.approx(0.4654, abs=5e-5)
    assert "A5 para A3" in lider[0]["descricao"]
    assert {r["alternativa"] for r in w4["retas"]} == {"A1", "A2", "A3", "A4", "A5", "A6"}
    w1 = cliente.post("/api/sensibilidade/v", json=corpo(exemplos["drina"], "W1")).json()
    c1 = [e for e in w1["eventos"] if e["c1_mudou"]]
    assert c1[0]["v"] == pytest.approx(0.8034, abs=5e-5)
    assert w1["segmentos"][0]["v_ini"] == 0.0 and w1["segmentos"][-1]["v_fim"] == 1.0


def test_estabilidade_de_pesos_alpinista_e_modo_invalido(exemplos):
    r = cliente.post("/api/sensibilidade/pesos", json=dict(corpo(exemplos["alpinista"]), modo="lider")).json()
    w1 = r["intervalos"][0]
    assert (w1["w_inf"], w1["w_sup"]) == (pytest.approx(0.366, abs=2e-3), pytest.approx(0.746, abs=2e-3))
    assert cliente.post("/api/sensibilidade/pesos", json=dict(corpo(exemplos["alpinista"]), modo="x")).status_code == 422


def test_estabilidade_tem_limite_de_criterios(exemplos):
    c = dict(corpo(exemplos["alpinista"]))
    c["problema"] = {"matriz": [[1.0, 2.0, 3.0]] * 20, "tipos": ["custo"] * 20, "pesos": [1.0] * 20}
    r = cliente.post("/api/sensibilidade/pesos", json=c)
    assert r.status_code == 422 and "até 15 critérios" in r.json()["detail"]


def test_tradeoffs_tabela_4_e_novos_pesos_da_tabela_5(exemplos):
    c = dict(corpo(exemplos["drina"], "W1"), criterio_referencia=1)
    r = cliente.post("/api/tradeoffs", json=c).json()
    assert r["referencia"] == "Custos" and r["tradeoffs"][4]["valor"] == pytest.approx(3.87, abs=5e-3)
    assert r["novos_pesos"] is None
    c["tr"] = [0.66, 1, 7, 10, 4, 2, 60, 100]
    r = cliente.post("/api/tradeoffs", json=c).json()
    assert r["resultado"]["solucao"] == ["A5"] and sum(r["novos_pesos"]) == pytest.approx(1.0)
    assert [x["alternativa"] for x in r["resultado"]["ranking"]] == ["A5", "A3", "A6", "A4", "A2", "A1"]


@pytest.mark.parametrize("mexer,trecho", [
    (lambda c: c.update(criterio_referencia=99), "não existe"),
    (lambda c: c.update(tr=[1, 2]), "Informe 8"),
    (lambda c: c.update(tr=[1, 1, 1, 1, 1, 1, 1, -1]), "inválidos"),
])
def test_tradeoffs_erros(exemplos, mexer, trecho):
    c = dict(corpo(exemplos["drina"], "W1"), criterio_referencia=1)
    mexer(c)
    r = cliente.post("/api/tradeoffs", json=c)
    assert r.status_code == 422 and trecho in r.json()["detail"]


def test_comparacao_e_identidades(exemplos):
    r = cliente.post("/api/comparacao", json=corpo(exemplos["drina"], "W2")).json()
    assert r["melhores"]["VIKOR"] == "A5" and r["melhores"]["TOPSIS vetorial"] == "A3"
    assert r["identidades"]["promethee_phi"] < 1e-9 and r["identidades"]["electre_d"] < 1e-9
    assert len(r["tabela"]) == 6


def test_exportar_csv_excel_e_ponto(exemplos):
    r = cliente.post("/api/exportar/csv", json=corpo(exemplos["alpinista"]))
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    assert "attachment" in r.headers["content-disposition"]
    texto = r.content.decode("utf-8")
    assert texto.startswith("﻿posicao;alternativa;Q;S;R;no_conjunto_de_compromisso")
    assert "1;A2;0;0,375;0,25;sim" in texto
    assert "solucao;A2" in texto and "C1_vantagem_aceitavel;sim" in texto and "v;0,5" in texto and "DQ;" in texto
    r2 = cliente.post("/api/exportar/csv?separador=,", json=corpo(exemplos["alpinista"]))
    assert "1,A2,0,0.375,0.25,sim" in r2.content.decode("utf-8")
    assert cliente.post("/api/exportar/csv?separador=x", json=corpo(exemplos["alpinista"])).status_code == 422


def enviar(texto, nome="caso.csv", codificacao="utf-8"):
    return cliente.post("/api/importar/csv", files={"arquivo": (nome, io.BytesIO(texto.encode(codificacao)), "text/csv")})


def test_importar_csv_virgula_ponto_e_virgula_e_latin1():
    r = enviar("criterio,tipo,peso,A,B\nPreço,custo,2,30,20\nConforto,beneficio,1,7,5\n", "carros.csv")
    assert r.status_code == 200 and r.json()["nome"] == "carros"
    assert r.json()["problema"]["criterios"] == ["Preço", "Conforto"]
    r = enviar("Critério;Tipo;Peso;X;Y\nPreço;Custo;0,5;1,5;2,5\nQualidade;Benefício;0,5;8;6\n")
    assert r.json()["problema"]["matriz"][0] == [1.5, 2.5]
    r = enviar("criterio;tipo;peso;X;Y\nPreço;custo;1;1;2\nOutro;custo;1;2;1\n", codificacao="latin-1")
    assert r.status_code == 200 and r.json()["problema"]["criterios"][0] == "Preço"


@pytest.mark.parametrize("texto,trecho", [
    ("criterio,tipo,peso,A,B\nX,custo,1,1,abc\n", 'Linha 2, coluna "B"'),
    ("nome,tipo,peso,A,B\nX,custo,1,1,2\n", "cabeçalho"),
    ("criterio,tipo,peso,A,B\n", "cabeçalho e ao menos uma linha"),
])
def test_importar_csv_invalido_da_mensagem_acionavel(texto, trecho):
    r = enviar(texto)
    assert r.status_code == 422 and trecho in r.json()["detail"]


def test_importar_csv_grande_demais():
    r = enviar("criterio,tipo,peso,A,B\n" + "X,custo,1,1,2\n" * 100_000)
    assert r.status_code == 422 and "1 MB" in r.json()["detail"]


def test_conferencia_alpinista_e_drina(exemplos):
    r = cliente.get("/api/conferencia/alpinista").json()
    assert r["resumo"] == {"confere": 9, "diferença conhecida": 0, "não confere": 0} and r["conjunto"]["confere"]
    for pesos in ("W1", "W2", "W3", "W4"):
        r = cliente.get(f"/api/conferencia/drina?pesos={pesos}").json()
        assert r["resumo"]["não confere"] == 0 and r["resumo"]["diferença conhecida"] == 0 and r["conjunto"]["confere"]
    w5 = cliente.get("/api/conferencia/drina?pesos=W5").json()
    assert w5["resumo"] == {"confere": 12, "diferença conhecida": 6, "não confere": 0}
    assert "0,004" in w5["observacao"] and w5["conjunto"]["confere"]


def test_conferencia_entradas_invalidas():
    assert cliente.get("/api/conferencia/nada").status_code == 422
    assert cliente.get("/api/conferencia/drina?pesos=W9").status_code == 422


def test_cors_somente_origens_configuradas(monkeypatch):
    monkeypatch.setenv("VIKOR_CORS_ORIGINS", "https://exemplo.edu")
    c = TestClient(criar_app())
    ok = c.options("/api/saude", headers={"Origin": "https://exemplo.edu", "Access-Control-Request-Method": "GET"})
    assert ok.headers.get("access-control-allow-origin") == "https://exemplo.edu"
    fora = c.options("/api/saude", headers={"Origin": "https://outro.com", "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in fora.headers


def test_serve_o_site_compilado_quando_existe(tmp_path):
    (tmp_path / "index.html").write_text("<html>site</html>", encoding="utf-8")
    c = TestClient(criar_app(frontend_dist=tmp_path))
    assert c.get("/").text == "<html>site</html>"
    assert c.get("/api/saude").json()["status"] == "ok"          # a API continua acessível


def test_importar_o_csv_de_resultado_explica_a_diferenca():
    r = enviar("posicao;alternativa;Q;S;R;no_conjunto_de_compromisso\r\n1;A2;0;0,375;0,25;sim\r\n")
    assert r.status_code == 422 and "resultado exportado" in r.json()["detail"] and "Baixar meus dados" in r.json()["detail"]

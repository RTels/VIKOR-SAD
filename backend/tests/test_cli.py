"""Comandos da CLI: saída em português, códigos de saída e modo interativo."""
import json
from pathlib import Path

import pytest

from vikor_sad.cli import main

DATA = Path(__file__).resolve().parent.parent / "data"
DRINA = str(DATA / "drina_hidreletricas.json")
ALPINISTA = str(DATA / "alpinista.json")


def roda(capsys, *argv):
    codigo = main(list(argv))
    saida = capsys.readouterr()
    return codigo, saida.out, saida.err


def test_rodar_alpinista_solucao_unica(capsys):
    codigo, out, _ = roda(capsys, "rodar", ALPINISTA)
    assert codigo == 0
    assert "Solução de compromisso: A2 (solução única)" in out
    assert "C1, vantagem aceitável: atendida" in out and "A2 é a melhor em S e em R" in out
    assert "0,375" in out                                  # vírgula decimal


def test_rodar_drina_w3_conjunto_e_motivo(capsys):
    codigo, out, _ = roda(capsys, "rodar", DRINA, "--pesos", "W3")
    assert codigo == 0
    assert "Conjunto de compromisso: A5, A3, A6" in out
    assert "C1 não foi atendida" in out and "NÃO atendida" in out
    assert "Pesos normalizados (soma original 12)" in out


def test_parametros_com_virgula_decimal_e_dq(capsys):
    codigo, out, _ = roda(capsys, "rodar", ALPINISTA, "--v", "0,3", "--dq", "0,25")
    assert codigo == 0 and "v = 0,30" in out and "mínimo DQ = 0,250" in out


def test_rodar_grava_json_e_nao_sobrescreve(capsys, tmp_path):
    destino = tmp_path / "r.json"
    assert roda(capsys, "rodar", ALPINISTA, "--saida", str(destino))[0] == 0
    assert json.loads(destino.read_text(encoding="utf-8"))["solucao"] == ["A2"]
    codigo, _, err = roda(capsys, "rodar", ALPINISTA, "--saida", str(destino))
    assert codigo == 2 and "--sobrescrever" in err
    assert roda(capsys, "rodar", ALPINISTA, "--saida", str(destino), "--sobrescrever")[0] == 0


@pytest.mark.parametrize("argv,trecho", [
    (["rodar", "nao_existe.json"], "não encontrado"),
    (["rodar", DRINA], "--pesos NOME"),
    (["rodar", ALPINISTA, "--v", "2"], "v deve estar em [0, 1]"),
    (["rodar", ALPINISTA, "--v", "abc"], "não é um número"),
    (["comando_inexistente", ALPINISTA], "--ajuda"),
    (["sensibilidade", ALPINISTA, "--tipo", "nada"], "--ajuda"),
])
def test_erros_sao_acionaveis_sem_traceback(capsys, argv, trecho):
    codigo, _, err = roda(capsys, *argv)
    assert codigo == 2
    assert err.startswith("Erro:") and trecho in err
    assert "Traceback" not in err


def test_ajuda_em_portugues(capsys):
    with pytest.raises(SystemExit) as saida:
        main(["--ajuda"])
    assert saida.value.code == 0
    out = capsys.readouterr().out
    assert "uso:" in out and "comandos" in out and "opções" in out
    for comando in ("rodar", "sensibilidade", "tradeoffs", "benchmarks", "relatorio", "interativo"):
        assert comando in out
    assert "exemplos:" in out


def test_sensibilidade_v_pontos_exatos(capsys):
    _, out, _ = roda(capsys, "sensibilidade", DRINA, "--pesos", "W4", "--tipo", "v")
    assert "0,4654: o líder passa de A5 para A3" in out
    _, out, _ = roda(capsys, "sensibilidade", DRINA, "--pesos", "W1", "--tipo", "v")
    assert "0,8034: C1 passa de atendida para não atendida" in out
    assert "Cálculo próprio" in out


def test_sensibilidade_pesos_mostra_faixas_e_avisa_demora(capsys):
    codigo, out, err = roda(capsys, "sensibilidade", DRINA, "--pesos", "W1", "--tipo", "pesos")
    assert codigo == 0
    assert "alguns segundos" in err
    assert "Faixa estável" in out and "Custos" in out


def test_tradeoffs_tabela_e_novos_pesos(capsys):
    _, out, _ = roda(capsys, "tradeoffs", DRINA, "--pesos", "W1", "--criterio", "Custos")
    assert "3,87" in out and "referência: Custos" in out
    _, out, _ = roda(capsys, "tradeoffs", DRINA, "--pesos", "W1", "--criterio", "2",
                     "--tr", "0,66", "1", "7", "10", "4", "2", "60", "100")
    assert "Novos pesos a partir dos trade-offs" in out
    assert "Solução de compromisso: A5" in out


@pytest.mark.parametrize("argv,trecho", [
    (["tradeoffs", DRINA, "--pesos", "W1", "--criterio", "Preço"], "Opções"),
    (["tradeoffs", DRINA, "--pesos", "W1", "--criterio", "2", "--tr", "1", "2"], "Informe 8 valores"),
])
def test_tradeoffs_entradas_invalidas(capsys, argv, trecho):
    codigo, _, err = roda(capsys, *argv)
    assert codigo == 2 and trecho in err


def test_benchmarks_confere_identidades(capsys):
    _, out, _ = roda(capsys, "benchmarks", DRINA, "--pesos", "W1")
    assert "Φ = -J·S + c" in out and out.count("confere") >= 2 and "NÃO confere" not in out
    assert "Melhor alternativa por método" in out


def test_relatorio_markdown_e_protecao_de_arquivo(capsys, tmp_path):
    destino = tmp_path / "rel.md"
    codigo, out, _ = roda(capsys, "relatorio", ALPINISTA, "--saida", str(destino))
    assert codigo == 0 and "Relatório gravado" in out
    texto = destino.read_text(encoding="utf-8")
    for trecho in ("# Relatório VIKOR: alpinista", "## Sensibilidade ao parâmetro v", "## Estabilidade dos pesos",
                   "## Trade-offs implícitos", "## Comparação com outros métodos", "| Posição |"):
        assert trecho in texto
    assert roda(capsys, "relatorio", ALPINISTA, "--saida", str(destino))[0] == 2


def entradas(monkeypatch, *respostas):
    fila = iter(respostas)
    monkeypatch.setattr("builtins.input", lambda _="": next(fila))


def test_interativo_corrige_tradeoffs_e_salva_duas_rodadas(capsys, monkeypatch, tmp_path):
    arquivo = tmp_path / "cenarios.json"
    # Referência = Custos; "s" informa novos trade-offs; 7 valores (o critério de referência é pulado); "n" encerra
    entradas(monkeypatch, "Custos", "s", "0,66", "7", "10", "4", "2", "60", "100", "n")
    codigo = main(["interativo", DRINA, "--pesos", "W1", "--cenarios", str(arquivo)])
    out = capsys.readouterr().out
    assert codigo == 0
    assert "Novos pesos" in out and "2 rodada(s) salva(s)" in out
    dados = json.loads(arquivo.read_text(encoding="utf-8"))
    assert [r["rodada"] for r in dados["rodadas"]] == [1, 2]
    assert dados["rodadas"][0]["pesos_nome"] == "W1" and dados["rodadas"][1]["pesos_nome"] == "trade-offs do decisor"
    assert dados["rodadas"][1]["solucao"] == ["A5"]


def test_interativo_valor_invalido_e_pedido_de_novo_e_q_encerra(capsys, monkeypatch, tmp_path):
    arquivo = tmp_path / "c.json"
    entradas(monkeypatch, "", "s", "abc", "q")            # valor inválido, depois sair
    codigo = main(["interativo", ALPINISTA, "--cenarios", str(arquivo)])
    out = capsys.readouterr().out
    assert codigo == 0
    assert "Valor inválido" in out and "Sessão encerrada" in out and "1 rodada(s) salva(s)" in out


def test_interativo_criterio_de_referencia_invalido_da_erro_acionavel(capsys, monkeypatch, tmp_path):
    entradas(monkeypatch, "Preço")
    codigo = main(["interativo", ALPINISTA, "--cenarios", str(tmp_path / "c.json")])
    assert codigo == 2 and "Opções" in capsys.readouterr().err

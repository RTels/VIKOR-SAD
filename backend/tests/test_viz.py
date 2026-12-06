"""Gráficos: geram PNG válido, respeitam proteção de arquivos e avisam quando falta o matplotlib."""
import sys

import pytest

from vikor_sad import vikor
from vikor_sad.cli import main
from vikor_sad.io import ErroDeEntrada

pytest.importorskip("matplotlib")
from vikor_sad import viz  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\n"


def eh_png(caminho):
    return caminho.read_bytes()[:8] == PNG and caminho.stat().st_size > 5000


def test_tres_graficos_geram_png(drina, tmp_path):
    p = drina["W4"]
    assert eh_png(viz.grafico_s_r(p, tmp_path / "sr.png"))
    assert eh_png(viz.grafico_q_v(p, tmp_path / "qv.png"))
    conjuntos = {k: v.pesos for k, v in drina.items()}
    assert eh_png(viz.grafico_conjuntos_de_pesos(p, conjuntos, tmp_path / "pesos.png"))


def test_graficos_aceitam_alpinista_e_parametros(alpinista, tmp_path):
    p = alpinista["f"]
    assert eh_png(viz.grafico_s_r(p, tmp_path / "a.png", v=0.2, dq=0.25))
    assert eh_png(viz.grafico_q_v(p, tmp_path / "b.png", v=0.8))


def test_nao_sobrescreve_sem_pedido_e_pasta_inexistente(drina, tmp_path):
    destino = tmp_path / "x.png"
    viz.grafico_s_r(drina["W1"], destino)
    with pytest.raises(ErroDeEntrada, match="já existe"):
        viz.grafico_s_r(drina["W1"], destino)
    viz.grafico_s_r(drina["W1"], destino, sobrescrever=True)
    with pytest.raises(ErroDeEntrada, match="não existe"):
        viz.grafico_s_r(drina["W1"], tmp_path / "sem_pasta" / "x.png")


def test_comparativo_exige_dois_conjuntos(drina, tmp_path):
    with pytest.raises(ErroDeEntrada, match="ao menos 2"):
        viz.grafico_conjuntos_de_pesos(drina["W1"], {"W1": drina["W1"].pesos}, tmp_path / "x.png")


def test_sem_matplotlib_da_mensagem_acionavel(drina, tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "matplotlib", None)
    monkeypatch.setitem(sys.modules, "matplotlib.pyplot", None)
    with pytest.raises(ErroDeEntrada, match="pip install matplotlib"):
        viz.grafico_s_r(drina["W1"], tmp_path / "x.png")


def test_comando_graficos_na_cli(capsys, tmp_path):
    from pathlib import Path
    caso = str(Path(__file__).resolve().parent.parent / "data" / "drina_hidreletricas.json")
    assert main(["graficos", caso, "--pesos", "W4", "--pasta", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "Gráficos gravados" in out
    for sufixo in ("_s_r.png", "_q_v.png", "_pesos.png"):
        assert eh_png(tmp_path / f"drina_hidreletricas{sufixo}")
    assert main(["graficos", caso, "--pesos", "W4", "--pasta", str(tmp_path)]) == 2          # sem --sobrescrever
    assert "já existe" in capsys.readouterr().err


def test_comando_graficos_com_um_so_conjunto_de_pesos_avisa(capsys, tmp_path):
    from pathlib import Path
    caso = str(Path(__file__).resolve().parent.parent / "data" / "alpinista.json")
    assert main(["graficos", caso, "--pasta", str(tmp_path)]) == 0
    assert "um só conjunto de pesos" in capsys.readouterr().err
    assert not (tmp_path / "alpinista_pesos.png").exists()

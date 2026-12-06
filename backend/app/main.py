"""API FastAPI do SAD VIKOR. Execute com: uvicorn app.main:app

Variáveis de ambiente:
  VIKOR_CORS_ORIGINS   origens permitidas, separadas por vírgula (padrão: servidor de desenvolvimento local)
  VIKOR_FRONTEND_DIST  pasta do site compilado; se existir, a API também serve o site em "/"
"""
import os
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, File, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from vikor_sad import vikor
from vikor_sad.io import ErroDeEntrada, caso_de_csv, resultado_para_csv

from . import exemplos, servicos
from .schemas import EstabilidadeIn, ResolverIn, TradeoffsIn

LIMITE_ARQUIVO = 1_000_000          # 1 MB
ORIGENS_PADRAO = "http://localhost:5173,http://127.0.0.1:5173"


def _frase_validacao(erro) -> str:
    campo = ".".join(str(p) for p in erro["loc"] if p not in ("body",))
    return f"{campo}: {erro['msg']}" if campo else erro["msg"]


def criar_app(frontend_dist: Optional[Path] = None) -> FastAPI:
    app = FastAPI(title="SAD VIKOR", version="1.0.0",
                  description="API do sistema de apoio à decisão multicritério baseado no método VIKOR.")
    origens = [o.strip() for o in os.environ.get("VIKOR_CORS_ORIGINS", ORIGENS_PADRAO).split(",") if o.strip()]
    app.add_middleware(CORSMiddleware, allow_origins=origens, allow_methods=["GET", "POST"], allow_headers=["*"])

    @app.exception_handler(ErroDeEntrada)
    async def _erro_de_entrada(_: Request, e: ErroDeEntrada):
        return JSONResponse(status_code=422, content={"detail": str(e)})

    @app.exception_handler(ValueError)
    async def _erro_de_valor(_: Request, e: ValueError):
        return JSONResponse(status_code=422, content={"detail": f"{e} Confira os valores informados."})

    @app.exception_handler(RequestValidationError)
    async def _erro_de_validacao(_: Request, e: RequestValidationError):
        frases = "; ".join(_frase_validacao(x) for x in e.errors()[:3])
        return JSONResponse(status_code=422, content={"detail": f"Dados inválidos: {frases}. Confira os campos enviados."})

    @app.get("/api/saude")
    def saude():
        return {"status": "ok"}

    @app.get("/api/exemplos")
    def listar_exemplos():
        return exemplos.listar()

    @app.get("/api/conferencia/{exemplo}")
    def conferencia(exemplo: str, pesos: Optional[str] = None):
        return exemplos.conferir(exemplo, pesos)

    @app.post("/api/resolver")
    def resolver(entrada: ResolverIn):
        return servicos.resolver(entrada)

    @app.post("/api/sensibilidade/v")
    def sensibilidade_v(entrada: ResolverIn):
        return servicos.sensibilidade_v(entrada)

    @app.post("/api/sensibilidade/pesos")
    def sensibilidade_pesos(entrada: EstabilidadeIn):
        return servicos.estabilidade(entrada)

    @app.post("/api/tradeoffs")
    def tradeoffs(entrada: TradeoffsIn):
        return servicos.tradeoffs_json(entrada)

    @app.post("/api/comparacao")
    def comparacao(entrada: ResolverIn):
        return servicos.comparacao(entrada)

    @app.post("/api/exportar/csv")
    def exportar_csv(entrada: ResolverIn, separador: str = ";"):
        if separador not in (";", ","):
            raise ErroDeEntrada('O separador deve ser ";" (Excel em português) ou ",".')
        problema = servicos.problema_de(entrada.problema)
        r = vikor(problema, **servicos.opcoes(entrada.parametros))
        texto = ("﻿" if separador == ";" else "") + resultado_para_csv(r, separador)
        return Response(content=texto.encode("utf-8"), media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": 'attachment; filename="resultado_vikor.csv"'})

    @app.post("/api/importar/csv")
    async def importar_csv(arquivo: UploadFile = File(...)):
        bruto = await arquivo.read(LIMITE_ARQUIVO + 1)
        if len(bruto) > LIMITE_ARQUIVO:
            raise ErroDeEntrada("O arquivo passa de 1 MB. Envie um CSV menor.")
        try:
            texto = bruto.decode("utf-8-sig")
        except UnicodeDecodeError:
            texto = bruto.decode("latin-1")
        caso = caso_de_csv(texto, (arquivo.filename or "caso").rsplit(".", 1)[0], arquivo="O arquivo enviado")
        return {"nome": caso.nome, "problema": servicos.problema_para_json(caso.problema)}

    dist = Path(frontend_dist) if frontend_dist else (Path(os.environ["VIKOR_FRONTEND_DIST"]) if os.environ.get("VIKOR_FRONTEND_DIST") else None)
    if dist and dist.exists():
        app.mount("/", StaticFiles(directory=dist, html=True), name="site")
    return app


app = criar_app()

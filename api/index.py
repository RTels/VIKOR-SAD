"""Ponto de entrada serverless (Vercel): expõe o app FastAPI como ASGI em /api/*."""
import sys
from pathlib import Path

raiz = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(raiz / "backend" / "src"), str(raiz / "backend")]

from app.main import app  # noqa: E402,F401

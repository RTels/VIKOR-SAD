"""Corpos de requisição da API."""
from typing import List, Optional

from pydantic import BaseModel, Field


class ProblemaIn(BaseModel):
    """Matriz de decisão: matriz[i][j] é o critério i na alternativa j."""
    matriz: List[List[float]]
    tipos: List[str] = Field(description='"beneficio" (maior é melhor) ou "custo" (menor é melhor)')
    pesos: List[float]
    alternativas: Optional[List[str]] = None
    criterios: Optional[List[str]] = None


class ParametrosIn(BaseModel):
    v: float = Field(0.5, ge=0, le=1, description="peso da utilidade de grupo")
    dq: Optional[float] = Field(None, gt=0, description="limiar de C1; padrão 1/(J-1)")
    c2: str = Field("S_ou_R", pattern="^(S_ou_R|S_e_R)$")
    normalizar_pesos: bool = True


class ResolverIn(BaseModel):
    problema: ProblemaIn
    parametros: ParametrosIn = ParametrosIn()


class EstabilidadeIn(ResolverIn):
    modo: str = Field("conjunto", pattern="^(conjunto|lider)$")


class TradeoffsIn(ResolverIn):
    criterio_referencia: int = Field(0, ge=0)
    tr: Optional[List[float]] = Field(None, description="trade-offs do decisor, um por critério (1 no de referência)")

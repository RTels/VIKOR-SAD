"""SAD multicritério baseado no método VIKOR (Opricovic & Tzeng, 2004 e 2007)."""
from .benchmarks import electre_ii, promethee_linear, topsis
from .core import distancias_normalizadas, vikor
from .models import Problema, Resultado

__all__ = ["vikor", "distancias_normalizadas", "topsis", "promethee_linear", "electre_ii", "Problema", "Resultado"]

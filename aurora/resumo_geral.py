"""Etapa 01: números gerais da base de registros."""
from __future__ import annotations

from .importacoes import *


def resumir_registros(registros: pd.DataFrame, quantidade_previa: int = 10) -> dict:
    """Números gerais da base e uma prévia dos primeiros registros.

    Parâmetros:
        registros: tabela de registros já tratada.
        quantidade_previa: quantos registros iniciais devolver na prévia.

    Devolve um dicionário com: total_registros, total_colunas, pessoas_distintas,
    locais_monitorados, colunas (lista de nomes) e primeiros_registros (tabela).
    """
    return {
        "total_registros": len(registros),
        "total_colunas": len(registros.columns),
        "pessoas_distintas": int(registros["pessoa"].nunique()),   # nunique ignora vazios
        "locais_monitorados": int(registros["local"].nunique()),
        "colunas": list(registros.columns),
        "primeiros_registros": registros.head(quantidade_previa),
    }

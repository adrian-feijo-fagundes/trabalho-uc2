"""Leitura e escrita de arquivos CSV (única camada que toca o disco)."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import Configuracao

COLUNAS_OBRIGATORIAS = [
    "registro_id", "data", "hora", "pessoa",
    "credencial", "local", "evento", "terminal",
]


class ErroDeDados(Exception):
    """Problema ao ler o CSV de registros."""


def carregar_registros(config: Configuracao) -> pd.DataFrame:
    caminho = config.caminho_csv
    if not caminho.is_file():
        raise ErroDeDados(
            f"Arquivo '{caminho}' não encontrado.\n"
            "Coloque o CSV na pasta de entrada ou ajuste a aba Configurações."
        )
    try:
        registros = pd.read_csv(caminho, encoding="utf-8")
    except Exception as erro:  # pandas levanta vários tipos de erro de parsing
        raise ErroDeDados(f"Não foi possível ler '{caminho}': {erro}") from erro

    faltando = [c for c in COLUNAS_OBRIGATORIAS if c not in registros.columns]
    if faltando:
        raise ErroDeDados("Colunas ausentes no CSV: " + ", ".join(faltando))
    return registros


def exportar_csv(tabela: pd.DataFrame, nome_arquivo: str, pasta: Path) -> Path:
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / nome_arquivo
    tabela.to_csv(destino, index=False, encoding="utf-8-sig")
    return destino

"""Leitura e escrita de arquivos CSV (única parte que acessa o disco)."""
from __future__ import annotations

from .importacoes import *


class ErroDeDados(Exception):
    """Problema ao ler o CSV de registros."""


def carregar_registros() -> pd.DataFrame:
    """Lê o CSV indicado na configuração e confere se tem as colunas esperadas.

    Não recebe parâmetros: o caminho vem de Configuracao.caminho_csv().
    Levanta ErroDeDados se o arquivo não existir, não puder ser lido ou faltar coluna.
    """
    caminho = Configuracao.caminho_csv()
    if not caminho.is_file():
        raise ErroDeDados(
            f"Arquivo '{caminho}' não encontrado.\n"
            "Coloque o CSV na pasta de entrada ou ajuste a aba Configurações."
        )
    try:
        registros = pd.read_csv(caminho, encoding="utf-8")
    except Exception as erro:  # o pandas levanta vários tipos de erro de leitura
        raise ErroDeDados(f"Não foi possível ler '{caminho}': {erro}") from erro

    colunas_faltando = [coluna for coluna in COLUNAS_OBRIGATORIAS if coluna not in registros.columns]
    if colunas_faltando:
        raise ErroDeDados("Colunas ausentes no CSV: " + ", ".join(colunas_faltando))
    return registros


def gravar_csv(tabela: pd.DataFrame, nome_arquivo: str, pasta_destino: Path) -> Path:
    """Grava `tabela` em `pasta_destino/nome_arquivo` (cria a pasta se preciso).

    Usa utf-8-sig para o Excel abrir os acentos corretamente.

    Parâmetros:
        tabela: dados a gravar.
        nome_arquivo: nome do CSV a criar (ex.: "evidencias_crime.csv").
        pasta_destino: pasta onde o arquivo será gravado.

    Devolve o caminho do arquivo criado.
    """
    pasta_destino.mkdir(parents=True, exist_ok=True)
    caminho = pasta_destino / nome_arquivo
    tabela.to_csv(caminho, index=False, encoding="utf-8-sig")
    return caminho

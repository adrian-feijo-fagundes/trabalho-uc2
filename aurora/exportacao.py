"""Geração dos CSVs de saída da investigação."""
from __future__ import annotations

from .filtros_e_contagens import filtrar_fora_do_expediente
from .importacoes import *
from .incidente import filtrar_evidencias_do_crime
from .repositorio import gravar_csv


def montar_tabelas_de_saida(registros: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Os três arquivos da investigação: {nome do arquivo: tabela}.

    Parâmetros:
        registros: tabela de registros já tratada.
    """
    return {
        "registros_tratados.csv": registros.copy(),
        "atividades_noturnas.csv": filtrar_fora_do_expediente(registros),
        "evidencias_crime.csv": filtrar_evidencias_do_crime(registros),
    }


def exportar_investigacao(registros: pd.DataFrame) -> list[Path]:
    """Grava os três CSVs na pasta de saída e devolve os caminhos criados.

    Parâmetros:
        registros: tabela de registros já tratada.
    """
    pasta_saida = Configuracao.caminho_pasta_saida()
    return [
        gravar_csv(tabela, nome_arquivo, pasta_saida)
        for nome_arquivo, tabela in montar_tabelas_de_saida(registros).items()
    ]

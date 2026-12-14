"""Geração dos CSVs de saída da investigação."""
from __future__ import annotations

from .analise import AnaliseAurora
from .config import Configuracao
from .modelos import ResultadoExportacao
from .repositorio import exportar_csv


def exportar_investigacao(analise: AnaliseAurora, config: Configuracao) -> ResultadoExportacao:
    pasta = config.caminho_pasta_saida
    saidas = {
        "registros_tratados.csv": analise.registros_tratados(),
        "atividades_noturnas.csv": analise.atividades_noturnas().fora_expediente,
        "evidencias_crime.csv": analise.evidencias_crime(),
    }
    arquivos = [exportar_csv(tabela, nome, pasta) for nome, tabela in saidas.items()]
    return ResultadoExportacao(arquivos=arquivos)

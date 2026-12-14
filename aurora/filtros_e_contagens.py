"""Filtro e contagem usados por mais de uma etapa da análise."""
from __future__ import annotations

from .importacoes import *


def contar_registros_por(registros: pd.DataFrame, coluna: str) -> pd.DataFrame:
    """Conta quantos registros existem para cada valor de uma coluna.

    Parâmetros:
        registros: tabela de registros a contar (pode ser já filtrada).
        coluna: coluna cujos valores serão agrupados (ex.: "pessoa", "local").

    Devolve uma tabela [coluna, "quantidade"], do maior para o menor.
    """
    return (
        registros[coluna]
        .value_counts()                      # conta cada valor, já em ordem decrescente
        .rename_axis(coluna)                 # dá nome à coluna dos valores
        .reset_index(name="quantidade")      # vira tabela: valor | quantidade
    )


def filtrar_fora_do_expediente(registros: pd.DataFrame) -> pd.DataFrame:
    """Mantém só os registros anteriores ao início ou posteriores ao fim do expediente.

    As horas são textos "HH:MM", então comparar como texto equivale a comparar horários.

    Parâmetros:
        registros: tabela de registros a filtrar.
    """
    antes_do_inicio = registros["hora"] < Configuracao.inicio_expediente
    depois_do_fim = registros["hora"] > Configuracao.fim_expediente
    return registros[antes_do_inicio | depois_do_fim]

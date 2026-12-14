"""Etapa 02: valores ausentes e tratamento dos registros incompletos."""
from __future__ import annotations

from .importacoes import *


def preencher_terminais_ausentes(registros_originais: pd.DataFrame) -> pd.DataFrame:
    """Devolve uma cópia dos registros em que o terminal ausente vira "Não identificado".

    Nenhum registro é apagado: excluir os incompletos esconderia eventos reais
    (entradas, saídas e acessos negados).

    Parâmetros:
        registros_originais: tabela exatamente como veio do CSV (não é alterada).
    """
    registros_tratados = registros_originais.copy()
    registros_tratados["terminal"] = registros_tratados["terminal"].fillna(TERMINAL_AUSENTE)
    return registros_tratados


def contar_valores_ausentes_por_coluna(
    registros_originais: pd.DataFrame, registros_tratados: pd.DataFrame
) -> pd.DataFrame:
    """Compara quantos valores vazios cada coluna tinha antes e depois do tratamento.

    Parâmetros:
        registros_originais: tabela como veio do CSV.
        registros_tratados: a mesma tabela depois de preencher_terminais_ausentes.

    Devolve uma linha por coluna: coluna | ausentes_originais | ausentes_apos_tratamento.
    """
    # isna() marca cada célula vazia com True; sum() soma os True de cada coluna;
    # to_numpy() entrega só os números, na ordem das colunas.
    return pd.DataFrame({
        "coluna": registros_originais.columns,
        "ausentes_originais": registros_originais.isna().sum().to_numpy(),
        "ausentes_apos_tratamento": registros_tratados.isna().sum().to_numpy(),
    })


def listar_registros_sem_terminal(registros_originais: pd.DataFrame) -> pd.DataFrame:
    """Registros do CSV original cujo terminal estava vazio.

    Parâmetros:
        registros_originais: tabela como veio do CSV (antes do tratamento).
    """
    return registros_originais[registros_originais["terminal"].isna()]

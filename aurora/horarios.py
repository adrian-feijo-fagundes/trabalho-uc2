"""Etapa 04: atividades fora do horário de expediente."""
from __future__ import annotations

from .filtros_e_contagens import contar_registros_por, filtrar_fora_do_expediente
from .importacoes import *


def filtrar_entradas_fora_do_expediente(registros: pd.DataFrame) -> pd.DataFrame:
    """Entradas autorizadas fora do expediente (qualquer local).

    Parâmetros:
        registros: tabela de registros já tratada.
    """
    fora_do_expediente = filtrar_fora_do_expediente(registros)
    return fora_do_expediente[fora_do_expediente["evento"] == EVENTO_ENTRADA]


def contar_registros_fora_do_expediente_por_funcionario(registros: pd.DataFrame) -> pd.DataFrame:
    """Quantos registros fora do expediente cada pessoa tem (do maior para o menor).

    Parâmetros:
        registros: tabela de registros já tratada.
    """
    return contar_registros_por(filtrar_fora_do_expediente(registros), "pessoa")


def filtrar_entradas_na_sala_de_servidores_fora_do_expediente(registros: pd.DataFrame) -> pd.DataFrame:
    """Entradas autorizadas no local do crime fora do expediente, com as colunas principais.

    Parâmetros:
        registros: tabela de registros já tratada.
    """
    entradas = filtrar_entradas_fora_do_expediente(registros)
    entradas_no_local = entradas[entradas["local"] == Configuracao.local_crime]
    return entradas_no_local[["data", "hora", "pessoa", "credencial", "terminal"]]

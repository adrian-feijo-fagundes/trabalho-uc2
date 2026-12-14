"""Etapa 05: reconstrução do crime a partir das evidências."""
from __future__ import annotations

from .importacoes import *


def descrever_criterios_do_incidente() -> dict[str, str]:
    """Os critérios da configuração, em texto legível, para mostrar ao usuário.

    Não recebe parâmetros: os critérios vêm da Configuracao.
    Devolve {nome do critério: valor}, ex.: {"Local": "Sala de servidores"}.
    """
    return {
        "Data": Configuracao.data_incidente,
        "Horário": f"entre {Configuracao.hora_inicio} e {Configuracao.hora_fim}",
        "Local": Configuracao.local_crime,
        "Evento": Configuracao.evento_crime,
        "Terminal": Configuracao.terminal_crime,
    }


def filtrar_evidencias_do_crime(registros: pd.DataFrame) -> pd.DataFrame:
    """Registros que atendem, ao mesmo tempo, a todos os critérios do incidente.

    Parâmetros:
        registros: tabela de registros já tratada.
    """
    atende_todos_os_criterios = (
        (registros["data"] == Configuracao.data_incidente)
        & (registros["hora"] >= Configuracao.hora_inicio)
        & (registros["hora"] <= Configuracao.hora_fim)
        & (registros["local"] == Configuracao.local_crime)
        & (registros["evento"] == Configuracao.evento_crime)
        & (registros["terminal"] == Configuracao.terminal_crime)
    )
    return registros[atende_todos_os_criterios].copy()


def identificar_pessoas_das_evidencias(registros: pd.DataFrame, evidencias: pd.DataFrame) -> list[dict]:
    """Para cada pessoa presente nas evidências, devolve o que ela fez no dia do incidente.

    Parâmetros:
        registros: tabela de registros já tratada (de onde saem as atividades do dia).
        evidencias: resultado de filtrar_evidencias_do_crime.

    Cada item da lista é um dicionário com: nome, credenciais (lista usada nas
    evidências) e atividades_do_dia (tabela ordenada por hora).
    """
    pessoas = []
    for nome in evidencias["pessoa"].unique():
        credenciais = evidencias.loc[evidencias["pessoa"] == nome, "credencial"].unique().tolist()
        atividades_do_dia = registros[
            (registros["data"] == Configuracao.data_incidente) & (registros["pessoa"] == nome)
        ].sort_values("hora")
        pessoas.append({"nome": nome, "credenciais": credenciais, "atividades_do_dia": atividades_do_dia})
    return pessoas

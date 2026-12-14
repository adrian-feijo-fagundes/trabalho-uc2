"""Etapa 03 e consulta individual: o que cada funcionário fez."""
from __future__ import annotations

from .filtros_e_contagens import contar_registros_por, filtrar_fora_do_expediente
from .importacoes import *


def listar_nomes_dos_funcionarios(registros: pd.DataFrame) -> list[str]:
    """Nomes distintos que aparecem nos registros, em ordem alfabética.

    Parâmetros:
        registros: tabela de registros já tratada.
    """
    return sorted(registros["pessoa"].dropna().unique().tolist())


def contar_eventos_por_funcionario(registros: pd.DataFrame) -> pd.DataFrame:
    """Uma linha por funcionário, do que mais para o que menos tem registros.

    Colunas: pessoa, entradas, acessos negados, saídas, total e quantos registros
    caem fora do expediente.

    Parâmetros:
        registros: tabela de registros já tratada.
    """
    # Linhas = pessoas, colunas = tipos de evento, células = quantidade
    contagem = registros.groupby(["pessoa", "evento"]).size().unstack(fill_value=0)

    # Garante as três colunas principais mesmo que um evento não exista no CSV
    for evento in (EVENTO_ENTRADA, EVENTO_NEGADO, EVENTO_SAIDA):
        if evento not in contagem.columns:
            contagem[evento] = 0
    contagem = contagem.rename(columns={
        EVENTO_ENTRADA: COL_ENTRADAS,
        EVENTO_NEGADO: COL_NEGADOS,
        EVENTO_SAIDA: COL_SAIDAS,
    })
    contagem.columns.name = None
    contagem[COL_TOTAL] = contagem.sum(axis=1)

    # Registros fora do expediente de cada pessoa (0 para quem não tem nenhum)
    fora_por_pessoa = filtrar_fora_do_expediente(registros).groupby("pessoa").size()
    contagem[COL_FORA_EXPEDIENTE] = fora_por_pessoa.reindex(contagem.index, fill_value=0).astype(int)

    return contagem.sort_values(COL_TOTAL, ascending=False).reset_index()


def funcionarios_com_maior_valor(contagem: pd.DataFrame, coluna: str) -> list[str]:
    """Nomes de quem tem o maior valor em `coluna` (todos, se houver empate).

    Se o maior valor for zero, ninguém se destaca e a lista vem vazia.

    Parâmetros:
        contagem: tabela devolvida por contar_eventos_por_funcionario.
        coluna: coluna a comparar (ex.: COL_TOTAL ou COL_NEGADOS).
    """
    maior_valor = contagem[coluna].max()
    if pd.isna(maior_valor) or maior_valor == 0:
        return []
    return contagem.loc[contagem[coluna] == maior_valor, "pessoa"].tolist()


def contar_entradas_na_sala_de_servidores(registros: pd.DataFrame) -> pd.DataFrame:
    """Quantas entradas autorizadas cada pessoa teve no local do crime.

    Parâmetros:
        registros: tabela de registros já tratada.
    """
    entradas_no_local = registros[
        (registros["evento"] == EVENTO_ENTRADA) & (registros["local"] == Configuracao.local_crime)
    ]
    return contar_registros_por(entradas_no_local, "pessoa")


def contar_eventos_por_local(registros: pd.DataFrame) -> pd.DataFrame:
    """Quantos eventos aconteceram em cada local (todos os tipos de evento).

    Parâmetros:
        registros: tabela de registros já tratada.
    """
    return contar_registros_por(registros, "local")


def contar_acessos_negados_por_local(registros: pd.DataFrame) -> pd.DataFrame:
    """Quantos acessos negados aconteceram em cada local.

    Parâmetros:
        registros: tabela de registros já tratada.
    """
    return contar_registros_por(registros[registros["evento"] == EVENTO_NEGADO], "local")


def consultar_funcionario(registros: pd.DataFrame, nome: str) -> dict:
    """Reúne tudo sobre um funcionário. A busca ignora maiúsculas e minúsculas.

    Parâmetros:
        registros: tabela de registros já tratada.
        nome: nome digitado pelo usuário (espaços nas pontas são ignorados).

    Devolve um dicionário com: nome_consultado, encontrado (True/False),
    nome_encontrado (como está na base), registros (ordenados por data e hora),
    total_eventos, entradas_autorizadas, acessos_negados, saidas,
    fora_expediente (quantidade) e locais (contagem por local).
    """
    nome = (nome or "").strip()

    # Nome vazio não pode casar com nada (senão casaria com registros sem pessoa)
    if nome:
        nomes_na_base = registros["pessoa"].fillna("").str.casefold()
        do_funcionario = registros[nomes_na_base == nome.casefold()]
    else:
        do_funcionario = registros.iloc[0:0]

    encontrado = not do_funcionario.empty
    eventos = do_funcionario["evento"]

    return {
        "nome_consultado": nome,
        "encontrado": encontrado,
        "nome_encontrado": do_funcionario.iloc[0]["pessoa"] if encontrado else "",
        "registros": do_funcionario.sort_values(["data", "hora"]),
        "total_eventos": len(do_funcionario),
        "entradas_autorizadas": int((eventos == EVENTO_ENTRADA).sum()),
        "acessos_negados": int((eventos == EVENTO_NEGADO).sum()),
        "saidas": int((eventos == EVENTO_SAIDA).sum()),
        "fora_expediente": len(filtrar_fora_do_expediente(do_funcionario)),
        "locais": contar_registros_por(do_funcionario, "local"),
    }

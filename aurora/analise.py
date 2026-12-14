"""Regras de análise com Pandas.

Este módulo NÃO usa print, input nem qualquer biblioteca de interface:
recebe dados e configuração, devolve DTOs (ver modelos.py).
"""
from __future__ import annotations

import pandas as pd

from .config import Configuracao
from .modelos import (
    AtividadesNoturnas,
    ConsultaFuncionario,
    PerfilFuncionarios,
    RelatorioQualidade,
    ResultadoIncidente,
    ResumoBase,
    Suspeito,
)

EVENTO_ENTRADA = "Entrada autorizada"
EVENTO_NEGADO = "Acesso negado"
EVENTO_SAIDA = "Saída"
TERMINAL_AUSENTE = "Não identificado"

COL_ENTRADAS = "Entradas autorizadas"
COL_NEGADOS = "Acessos negados"
COL_SAIDAS = "Saídas"
COL_TOTAL = "Total de eventos"
COL_FORA = "Registros fora do expediente"


class AnaliseAurora:
    def __init__(self, registros: pd.DataFrame, config: Configuracao) -> None:
        self._config = config
        self._original = registros.copy()

        # Registros incompletos são mantidos; só o terminal ausente é rotulado.
        self._df = registros.copy()
        self._df["terminal"] = self._df["terminal"].fillna(TERMINAL_AUSENTE)

    # ------------------------------------------------------------------
    # Acesso aos dados
    # ------------------------------------------------------------------
    @property
    def configuracao(self) -> Configuracao:
        return self._config

    def registros_tratados(self) -> pd.DataFrame:
        return self._df.copy()

    def nomes_funcionarios(self) -> list[str]:
        return sorted(self._df["pessoa"].dropna().unique().tolist())

    # ------------------------------------------------------------------
    # Auxiliares internos
    # ------------------------------------------------------------------
    def _fora_expediente(self, tabela: pd.DataFrame) -> pd.DataFrame:
        c = self._config
        fora = (tabela["hora"] < c.inicio_expediente) | (tabela["hora"] > c.fim_expediente)
        return tabela[fora]

    def _mascara_evidencias(self, tabela: pd.DataFrame) -> pd.Series:
        c = self._config
        return (
            (tabela["data"] == c.data_incidente)
            & (tabela["hora"] >= c.hora_inicio)
            & (tabela["hora"] <= c.hora_fim)
            & (tabela["local"] == c.local_crime)
            & (tabela["evento"] == c.evento_crime)
            & (tabela["terminal"] == c.terminal_crime)
        )

    @staticmethod
    def _contar_por(tabela: pd.DataFrame, coluna: str) -> pd.DataFrame:
        """Contagem por grupo, do maior para o menor."""
        return (
            tabela[coluna]
            .value_counts()
            .rename_axis(coluna)
            .reset_index(name="quantidade")
        )

    @staticmethod
    def _lideres(resumo: pd.DataFrame, coluna: str) -> list[str]:
        """Todos que empatam no valor máximo (idxmax devolveria só o primeiro)."""
        maximo = resumo[coluna].max()
        if pd.isna(maximo) or maximo == 0:
            return []
        return resumo.index[resumo[coluna] == maximo].tolist()

    # ------------------------------------------------------------------
    # Etapa 01 - visão geral
    # ------------------------------------------------------------------
    def resumo_base(self, quantidade_previa: int = 10) -> ResumoBase:
        df = self._df
        return ResumoBase(
            total_registros=len(df),
            total_colunas=len(df.columns),
            pessoas_distintas=int(df["pessoa"].nunique()),
            locais_monitorados=int(df["local"].nunique()),
            colunas=list(df.columns),
            primeiros_registros=df.head(quantidade_previa),
        )

    # ------------------------------------------------------------------
    # Etapa 02 - qualidade dos dados
    # ------------------------------------------------------------------
    def relatorio_qualidade(self) -> RelatorioQualidade:
        ausentes = pd.DataFrame({
            "coluna": self._original.columns,
            "ausentes_originais": self._original.isna().sum().to_numpy(),
            "ausentes_apos_tratamento": self._df.isna().sum().to_numpy(),
        })
        sem_terminal = self._original[self._original["terminal"].isna()]
        return RelatorioQualidade(ausentes=ausentes, registros_sem_terminal=sem_terminal)

    # ------------------------------------------------------------------
    # Etapa 03 - perfil dos funcionários
    # ------------------------------------------------------------------
    def perfil_funcionarios(self) -> PerfilFuncionarios:
        df = self._df

        resumo = df.groupby(["pessoa", "evento"]).size().unstack(fill_value=0)
        for evento in (EVENTO_ENTRADA, EVENTO_NEGADO, EVENTO_SAIDA):
            if evento not in resumo.columns:
                resumo[evento] = 0
        resumo = resumo.rename(columns={
            EVENTO_ENTRADA: COL_ENTRADAS,
            EVENTO_NEGADO: COL_NEGADOS,
            EVENTO_SAIDA: COL_SAIDAS,
        })
        resumo.columns.name = None
        resumo[COL_TOTAL] = resumo.sum(axis=1)

        fora = self._fora_expediente(df).groupby("pessoa").size()
        resumo[COL_FORA] = fora.reindex(resumo.index, fill_value=0).astype(int)
        resumo = resumo.sort_values(COL_TOTAL, ascending=False)

        c = self._config
        entradas_servidor = df[
            (df["evento"] == EVENTO_ENTRADA) & (df["local"] == c.local_crime)
        ]
        negados = df[df["evento"] == EVENTO_NEGADO]

        return PerfilFuncionarios(
            resumo=resumo.reset_index(),
            mais_registros=self._lideres(resumo, COL_TOTAL),
            mais_acessos_negados=self._lideres(resumo, COL_NEGADOS),
            entradas_servidor=self._contar_por(entradas_servidor, "pessoa"),
            eventos_por_local=self._contar_por(df, "local"),
            negados_por_local=self._contar_por(negados, "local"),
        )

    # ------------------------------------------------------------------
    # Etapa 04 - fora do expediente
    # ------------------------------------------------------------------
    def atividades_noturnas(self) -> AtividadesNoturnas:
        fora = self._fora_expediente(self._df)
        entradas_fora = fora[fora["evento"] == EVENTO_ENTRADA]
        servidor = entradas_fora[entradas_fora["local"] == self._config.local_crime]
        return AtividadesNoturnas(
            fora_expediente=fora,
            por_funcionario=self._contar_por(fora, "pessoa"),
            entradas_fora=entradas_fora,
            entradas_servidor_fora=servidor[
                ["data", "hora", "pessoa", "credencial", "terminal"]
            ],
        )

    # ------------------------------------------------------------------
    # Etapa 05 - reconstrução do crime
    # ------------------------------------------------------------------
    def evidencias_crime(self) -> pd.DataFrame:
        return self._df[self._mascara_evidencias(self._df)].copy()

    def investigar_incidente(self) -> ResultadoIncidente:
        c = self._config
        evidencias = self.evidencias_crime()

        suspeitos: list[Suspeito] = []
        for pessoa in evidencias["pessoa"].unique():
            credenciais = (
                evidencias.loc[evidencias["pessoa"] == pessoa, "credencial"]
                .unique()
                .tolist()
            )
            atividades = self._df[
                (self._df["data"] == c.data_incidente) & (self._df["pessoa"] == pessoa)
            ].sort_values("hora")
            suspeitos.append(Suspeito(pessoa, credenciais, atividades))

        criterios = {
            "Data": c.data_incidente,
            "Horário": f"entre {c.hora_inicio} e {c.hora_fim}",
            "Local": c.local_crime,
            "Evento": c.evento_crime,
            "Terminal": c.terminal_crime,
        }
        return ResultadoIncidente(criterios, evidencias, suspeitos)

    # ------------------------------------------------------------------
    # Bônus - consulta de funcionário
    # ------------------------------------------------------------------
    def consultar_funcionario(self, nome: str) -> ConsultaFuncionario:
        nome = (nome or "").strip()
        df = self._df

        if nome:
            correspondencias = df[df["pessoa"].fillna("").str.casefold() == nome.casefold()]
        else:
            correspondencias = df.iloc[0:0]

        encontrado = not correspondencias.empty
        eventos = correspondencias["evento"]

        return ConsultaFuncionario(
            nome_consultado=nome,
            encontrado=encontrado,
            nome_encontrado=correspondencias.iloc[0]["pessoa"] if encontrado else "",
            registros=correspondencias.sort_values(["data", "hora"]),
            total_eventos=len(correspondencias),
            entradas_autorizadas=int((eventos == EVENTO_ENTRADA).sum()),
            acessos_negados=int((eventos == EVENTO_NEGADO).sum()),
            saidas=int((eventos == EVENTO_SAIDA).sum()),
            fora_expediente=len(self._fora_expediente(correspondencias)),
            locais=self._contar_por(correspondencias, "local"),
            funcionarios_disponiveis=self.nomes_funcionarios(),
        )

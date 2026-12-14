"""DTOs: objetos simples que carregam os resultados das análises.

A camada de análise devolve estas classes; a interface apenas as exibe.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd


@dataclass(frozen=True, eq=False)
class ResumoBase:
    total_registros: int
    total_colunas: int
    pessoas_distintas: int
    locais_monitorados: int
    colunas: list[str]
    primeiros_registros: pd.DataFrame = field(repr=False)


@dataclass(frozen=True, eq=False)
class RelatorioQualidade:
    ausentes: pd.DataFrame  # coluna | ausentes_originais | ausentes_apos_tratamento
    registros_sem_terminal: pd.DataFrame


@dataclass(frozen=True, eq=False)
class PerfilFuncionarios:
    resumo: pd.DataFrame
    mais_registros: list[str]
    mais_acessos_negados: list[str]
    entradas_servidor: pd.DataFrame
    eventos_por_local: pd.DataFrame
    negados_por_local: pd.DataFrame


@dataclass(frozen=True, eq=False)
class AtividadesNoturnas:
    fora_expediente: pd.DataFrame
    por_funcionario: pd.DataFrame
    entradas_fora: pd.DataFrame
    entradas_servidor_fora: pd.DataFrame


@dataclass(frozen=True, eq=False)
class Suspeito:
    nome: str
    credenciais: list[str]
    atividades_do_dia: pd.DataFrame


@dataclass(frozen=True, eq=False)
class ResultadoIncidente:
    criterios: dict[str, str]
    evidencias: pd.DataFrame
    suspeitos: list[Suspeito]

    @property
    def encontrou(self) -> bool:
        return bool(self.suspeitos)


@dataclass(frozen=True, eq=False)
class ConsultaFuncionario:
    nome_consultado: str
    encontrado: bool
    nome_encontrado: str
    registros: pd.DataFrame
    total_eventos: int
    entradas_autorizadas: int
    acessos_negados: int
    saidas: int
    fora_expediente: int
    locais: pd.DataFrame
    funcionarios_disponiveis: list[str]


@dataclass(frozen=True)
class ResultadoExportacao:
    arquivos: list[Path]

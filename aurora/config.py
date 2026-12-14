"""Configuração da investigação, carregada e salva em JSON."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, fields
from datetime import datetime
from pathlib import Path

RAIZ_PROJETO = Path(__file__).resolve().parent.parent
CAMINHO_CONFIG = RAIZ_PROJETO / "config" / "config.json"


class ConfiguracaoInvalida(ValueError):
    """Levantada quando o arquivo de configuração tem valores inválidos."""


def _resolver(caminho: str) -> Path:
    """Caminhos relativos são interpretados a partir da raiz do projeto."""
    p = Path(caminho).expanduser()
    return p if p.is_absolute() else RAIZ_PROJETO / p


def _validar_formato(valor: str, formato: str, campo: str, exemplo: str) -> None:
    try:
        ok = datetime.strptime(valor, formato).strftime(formato) == valor
    except ValueError:
        ok = False
    if not ok:
        raise ConfiguracaoInvalida(
            f"'{campo}' inválido: '{valor}'. Use o formato {exemplo}."
        )


@dataclass
class Configuracao:
    arquivo_csv: str = "caso_aurora.csv"
    pasta_entrada: str = "dados/entrada"
    pasta_saida: str = "dados/saida"

    data_incidente: str = "2026-11-28"
    hora_inicio: str = "21:10"
    hora_fim: str = "21:25"
    local_crime: str = "Sala de servidores"
    evento_crime: str = "Entrada autorizada"
    terminal_crime: str = "Terminal 03"

    inicio_expediente: str = "08:00"
    fim_expediente: str = "20:00"

    # ---------- caminhos resolvidos ----------
    @property
    def caminho_csv(self) -> Path:
        return _resolver(self.pasta_entrada) / self.arquivo_csv

    @property
    def caminho_pasta_saida(self) -> Path:
        return _resolver(self.pasta_saida)

    # ---------- validação ----------
    def validar(self) -> None:
        vazios = [c.name for c in fields(self) if not str(getattr(self, c.name)).strip()]
        if vazios:
            raise ConfiguracaoInvalida("Campos obrigatórios vazios: " + ", ".join(vazios))

        _validar_formato(self.data_incidente, "%Y-%m-%d", "data_incidente", "AAAA-MM-DD")
        for campo in ("hora_inicio", "hora_fim", "inicio_expediente", "fim_expediente"):
            _validar_formato(getattr(self, campo), "%H:%M", campo, "HH:MM")

        if self.hora_inicio > self.hora_fim:
            raise ConfiguracaoInvalida("'hora_inicio' não pode ser maior que 'hora_fim'.")
        if self.inicio_expediente > self.fim_expediente:
            raise ConfiguracaoInvalida(
                "'inicio_expediente' não pode ser maior que 'fim_expediente'."
            )

    # ---------- persistência ----------
    @classmethod
    def carregar(cls, caminho: Path = CAMINHO_CONFIG) -> "Configuracao":
        caminho = Path(caminho)
        if not caminho.exists():
            padrao = cls()
            padrao.salvar(caminho)
            return padrao

        try:
            dados = json.loads(caminho.read_text(encoding="utf-8"))
        except json.JSONDecodeError as erro:
            raise ConfiguracaoInvalida(f"JSON inválido em {caminho}: {erro}") from erro

        if not isinstance(dados, dict):
            raise ConfiguracaoInvalida(f"{caminho} deve conter um objeto JSON.")

        desconhecidas = set(dados) - {c.name for c in fields(cls)}
        if desconhecidas:
            raise ConfiguracaoInvalida(
                "Chaves desconhecidas no JSON: " + ", ".join(sorted(desconhecidas))
            )

        config = cls(**{chave: str(valor) for chave, valor in dados.items()})
        config.validar()
        return config

    def salvar(self, caminho: Path = CAMINHO_CONFIG) -> None:
        caminho = Path(caminho)
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text(
            json.dumps(asdict(self), indent=4, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

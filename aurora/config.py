"""Configuração da investigação (lida e gravada em JSON).

`Configuracao` é uma classe estática: não se cria objeto, os valores ficam na
própria classe e qualquer módulo lê direto, ex.: `Configuracao.hora_inicio`.
Por isso nenhuma função de análise precisa receber a configuração por parâmetro.

Os valores NÃO são definidos no código: vêm de `config/config.json`.
Os valores iniciais ficam em `config/config_padrao.json`.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

RAIZ_PROJETO = Path(__file__).resolve().parent.parent
CAMINHO_CONFIG = RAIZ_PROJETO / "config" / "config.json"
CAMINHO_CONFIG_PADRAO = RAIZ_PROJETO / "config" / "config_padrao.json"


class ConfiguracaoInvalida(ValueError):
    """Levantada quando a configuração tem valores inválidos ou está incompleta."""


def _resolver_caminho(caminho: str) -> Path:
    """Transforma o texto da configuração em um caminho utilizável.

    Caminho relativo é interpretado a partir da raiz do projeto; absoluto é usado como está.

    Parâmetros:
        caminho: texto do caminho, como está no JSON (ex.: "dados/entrada").
    """
    caminho_pronto = Path(caminho).expanduser()
    return caminho_pronto if caminho_pronto.is_absolute() else RAIZ_PROJETO / caminho_pronto


def _validar_formato(valor: str, formato: str, campo: str, exemplo: str) -> None:
    """Confere se `valor` segue `formato` (padrão do datetime) exatamente.

    O segundo teste (reconverter para texto) recusa valores que o Python
    aceitaria "sem zero", como "8:00" no lugar de "08:00".

    Parâmetros:
        valor: texto a conferir (ex.: "21:10").
        formato: formato esperado no padrão do datetime (ex.: "%H:%M").
        campo: nome do campo, usado na mensagem de erro.
        exemplo: formato em texto legível, usado na mensagem de erro (ex.: "HH:MM").
    """
    try:
        formato_exato = datetime.strptime(valor, formato).strftime(formato) == valor
    except ValueError:
        formato_exato = False
    if not formato_exato:
        raise ConfiguracaoInvalida(f"'{campo}' inválido: '{valor}'. Use o formato {exemplo}.")


def _ler_json(caminho: Path) -> dict[str, str]:
    """Lê um arquivo de configuração e devolve {campo: valor em texto}.

    Qualquer problema (arquivo inexistente, sem permissão ou JSON inválido) vira
    ConfiguracaoInvalida, para a interface mostrar uma mensagem em vez de quebrar.

    Parâmetros:
        caminho: arquivo JSON a ler (config.json ou config_padrao.json).
    """
    try:
        conteudo = json.loads(caminho.read_text(encoding="utf-8"))
    except json.JSONDecodeError as erro:
        raise ConfiguracaoInvalida(f"JSON inválido em {caminho}: {erro}") from erro
    except OSError as erro:
        raise ConfiguracaoInvalida(f"Não foi possível ler {caminho}: {erro}") from erro
    if not isinstance(conteudo, dict):
        raise ConfiguracaoInvalida(f"{caminho} deve conter um objeto JSON.")
    return {campo: str(valor) for campo, valor in conteudo.items()}


class Configuracao:
    """Parâmetros da investigação, lidos direto da classe (ex.: Configuracao.local_crime).

    Os valores só existem depois de `Configuracao.carregar()` ou `aplicar_e_salvar()`.
    """

    # Apenas a lista de campos (nome e tipo); o valor de cada um vem do JSON.
    arquivo_csv: str
    pasta_entrada: str
    pasta_saida: str
    data_incidente: str
    hora_inicio: str
    hora_fim: str
    local_crime: str
    evento_crime: str
    terminal_crime: str
    inicio_expediente: str
    fim_expediente: str

    # Nomes dos campos acima, na mesma ordem (é a ordem gravada no JSON).
    # Ao criar um campo novo, declare-o acima E inclua o nome aqui.
    CAMPOS = (
        "arquivo_csv", "pasta_entrada", "pasta_saida",
        "data_incidente", "hora_inicio", "hora_fim",
        "local_crime", "evento_crime", "terminal_crime",
        "inicio_expediente", "fim_expediente",
    )

    # ---------- caminhos ----------
    @classmethod
    def caminho_csv(cls) -> Path:
        """Caminho completo do CSV de registros (pasta de entrada + nome do arquivo)."""
        return _resolver_caminho(cls.pasta_entrada) / cls.arquivo_csv

    @classmethod
    def caminho_pasta_saida(cls) -> Path:
        """Caminho completo da pasta onde os CSVs exportados são gravados."""
        return _resolver_caminho(cls.pasta_saida)

    # ---------- valores ----------
    @classmethod
    def valores(cls) -> dict[str, str]:
        """Configuração atual como {campo: valor}."""
        return {campo: getattr(cls, campo) for campo in cls.CAMPOS}

    @classmethod
    def padroes(cls) -> dict[str, str]:
        """Valores originais, lidos de config_padrao.json.

        Levanta ConfiguracaoInvalida se o arquivo não existir ou for inválido.
        """
        return _ler_json(CAMINHO_CONFIG_PADRAO)

    @classmethod
    def validar(cls, valores: dict[str, str]) -> None:
        """Levanta ConfiguracaoInvalida se `valores` não puder ser usado.

        Parâmetros:
            valores: {campo: texto} com todos os campos de `CAMPOS`.
        """
        desconhecidos = set(valores) - set(cls.CAMPOS)
        if desconhecidos:
            raise ConfiguracaoInvalida("Chaves desconhecidas no JSON: " + ", ".join(sorted(desconhecidos)))

        ausentes = [campo for campo in cls.CAMPOS if campo not in valores]
        if ausentes:
            raise ConfiguracaoInvalida("Campos ausentes na configuração: " + ", ".join(ausentes))

        vazios = [campo for campo in cls.CAMPOS if not valores[campo].strip()]
        if vazios:
            raise ConfiguracaoInvalida("Campos obrigatórios vazios: " + ", ".join(vazios))

        _validar_formato(valores["data_incidente"], "%Y-%m-%d", "data_incidente", "AAAA-MM-DD")
        for campo in ("hora_inicio", "hora_fim", "inicio_expediente", "fim_expediente"):
            _validar_formato(valores[campo], "%H:%M", campo, "HH:MM")

        # Horas são textos "HH:MM": a ordem alfabética é a ordem do relógio
        if valores["hora_inicio"] > valores["hora_fim"]:
            raise ConfiguracaoInvalida("'hora_inicio' não pode ser maior que 'hora_fim'.")
        if valores["inicio_expediente"] > valores["fim_expediente"]:
            raise ConfiguracaoInvalida("'inicio_expediente' não pode ser maior que 'fim_expediente'.")

    # ---------- carregar e salvar ----------
    @classmethod
    def carregar(cls) -> None:
        """Lê config.json e passa a valer. Se o arquivo não existir, cria a partir do padrão.

        Levanta ConfiguracaoInvalida se o arquivo (ou o padrão) for inválido.
        """
        if not CAMINHO_CONFIG.exists():
            cls._gravar_json(cls.padroes())
        valores = _ler_json(CAMINHO_CONFIG)
        cls.validar(valores)
        cls._definir(valores)

    @classmethod
    def aplicar_e_salvar(cls, valores: dict[str, str]) -> None:
        """Valida `valores`, grava em config.json e passa a valer.

        Parâmetros:
            valores: {campo: texto} com todos os campos de `CAMPOS` (ex.: vindos do formulário).
        """
        cls.validar(valores)
        cls._gravar_json(valores)
        cls._definir(valores)

    @classmethod
    def _definir(cls, valores: dict[str, str]) -> None:
        """Copia cada valor para o atributo de mesmo nome da classe.

        Parâmetros:
            valores: {campo: texto} já validado.
        """
        for campo in cls.CAMPOS:
            setattr(cls, campo, valores[campo])

    @staticmethod
    def _gravar_json(valores: dict[str, str]) -> None:
        """Grava `valores` em config.json (cria a pasta config/ se preciso).

        Parâmetros:
            valores: {campo: texto} a gravar.
        """
        CAMINHO_CONFIG.parent.mkdir(parents=True, exist_ok=True)
        CAMINHO_CONFIG.write_text(
            json.dumps(valores, indent=4, ensure_ascii=False) + "\n", encoding="utf-8"
        )

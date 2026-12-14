"""Importações compartilhadas do pacote, reunidas em um único lugar.

Os módulos de análise usam apenas `from .importacoes import *` e já recebem:
    pd             -> pandas
    Path           -> pathlib.Path
    Configuracao   -> configuração estática (config.py)
    COL_*, EVENTO_*, TERMINAL_AUSENTE, COLUNAS_OBRIGATORIAS -> constantes.py
"""
from pathlib import Path

import pandas as pd

from .config import CAMINHO_CONFIG, Configuracao, ConfiguracaoInvalida
from .constantes import *

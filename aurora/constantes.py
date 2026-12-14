"""Textos fixos usados em várias partes do projeto.

Ficam aqui para que cada nome (ex.: "Acesso negado") seja escrito uma única vez.
"""

# Colunas que o CSV de registros precisa ter
COLUNAS_OBRIGATORIAS = [
    "registro_id", "data", "hora", "pessoa",
    "credencial", "local", "evento", "terminal",
]

# Valores possíveis da coluna "evento" do CSV
EVENTO_ENTRADA = "Entrada autorizada"
EVENTO_NEGADO = "Acesso negado"
EVENTO_SAIDA = "Saída"

# Texto colocado no lugar de um terminal ausente no CSV
TERMINAL_AUSENTE = "Não identificado"

# Nomes das colunas das tabelas de resumo (a interface também usa)
COL_ENTRADAS = "Entradas autorizadas"
COL_NEGADOS = "Acessos negados"
COL_SAIDAS = "Saídas"
COL_TOTAL = "Total de eventos"
COL_FORA_EXPEDIENTE = "Registros fora do expediente"

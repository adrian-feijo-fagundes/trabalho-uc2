"""CSI - Operação Aurora.

Organização do pacote:
    config.py               -> classe estática Configuracao (lida de config/config.json)
    constantes.py           -> textos fixos (eventos, colunas obrigatórias, nomes de colunas)
    importacoes.py          -> importações comuns, reunidas em um só lugar
    repositorio.py          -> leitura e escrita de CSV (única parte que acessa o disco)

    resumo_geral.py         -> etapa 01: números gerais da base
    qualidade_dos_dados.py  -> etapa 02: valores ausentes e tratamento
    funcionarios.py         -> etapa 03 e consulta de um funcionário
    horarios.py             -> etapa 04: atividades fora do expediente
    incidente.py            -> etapa 05: evidências e pessoas ligadas ao crime
    filtros_e_contagens.py  -> filtro e contagem usados por várias etapas
    exportacao.py           -> geração dos CSVs de saída

As funções de análise recebem a tabela de registros (DataFrame) e devolvem
tabelas ou dicionários. Não usam print, input nem interface.
A interface (app.py, Streamlit) fica fora do pacote e só chama estas funções.
"""

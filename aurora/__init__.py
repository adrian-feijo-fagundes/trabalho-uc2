"""CSI - Operação Aurora.

Camadas do projeto:
    config.py      -> configurações (JSON)
    repositorio.py -> leitura/escrita de CSV
    modelos.py     -> DTOs (resultados das análises)
    analise.py     -> regras de análise com Pandas (sem print/input/GUI)
    exportacao.py  -> geração dos CSVs de saída

A interface (app.py, Streamlit) fica fora do pacote e só consome essas camadas.
"""

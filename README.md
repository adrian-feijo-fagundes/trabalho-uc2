# CSI – Operação Aurora

Sistema de investigação dos registros de acesso do Instituto Aurora, com interface web local em **Streamlit** e análise de dados com **Pandas**.

## Requisitos

| Item | Versão |
|---|---|
| Python | 3.9 ou superior (recomendado 3.11 a 3.13) |
| pandas | 2.0 ou superior |
| streamlit | 1.50 ou superior |

As dependências estão em `requirements.txt`. Não é necessário ter internet para usar o sistema depois de instalado: o Streamlit roda localmente e abre no navegador.

## Instalação passo a passo

### 1. Verifique o Python

```bash
python --version          # ou python3 --version
```

### 2. Entre na pasta do projeto (a que contém `app.py` e `requirements.txt`)

```bash
cd operacao_aurora
```

### 3. Crie e ative um ambiente virtual (recomendado)

```bash
python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# Windows (cmd)
.venv\Scripts\activate.bat
# Linux / macOS
source .venv/bin/activate
```

### 4. Instale as dependências

```bash
python -m pip install -r requirements.txt
```

### 5. Execute

```bash
python main.py
```

ou, diretamente:

```bash
python -m streamlit run app.py
```

O navegador abre em `http://localhost:8501`. Para encerrar, use `Ctrl+C` no terminal.

## Como usar

A tela principal tem uma aba para cada etapa da investigação:

| Aba | O que mostra |
|---|---|
| Visão geral | Totais, colunas e os 10 primeiros registros |
| Qualidade dos dados | Valores ausentes antes/depois do tratamento e registros sem terminal |
| Funcionários | Resumo por pessoa (com gráfico), entradas na sala de servidores, eventos e negados por local |
| Acessos e horários | Registros fora do expediente |
| Incidente | Cruzamento das evidências, suspeito(s) e atividades do dia |
| Consultar funcionário | Busca por nome (não diferencia maiúsculas/minúsculas) |

A **barra lateral** tem:

- **Configurações**: edita os parâmetros, grava em `config/config.json` e refaz a análise ao clicar em *Salvar e aplicar*. *Restaurar padrões* preenche o formulário com os valores originais (só grava se você salvar). *Recarregar do arquivo* relê o JSON caso você o tenha editado à mão.
- **Exportação**: *Salvar CSVs na pasta de saída* grava `registros_tratados.csv`, `atividades_noturnas.csv` e `evidencias_crime.csv` em `dados/saida/`. Também há botões para baixar cada arquivo pelo navegador.

## Estrutura do projeto

```
operacao_aurora/
├── app.py                   # interface Streamlit (só monta a tela)
├── main.py                  # atalho: `python main.py` executa o Streamlit
├── requirements.txt
├── README.md
├── .streamlit/config.toml   # tema e opções do Streamlit
├── config/
│   └── config.json          # parâmetros da investigação (editável)
├── dados/
│   ├── entrada/
│   │   └── caso_aurora.csv  # CSV de origem
│   └── saida/               # CSVs gerados pela exportação
└── aurora/
    ├── config.py            # classe Configuracao (carrega/valida/salva o JSON)
    ├── modelos.py           # DTOs (dataclasses) com os resultados
    ├── repositorio.py       # leitura e escrita de CSV
    ├── analise.py           # análise com Pandas (sem print/input/GUI)
    └── exportacao.py        # geração dos CSVs de saída
```

### Separação de responsabilidades

```
app.py (Streamlit)  ──►  analise.py / exportacao.py  ──►  repositorio.py  ──►  CSV
                              │
                              └──► devolve DTOs (modelos.py)
```

- `analise.py` **não importa** Streamlit e não usa `print` nem `input`. Recebe um `DataFrame` e uma `Configuracao` e devolve DTOs.
- `app.py` só chama métodos de `AnaliseAurora` e exibe o que vem nos DTOs. Trocar o Streamlit por outra interface (PySide6, terminal etc.) não exige alterar `analise.py`.

## Configuração (`config/config.json`)

```json
{
    "arquivo_csv": "caso_aurora.csv",
    "pasta_entrada": "dados/entrada",
    "pasta_saida": "dados/saida",
    "data_incidente": "2026-11-28",
    "hora_inicio": "21:10",
    "hora_fim": "21:25",
    "local_crime": "Sala de servidores",
    "evento_crime": "Entrada autorizada",
    "terminal_crime": "Terminal 03",
    "inicio_expediente": "08:00",
    "fim_expediente": "20:00"
}
```

- Caminhos relativos são resolvidos a partir da **raiz do projeto**; caminhos absolutos também funcionam.
- Datas usam `AAAA-MM-DD`; horas usam `HH:MM` com zero à esquerda (`08:00`, não `8:00`).
- `local_crime`, `evento_crime` e `terminal_crime` devem ser iguais ao texto do CSV.
- Você pode editar o arquivo à mão ou pela aba **Configurações**. Chaves desconhecidas ou valores inválidos geram uma mensagem de erro.
- Se o arquivo não existir, ele é criado com os valores padrão.

### Usar outro CSV

Coloque o arquivo em `dados/entrada/` (ou em qualquer pasta) e ajuste `arquivo_csv`/`pasta_entrada`. O CSV precisa ter as colunas:
`registro_id, data, hora, pessoa, credencial, local, evento, terminal`.

## Problemas comuns

| Sintoma | Solução |
|---|---|
| `No module named 'pandas'` ou `'streamlit'` | Ative o `.venv` e rode `python -m pip install -r requirements.txt` |
| `Could not open requirements.txt` | Você está na pasta errada; entre na que contém `requirements.txt` e `app.py` |
| Falha ao instalar com Python muito recente | Crie o `.venv` com Python 3.12 ou 3.13 |
| O navegador não abre sozinho | Acesse `http://localhost:8501` manualmente |
| "Arquivo ... não encontrado" | Confira `pasta_entrada` e `arquivo_csv` na barra lateral |
| Nenhum registro atende às evidências | Confira se os critérios do JSON batem exatamente com o texto do CSV |

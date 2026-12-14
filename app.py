"""Interface Streamlit do CSI - Operação Aurora.

Execute com:  streamlit run app.py   (ou: python main.py)
Este arquivo só monta a tela; toda a análise vem de aurora.analise.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from aurora.analise import (
    COL_ENTRADAS,
    COL_NEGADOS,
    COL_SAIDAS,
    AnaliseAurora,
)
from aurora.config import CAMINHO_CONFIG, Configuracao, ConfiguracaoInvalida
from aurora.exportacao import exportar_investigacao
from aurora.repositorio import ErroDeDados, carregar_registros

st.set_page_config(page_title="CSI - Operação Aurora", page_icon="🕵️", layout="wide")

CAMPOS_CONFIG = [
    ("arquivo_csv", "Arquivo CSV", "Nome do arquivo na pasta de entrada"),
    ("pasta_entrada", "Pasta de entrada", "Relativa à raiz do projeto ou absoluta"),
    ("pasta_saida", "Pasta de saída", "Onde os CSVs exportados são gravados"),
    ("data_incidente", "Data do incidente", "AAAA-MM-DD"),
    ("hora_inicio", "Hora inicial", "HH:MM"),
    ("hora_fim", "Hora final", "HH:MM"),
    ("local_crime", "Local do crime", "Igual ao texto do CSV"),
    ("evento_crime", "Evento do crime", "Igual ao texto do CSV"),
    ("terminal_crime", "Terminal do crime", "Igual ao texto do CSV"),
    ("inicio_expediente", "Início do expediente", "HH:MM"),
    ("fim_expediente", "Fim do expediente", "HH:MM"),
]


# ----------------------------------------------------------------------
# Dados em cache
# ----------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def _ler_csv(caminho: str, modificado_em: float, config: Configuracao) -> pd.DataFrame:
    """O mtime entra na chave do cache: se o CSV mudar no disco, é relido."""
    return carregar_registros(config)


def _carregar_config() -> Configuracao | None:
    try:
        return Configuracao.carregar()
    except ConfiguracaoInvalida as erro:
        st.error(f"Configuração inválida: {erro}")
        return None


# ----------------------------------------------------------------------
# Barra lateral: configurações e exportação
# ----------------------------------------------------------------------
def _restaurar_padroes() -> None:
    for campo, valor in vars(Configuracao()).items():
        st.session_state[f"cfg_{campo}"] = valor


def _recarregar_do_arquivo() -> None:
    for campo, _, _ in CAMPOS_CONFIG:
        st.session_state.pop(f"cfg_{campo}", None)
    st.cache_data.clear()


def barra_lateral(config: Configuracao) -> None:
    for campo, _, _ in CAMPOS_CONFIG:
        st.session_state.setdefault(f"cfg_{campo}", getattr(config, campo))

    st.sidebar.title("⚙️ Configurações")
    with st.sidebar.form("form_config"):
        for campo, rotulo, dica in CAMPOS_CONFIG:
            st.text_input(rotulo, key=f"cfg_{campo}", help=dica)
        salvar = st.form_submit_button("Salvar e aplicar", type="primary", width="stretch")
        st.form_submit_button("Restaurar padrões", on_click=_restaurar_padroes, width="stretch")

    if salvar:
        nova = Configuracao(**{c: st.session_state[f"cfg_{c}"].strip() for c, _, _ in CAMPOS_CONFIG})
        try:
            nova.validar()
            nova.salvar()
        except ConfiguracaoInvalida as erro:
            st.sidebar.error(str(erro))
        else:
            st.cache_data.clear()
            st.rerun()

    st.sidebar.button("Recarregar do arquivo", on_click=_recarregar_do_arquivo, width="stretch")
    st.sidebar.caption(f"Arquivo: `{CAMINHO_CONFIG.name}` em `config/`")


def secao_exportacao(analise: AnaliseAurora, config: Configuracao) -> None:
    st.sidebar.divider()
    st.sidebar.title("📤 Exportação")
    if st.sidebar.button("Salvar CSVs na pasta de saída", width="stretch"):
        try:
            resultado = exportar_investigacao(analise, config)
        except OSError as erro:
            st.sidebar.error(f"Erro ao exportar: {erro}")
        else:
            st.sidebar.success("Arquivos gerados:\n\n" + "\n".join(f"- `{p}`" for p in resultado.arquivos))

    st.sidebar.caption("Ou baixe diretamente:")
    arquivos = {
        "registros_tratados.csv": analise.registros_tratados(),
        "atividades_noturnas.csv": analise.atividades_noturnas().fora_expediente,
        "evidencias_crime.csv": analise.evidencias_crime(),
    }
    for nome, tabela in arquivos.items():
        st.sidebar.download_button(
            nome, tabela.to_csv(index=False).encode("utf-8-sig"),
            file_name=nome, mime="text/csv", width="stretch", key=f"dl_{nome}",
        )


# ----------------------------------------------------------------------
# Auxiliar de exibição
# ----------------------------------------------------------------------
def tabela(dados: pd.DataFrame, vazio: str = "Nenhum registro encontrado.") -> None:
    if dados.empty:
        st.info(vazio)
    else:
        st.dataframe(dados, hide_index=True, width="stretch")


# ----------------------------------------------------------------------
# Abas
# ----------------------------------------------------------------------
def aba_visao_geral(a: AnaliseAurora) -> None:
    r = a.resumo_base()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Registros", r.total_registros)
    c2.metric("Colunas", r.total_colunas)
    c3.metric("Pessoas diferentes", r.pessoas_distintas)
    c4.metric("Locais monitorados", r.locais_monitorados)
    st.caption("Colunas: " + ", ".join(r.colunas))
    st.subheader("Dez primeiros registros")
    tabela(r.primeiros_registros)


def aba_qualidade(a: AnaliseAurora) -> None:
    q = a.relatorio_qualidade()
    st.subheader("Valores ausentes por coluna")
    tabela(q.ausentes)
    st.subheader("Registros sem identificação de terminal (arquivo original)")
    tabela(q.registros_sem_terminal, "Nenhum registro sem terminal.")
    st.info(
        "Os registros incompletos foram **mantidos**: só o terminal ausente recebeu o texto "
        "'Não identificado'. Excluí-los apagaria eventos reais (entradas, saídas e acessos "
        "negados) e poderia esconder justamente a atividade suspeita."
    )


def aba_funcionarios(a: AnaliseAurora) -> None:
    p = a.perfil_funcionarios()
    c1, c2 = st.columns(2)
    c1.metric("Mais registros", ", ".join(p.mais_registros) or "-")
    c2.metric("Mais acessos negados", ", ".join(p.mais_acessos_negados) or "-")

    st.subheader("Resumo por funcionário")
    tabela(p.resumo)
    st.bar_chart(p.resumo.set_index("pessoa")[[COL_ENTRADAS, COL_NEGADOS, COL_SAIDAS]])

    e1, e2, e3 = st.columns(3)
    with e1:
        st.subheader("Entradas na sala de servidores")
        tabela(p.entradas_servidor)
    with e2:
        st.subheader("Eventos por local")
        tabela(p.eventos_por_local)
    with e3:
        st.subheader("Acessos negados por local")
        tabela(p.negados_por_local)
    st.caption("Atenção: muitos acessos negados não significam, por si só, culpa.")


def aba_horarios(a: AnaliseAurora) -> None:
    c = a.configuracao
    n = a.atividades_noturnas()
    st.caption(f"Expediente: {c.inicio_expediente} às {c.fim_expediente}")

    m1, m2 = st.columns(2)
    m1.metric("Registros fora do expediente", len(n.fora_expediente))
    m2.metric("Entradas autorizadas fora do expediente", len(n.entradas_fora))

    st.subheader("Registros fora do expediente")
    tabela(n.fora_expediente)
    e1, e2 = st.columns(2)
    with e1:
        st.subheader("Quantidade por funcionário")
        tabela(n.por_funcionario)
    with e2:
        st.subheader("Sala de servidores fora do expediente")
        tabela(n.entradas_servidor_fora)
    st.subheader("Entradas autorizadas fora do expediente")
    tabela(n.entradas_fora)


def aba_incidente(a: AnaliseAurora) -> None:
    r = a.investigar_incidente()
    st.subheader("Critérios utilizados")
    st.markdown("\n".join(f"- **{k}:** {v}" for k, v in r.criterios.items()))

    if not r.encontrou:
        st.warning("Nenhum registro atende simultaneamente a todas as evidências.")
        return

    st.subheader("Registros que atendem a todos os critérios")
    tabela(r.evidencias)
    for s in r.suspeitos:
        st.success(f"Pessoa associada à credencial: **{s.nome}** ({', '.join(s.credenciais)})")
        st.subheader(f"Atividades de {s.nome} no dia do incidente")
        tabela(s.atividades_do_dia)
    st.warning(
        "A identificação associa o registro a uma credencial e a uma pessoa cadastrada. "
        "Isso, por si só, não comprova quem utilizou fisicamente a credencial."
    )


def aba_consulta(a: AnaliseAurora) -> None:
    nome = st.text_input("Nome do funcionário", placeholder="Ex.: Diego Lima")
    st.caption("Disponíveis: " + ", ".join(a.nomes_funcionarios()))
    if not nome.strip():
        st.info("Digite o nome de um funcionário para consultar.")
        return

    r = a.consultar_funcionario(nome)
    if not r.encontrado:
        st.error(f"'{r.nome_consultado}' não foi encontrado na base.")
        return

    st.subheader(r.nome_encontrado)
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total de eventos", r.total_eventos)
    c2.metric("Entradas autorizadas", r.entradas_autorizadas)
    c3.metric("Acessos negados", r.acessos_negados)
    c4.metric("Saídas", r.saidas)
    c5.metric("Fora do expediente", r.fora_expediente)

    t1, t2 = st.columns([3, 1])
    with t1:
        st.markdown("**Registros**")
        tabela(r.registros)
    with t2:
        st.markdown("**Locais**")
        tabela(r.locais)


# ----------------------------------------------------------------------
# Página
# ----------------------------------------------------------------------
st.title("🕵️ CSI - Operação Aurora")
st.caption("Sistema de investigação dos registros de acesso do Instituto Aurora")

config = _carregar_config()
barra_lateral(config or Configuracao())
if config is None:
    st.stop()

try:
    caminho = config.caminho_csv
    modificado = caminho.stat().st_mtime if caminho.is_file() else 0.0
    registros = _ler_csv(str(caminho), modificado, config)
except ErroDeDados as erro:
    st.error(str(erro))
    st.stop()

analise = AnaliseAurora(registros, config)
secao_exportacao(analise, config)

abas = st.tabs([
    "Visão geral", "Qualidade dos dados", "Funcionários",
    "Acessos e horários", "Incidente", "Consultar funcionário",
])
for aba, funcao in zip(abas, [
    aba_visao_geral, aba_qualidade, aba_funcionarios,
    aba_horarios, aba_incidente, aba_consulta,
]):
    with aba:
        funcao(analise)

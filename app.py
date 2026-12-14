"""Interface Streamlit do CSI - Operação Aurora.

Execute com:  streamlit run app.py   (ou: python main.py)
Este arquivo só monta a tela; toda a análise vem do pacote aurora.
"""
from __future__ import annotations

import streamlit as st

from aurora import funcionarios, horarios, incidente, qualidade_dos_dados, resumo_geral
from aurora.exportacao import exportar_investigacao, montar_tabelas_de_saida
from aurora.filtros_e_contagens import filtrar_fora_do_expediente
from aurora.importacoes import *
from aurora.repositorio import ErroDeDados, carregar_registros

st.set_page_config(page_title="CSI - Operação Aurora", page_icon="🕵️", layout="wide")

# (campo da Configuracao, rótulo no formulário, dica de preenchimento)
CAMPOS_DO_FORMULARIO = [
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


def chave_do_campo(campo: str) -> str:
    """Nome usado para guardar o valor do campo no st.session_state.

    Parâmetros:
        campo: nome do campo da Configuracao (ex.: "hora_inicio").
    """
    return f"cfg_{campo}"


# ----------------------------------------------------------------------
# Dados em cache
# ----------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def ler_csv_com_cache(caminho_csv: str, ultima_modificacao: float) -> pd.DataFrame:
    """Lê o CSV uma vez e reaproveita o resultado.

    Os dois parâmetros não são usados no corpo: existem só para formar a chave
    do cache. Se o arquivo mudar de nome ou for alterado no disco, a chave muda
    e o CSV é lido de novo. (Não podem começar com "_": o Streamlit ignora
    esses parâmetros na chave.)

    Parâmetros:
        caminho_csv: caminho do CSV configurado.
        ultima_modificacao: data da última alteração do arquivo (os.stat().st_mtime).
    """
    return carregar_registros()


def carregar_configuracao() -> bool:
    """Lê config/config.json. Devolve False (e mostra o erro) se for inválido.

    Não recebe parâmetros: o caminho do arquivo vem de aurora.config.
    """
    try:
        Configuracao.carregar()
    except ConfiguracaoInvalida as erro:
        st.error(f"Configuração inválida: {erro}")
        return False
    return True


# ----------------------------------------------------------------------
# Barra lateral: configurações e exportação
# ----------------------------------------------------------------------
def restaurar_valores_padrao() -> None:
    """Preenche o formulário com config_padrao.json (só grava se o usuário salvar).

    Chamada pelo botão "Restaurar padrões". Se o arquivo padrão estiver ausente
    ou inválido, mostra o erro e não altera o formulário.
    """
    try:
        valores_padrao = Configuracao.padroes()
    except ConfiguracaoInvalida as erro:
        st.sidebar.error(f"Não foi possível restaurar os padrões: {erro}")
        return
    for campo, valor in valores_padrao.items():
        st.session_state[chave_do_campo(campo)] = valor


def recarregar_formulario_do_arquivo() -> None:
    """Esquece o que foi digitado e relê config.json; também limpa o cache dos dados.

    Chamada pelo botão "Recarregar do arquivo".
    """
    for campo, _, _ in CAMPOS_DO_FORMULARIO:
        st.session_state.pop(chave_do_campo(campo), None)
    st.cache_data.clear()


def escolher_valores_do_formulario(configuracao_valida: bool) -> dict[str, str]:
    """Valores que preenchem o formulário quando a página abre.

    Com configuração válida, usa a atual. Se não, usa config_padrao.json para o
    usuário corrigir; e se nem o padrão puder ser lido, mostra o erro e deixa os
    campos vazios.

    Parâmetros:
        configuracao_valida: resultado de carregar_configuracao().
    """
    if configuracao_valida:
        return Configuracao.valores()
    try:
        return Configuracao.padroes()
    except ConfiguracaoInvalida as erro:
        st.error(f"Valores padrão indisponíveis: {erro}")
        return {}


def mostrar_formulario_de_configuracao(valores_iniciais: dict[str, str]) -> None:
    """Formulário de configurações da barra lateral, com os botões de salvar e restaurar.

    Parâmetros:
        valores_iniciais: {campo: valor} usado para preencher os campos na primeira
            vez que a página abre; campo ausente aparece vazio.
    """
    for campo, _, _ in CAMPOS_DO_FORMULARIO:
        st.session_state.setdefault(chave_do_campo(campo), valores_iniciais.get(campo, ""))

    st.sidebar.title("⚙️ Configurações")
    with st.sidebar.form("form_config"):
        for campo, rotulo, dica in CAMPOS_DO_FORMULARIO:
            st.text_input(rotulo, key=chave_do_campo(campo), help=dica)
        clicou_em_salvar = st.form_submit_button("Salvar e aplicar", type="primary", width="stretch")
        st.form_submit_button("Restaurar padrões", on_click=restaurar_valores_padrao, width="stretch")

    if clicou_em_salvar:
        valores_digitados = {
            campo: st.session_state[chave_do_campo(campo)].strip()
            for campo, _, _ in CAMPOS_DO_FORMULARIO
        }
        try:
            Configuracao.aplicar_e_salvar(valores_digitados)
        except ConfiguracaoInvalida as erro:
            st.sidebar.error(str(erro))
        else:
            st.cache_data.clear()
            st.rerun()

    st.sidebar.button("Recarregar do arquivo", on_click=recarregar_formulario_do_arquivo, width="stretch")
    st.sidebar.caption(f"Arquivo: `{CAMINHO_CONFIG.name}` em `config/`")


def mostrar_exportacao(registros: pd.DataFrame) -> None:
    """Botão que grava os CSVs na pasta de saída e botões para baixá-los.

    Parâmetros:
        registros: tabela de registros já tratada.
    """
    st.sidebar.divider()
    st.sidebar.title("📤 Exportação")
    if st.sidebar.button("Salvar CSVs na pasta de saída", width="stretch"):
        try:
            caminhos_gerados = exportar_investigacao(registros)
        except OSError as erro:
            st.sidebar.error(f"Erro ao exportar: {erro}")
        else:
            st.sidebar.success("Arquivos gerados:\n\n" + "\n".join(f"- `{caminho}`" for caminho in caminhos_gerados))

    st.sidebar.caption("Ou baixe diretamente:")
    for nome_arquivo, tabela_do_arquivo in montar_tabelas_de_saida(registros).items():
        st.sidebar.download_button(
            nome_arquivo,
            tabela_do_arquivo.to_csv(index=False).encode("utf-8-sig"),
            file_name=nome_arquivo,
            mime="text/csv",
            width="stretch",
            key=f"dl_{nome_arquivo}",
        )


# ----------------------------------------------------------------------
# Exibição
# ----------------------------------------------------------------------
def mostrar_tabela(dados: pd.DataFrame, mensagem: str = "Nenhum registro encontrado.") -> None:
    """Mostra a tabela, ou uma mensagem se ela não tiver linhas.

    Parâmetros:
        dados: tabela a exibir.
        mensagem_se_vazia: texto mostrado no lugar da tabela quando ela está vazia.
    """
    if dados.empty:
        st.info(mensagem)
    else:
        st.dataframe(dados, hide_index=True, width="stretch")


# ----------------------------------------------------------------------
# Abas
# ----------------------------------------------------------------------
def mostrar_aba_visao_geral(registros: pd.DataFrame) -> None:
    """Aba "Visão geral": números gerais e os dez primeiros registros.

    Parâmetros:
        registros: tabela de registros já tratada.
    """
    resumo = resumo_geral.resumir_registros(registros)

    coluna_registros, coluna_colunas, coluna_pessoas, coluna_locais = st.columns(4)
    coluna_registros.metric("Registros", resumo["total_registros"])
    coluna_colunas.metric("Colunas", resumo["total_colunas"])
    coluna_pessoas.metric("Pessoas diferentes", resumo["pessoas_distintas"])
    coluna_locais.metric("Locais monitorados", resumo["locais_monitorados"])
    st.caption("Colunas: " + ", ".join(resumo["colunas"]))

    st.subheader("Dez primeiros registros")
    mostrar_tabela(resumo["primeiros_registros"])


def mostrar_aba_qualidade(registros_originais: pd.DataFrame, registros: pd.DataFrame) -> None:
    """Aba "Qualidade dos dados": valores ausentes antes e depois do tratamento.

    Parâmetros:
        registros_originais: tabela como veio do CSV.
        registros: a mesma tabela depois do tratamento.
    """
    st.subheader("Valores ausentes por coluna")
    mostrar_tabela(qualidade_dos_dados.contar_valores_ausentes_por_coluna(registros_originais, registros))

    st.subheader("Registros sem identificação de terminal (arquivo original)")
    mostrar_tabela(
        qualidade_dos_dados.listar_registros_sem_terminal(registros_originais),
        "Nenhum registro sem terminal.",
    )
    st.info(
        "Os registros incompletos foram **mantidos**: só o terminal ausente recebeu o texto "
        "'Não identificado'. Excluí-los apagaria eventos reais (entradas, saídas e acessos "
        "negados) e poderia esconder justamente a atividade suspeita."
    )


def mostrar_aba_funcionarios(registros: pd.DataFrame) -> None:
    """Aba "Funcionários": resumo por pessoa, gráfico e contagens por local.

    Parâmetros:
        registros: tabela de registros já tratada.
    """
    contagem = funcionarios.contar_eventos_por_funcionario(registros)
    mais_registros = funcionarios.funcionarios_com_maior_valor(contagem, COL_TOTAL)
    mais_negados = funcionarios.funcionarios_com_maior_valor(contagem, COL_NEGADOS)

    coluna_mais_registros, coluna_mais_negados = st.columns(2)
    coluna_mais_registros.metric("Mais registros", ", ".join(mais_registros) or "-")
    coluna_mais_negados.metric("Mais acessos negados", ", ".join(mais_negados) or "-")

    st.subheader("Resumo por funcionário")
    mostrar_tabela(contagem)
    st.bar_chart(contagem.set_index("pessoa")[[COL_ENTRADAS, COL_NEGADOS, COL_SAIDAS]])

    coluna_entradas, coluna_eventos, coluna_negados = st.columns(3)
    with coluna_entradas:
        st.subheader("Entradas na sala de servidores")
        mostrar_tabela(funcionarios.contar_entradas_na_sala_de_servidores(registros))
    with coluna_eventos:
        st.subheader("Eventos por local")
        mostrar_tabela(funcionarios.contar_eventos_por_local(registros))
    with coluna_negados:
        st.subheader("Acessos negados por local")
        mostrar_tabela(funcionarios.contar_acessos_negados_por_local(registros))
    st.caption("Atenção: muitos acessos negados não significam, por si só, culpa.")


def mostrar_aba_horarios(registros: pd.DataFrame) -> None:
    """Aba "Acessos e horários": o que aconteceu fora do expediente.

    Parâmetros:
        registros: tabela de registros já tratada.
    """
    fora_do_expediente = filtrar_fora_do_expediente(registros)
    entradas_fora = horarios.filtrar_entradas_fora_do_expediente(registros)
    st.caption(f"Expediente: {Configuracao.inicio_expediente} às {Configuracao.fim_expediente}")

    coluna_registros_fora, coluna_entradas_fora = st.columns(2)
    coluna_registros_fora.metric("Registros fora do expediente", len(fora_do_expediente))
    coluna_entradas_fora.metric("Entradas autorizadas fora do expediente", len(entradas_fora))

    st.subheader("Registros fora do expediente")
    mostrar_tabela(fora_do_expediente)

    coluna_por_funcionario, coluna_sala_servidores = st.columns(2)
    with coluna_por_funcionario:
        st.subheader("Quantidade por funcionário")
        mostrar_tabela(horarios.contar_registros_fora_do_expediente_por_funcionario(registros))
    with coluna_sala_servidores:
        st.subheader("Sala de servidores fora do expediente")
        mostrar_tabela(horarios.filtrar_entradas_na_sala_de_servidores_fora_do_expediente(registros))

    st.subheader("Entradas autorizadas fora do expediente")
    mostrar_tabela(entradas_fora)


def mostrar_aba_incidente(registros: pd.DataFrame) -> None:
    """Aba "Incidente": critérios, evidências e pessoas ligadas a elas.

    Parâmetros:
        registros: tabela de registros já tratada.
    """
    st.subheader("Critérios utilizados")
    criterios = incidente.descrever_criterios_do_incidente()
    st.markdown("\n".join(f"- **{criterio}:** {valor}" for criterio, valor in criterios.items()))

    evidencias = incidente.filtrar_evidencias_do_crime(registros)
    if evidencias.empty:
        st.warning("Nenhum registro atende simultaneamente a todas as evidências.")
        return

    st.subheader("Registros que atendem a todos os critérios")
    mostrar_tabela(evidencias)
    for pessoa in incidente.identificar_pessoas_das_evidencias(registros, evidencias):
        st.success(f"Pessoa associada à credencial: **{pessoa['nome']}** ({', '.join(pessoa['credenciais'])})")
        st.subheader(f"Atividades de {pessoa['nome']} no dia do incidente")
        mostrar_tabela(pessoa["atividades_do_dia"])
    st.warning(
        "A identificação associa o registro a uma credencial e a uma pessoa cadastrada. "
        "Isso, por si só, não comprova quem utilizou fisicamente a credencial."
    )


def mostrar_aba_consulta(registros: pd.DataFrame) -> None:
    """Aba "Consultar funcionário": busca por nome e mostra os números da pessoa.

    Parâmetros:
        registros: tabela de registros já tratada.
    """
    nome_digitado = st.text_input("Nome do funcionário", placeholder="Ex.: Diego Lima")
    st.caption("Disponíveis: " + ", ".join(funcionarios.listar_nomes_dos_funcionarios(registros)))
    if not nome_digitado.strip():
        st.info("Digite o nome de um funcionário para consultar.")
        return

    consulta = funcionarios.consultar_funcionario(registros, nome_digitado)
    if not consulta["encontrado"]:
        st.error(f"'{consulta['nome_consultado']}' não foi encontrado na base.")
        return

    st.subheader(consulta["nome_encontrado"])
    coluna_total, coluna_entradas, coluna_negados, coluna_saidas, coluna_fora = st.columns(5)
    coluna_total.metric("Total de eventos", consulta["total_eventos"])
    coluna_entradas.metric("Entradas autorizadas", consulta["entradas_autorizadas"])
    coluna_negados.metric("Acessos negados", consulta["acessos_negados"])
    coluna_saidas.metric("Saídas", consulta["saidas"])
    coluna_fora.metric("Fora do expediente", consulta["fora_expediente"])

    coluna_registros, coluna_locais = st.columns([3, 1])
    with coluna_registros:
        st.markdown("**Registros**")
        mostrar_tabela(consulta["registros"])
    with coluna_locais:
        st.markdown("**Locais**")
        mostrar_tabela(consulta["locais"])


# ----------------------------------------------------------------------
# Página
# ----------------------------------------------------------------------
st.title("🕵️ CSI - Operação Aurora")
st.caption("Sistema de investigação dos registros de acesso do Instituto Aurora")

configuracao_valida = carregar_configuracao()
mostrar_formulario_de_configuracao(escolher_valores_do_formulario(configuracao_valida))
if not configuracao_valida:
    st.stop()

try:
    caminho_csv = Configuracao.caminho_csv()
    ultima_modificacao = caminho_csv.stat().st_mtime if caminho_csv.is_file() else 0.0
    registros_originais = ler_csv_com_cache(str(caminho_csv), ultima_modificacao)
except ErroDeDados as erro:
    st.error(str(erro))
    st.stop()

registros = qualidade_dos_dados.preencher_terminais_ausentes(registros_originais)
mostrar_exportacao(registros)

aba_visao_geral, aba_qualidade, aba_funcionarios, aba_horarios, aba_incidente, aba_consulta = st.tabs([
    "Visão geral", "Qualidade dos dados", "Funcionários",
    "Acessos e horários", "Incidente", "Consultar funcionário",
])
with aba_visao_geral:
    mostrar_aba_visao_geral(registros)
with aba_qualidade:
    mostrar_aba_qualidade(registros_originais, registros)
with aba_funcionarios:
    mostrar_aba_funcionarios(registros)
with aba_horarios:
    mostrar_aba_horarios(registros)
with aba_incidente:
    mostrar_aba_incidente(registros)
with aba_consulta:
    mostrar_aba_consulta(registros)

"""Interface Web Streamlit da Barbearia ARQDBA2 (Oracle Database & PL/SQL).

Padrao operacional de barbearia:
- Navegacao lateral fixa (Painel do Dia, Agenda & Atendimentos, Novo Agendamento,
  Caixa & Comissoes, Clientes & Catalogo, Consultas SQL & Auditoria)
- Identidade visual escura e dourada (#0F1115 / #171A21 / #D4A353)
- Integracao direta com python-oracledb para Views, Functions, Procedures e Triggers
"""

from __future__ import annotations

import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from barbearia_service import (  # noqa: E402
    ANALYTICAL_QUERIES,
    BarbeariaBusinessError,
    DemoBarbeariaStore,
    check_oracle_health,
    fetch_dashboard_oracle,
    oracle_cadastrar_cliente,
    oracle_calcular_comissao_barbeiro,
    oracle_calcular_total_agendamento,
    oracle_cancelar_atendimento,
    oracle_concluir_atendimento,
    oracle_criar_agendamento,
    oracle_executar_consulta,
    oracle_iniciar_atendimento,
)


st.set_page_config(
    page_title="Barbearia ARQDBA2 — Gestao & Agenda",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------------------------------------------------------------
# ESTILOS CSS (BARBEARIA CLASSICA DARK & GOLD)
# ------------------------------------------------------------------------------
CUSTOM_CSS = """
<style>
  .block-container {
    padding-top: 1.4rem;
    padding-bottom: 2.5rem;
    max-width: 1380px;
  }
  [data-testid="stSidebar"] {
    background-color: #13161D;
    border-right: 1px solid #252A34;
  }
  .brand-box {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 4px 0 12px 0;
    border-bottom: 1px solid #252A34;
    margin-bottom: 12px;
  }
  .brand-badge {
    width: 42px;
    height: 42px;
    border-radius: 10px;
    background: linear-gradient(135deg, #D4A353 0%, #9A712C 100%);
    color: #0F1115;
    font-weight: 800;
    font-size: 17px;
    display: flex;
    align-items: center;
    justify-content: center;
    letter-spacing: 0.5px;
    flex-shrink: 0;
  }
  .brand-title {
    font-size: 16px;
    font-weight: 700;
    color: #F8FAFC;
    line-height: 1.2;
  }
  .brand-sub {
    font-size: 12px;
    color: #94A3B8;
    margin-top: 2px;
  }
  .page-header {
    display: flex;
    flex-wrap: wrap;
    align-items: flex-end;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 1rem;
    padding-bottom: 0.75rem;
    border-bottom: 1px solid #252A34;
  }
  .page-title {
    font-size: 1.65rem;
    font-weight: 700;
    color: #F8FAFC;
    margin: 0;
    line-height: 1.2;
  }
  .page-subtitle {
    font-size: 0.9rem;
    color: #94A3B8;
    margin-top: 4px;
  }
  .source-pill {
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 12px;
    padding: 5px 11px;
    border-radius: 999px;
    background: #171A21;
    border: 1px solid #2C323F;
    color: #CBD5E1;
  }
  .source-pill.ok { border-color: #1E5631; color: #86EFAC; background: #102418; }
  .source-pill.demo { border-color: #8A6220; color: #FDE68A; background: #221B10; }
  .source-pill.err { border-color: #7F1D1D; color: #FCA5A5; background: #261417; }

  .console-box {
    background: #171A21;
    border: 1px solid #282D38;
    border-left: 4px solid #D4A353;
    border-radius: 8px;
    padding: 10px 14px;
    margin-bottom: 1rem;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    font-size: 13px;
  }
  .console-box.ok { border-left-color: #22C55E; }
  .console-box.err { border-left-color: #EF4444; background: #231518; }
  .console-code {
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 11px;
    padding: 2px 8px;
    border-radius: 5px;
    background: #0F1115;
    border: 1px solid #2E3440;
    color: #E2E8F0;
    white-space: nowrap;
  }

  [data-testid="stMetric"] {
    background-color: #171A21;
    border: 1px solid #262B36;
    border-radius: 10px;
    padding: 14px 16px;
  }
  [data-testid="stMetricLabel"] {
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.35px;
    color: #94A3B8;
  }
  [data-testid="stMetricValue"] {
    color: #D4A353;
    font-weight: 700;
    font-size: 1.45rem;
  }

  .status-badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.3px;
  }
  .status-AGENDADO { background: rgba(59, 130, 246, 0.18); color: #93C5FD; border: 1px solid rgba(59, 130, 246, 0.35); }
  .status-EM_ANDAMENTO { background: rgba(245, 158, 11, 0.18); color: #FCD34D; border: 1px solid rgba(245, 158, 11, 0.35); }
  .status-CONCLUIDO { background: rgba(34, 197, 94, 0.18); color: #86EFAC; border: 1px solid rgba(34, 197, 94, 0.35); }
  .status-CANCELADO { background: rgba(239, 68, 68, 0.16); color: #FCA5A5; border: 1px solid rgba(239, 68, 68, 0.35); }

  .os-time {
    font-size: 17px;
    font-weight: 700;
    color: #F8FAFC;
  }
  .os-date {
    font-size: 12px;
    color: #94A3B8;
  }
  .os-title {
    font-size: 15px;
    font-weight: 700;
    color: #F8FAFC;
    margin-bottom: 2px;
  }
  .os-meta {
    font-size: 13px;
    color: #94A3B8;
  }
  .os-price {
    font-size: 16px;
    font-weight: 700;
    color: #D4A353;
  }
  .summary-card {
    background: #171A21;
    border: 1px solid #2D3340;
    border-top: 3px solid #D4A353;
    border-radius: 10px;
    padding: 16px;
  }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# ------------------------------------------------------------------------------
# UTILITARIOS E ESTADO DE SESSAO
# ------------------------------------------------------------------------------


def fmt_brl(value: Any) -> str:
    if value is None:
        return "-"
    num = float(value)
    formatted = f"{num:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {formatted}"


def init_state() -> None:
    if "demo_store" not in st.session_state:
        st.session_state.demo_store = DemoBarbeariaStore()
    if "use_demo_mode" not in st.session_state:
        st.session_state.use_demo_mode = False
    if "console" not in st.session_state:
        st.session_state.console = {
            "kind": "idle",
            "msg": "Pronto. Execute qualquer acao para acompanhar o retorno das procedures, functions e triggers.",
            "code": "IDLE",
        }
    if "selected_query" not in st.session_state:
        st.session_state.selected_query = next(iter(ANALYTICAL_QUERIES.keys()))


def set_console(kind: str, msg: str, code: str) -> None:
    st.session_state.console = {"kind": kind, "msg": msg, "code": code}


def handle_business_error(exc: BarbeariaBusinessError) -> None:
    log_suffix = f" (gravado em TB_LOG_AUDITORIA #{exc.id_log})" if exc.id_log else ""
    set_console("err", f"{exc.ora_code}: {exc.message}{log_suffix}", exc.ora_code)


def is_demo_active(health: dict[str, Any]) -> bool:
    return bool(st.session_state.use_demo_mode and not health["ok"])


def get_backend_actions(demo_mode: bool) -> dict[str, Any]:
    store: DemoBarbeariaStore = st.session_state.demo_store
    if demo_mode:
        return {
            "fetch_dashboard": store.fetch_dashboard,
            "calcular_total": store.calcular_total,
            "calcular_comissao": store.calcular_comissao,
            "criar_agendamento": store.criar_agendamento,
            "iniciar_atendimento": store.iniciar_atendimento,
            "cancelar_atendimento": store.cancelar_atendimento,
            "concluir_atendimento": store.concluir_atendimento,
            "cadastrar_cliente": store.cadastrar_cliente,
            "executar_consulta": store.executar_consulta,
        }
    return {
        "fetch_dashboard": fetch_dashboard_oracle,
        "calcular_total": oracle_calcular_total_agendamento,
        "calcular_comissao": oracle_calcular_comissao_barbeiro,
        "criar_agendamento": oracle_criar_agendamento,
        "iniciar_atendimento": oracle_iniciar_atendimento,
        "cancelar_atendimento": oracle_cancelar_atendimento,
        "concluir_atendimento": oracle_concluir_atendimento,
        "cadastrar_cliente": oracle_cadastrar_cliente,
        "executar_consulta": oracle_executar_consulta,
    }


def style_plotly_fig(fig: go.Figure, height: int = 340) -> go.Figure:
    fig.update_layout(
        height=height,
        paper_bgcolor="#171A21",
        plot_bgcolor="#171A21",
        font=dict(color="#E2E8F0", size=12),
        margin=dict(l=16, r=16, t=38, b=20),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            bgcolor="rgba(0,0,0,0)",
        ),
    )
    fig.update_xaxes(showgrid=False, linecolor="#2B313D", automargin=True)
    fig.update_yaxes(
        gridcolor="#232833", zerolinecolor="#2B313D", automargin=True
    )
    return fig


# ------------------------------------------------------------------------------
# DIALOGS DE OPERACAO DA BARBEARIA (CHECKOUT PDV E CANCELAMENTO)
# ------------------------------------------------------------------------------


@st.dialog("Concluir & Quitar Atendimento (PDV)", width="medium")
def dialog_concluir_atendimento(ag: dict[str, Any], actions: dict[str, Any]) -> None:
    st.markdown(
        f"**Ordem de Servico #{ag['id_agendamento']}** — {ag['cliente_nome']} "
        f"com **{ag['barbeiro_nome']}**"
    )
    st.caption(
        f"Horario: {ag['data_formatada']} {ag['hora_inicio']} - {ag['hora_fim']} · "
        f"Servicos: {ag.get('servicos_resumo') or '-'}"
    )

    bruto = float(ag.get("valor_previsto") or 0.0)
    st.info(f"Valor bruto dos itens (FNC_CALCULAR_TOTAL_AGENDAMENTO): **{fmt_brl(bruto)}**")

    col1, col2 = st.columns(2)
    with col1:
        desconto = st.number_input(
            "Desconto (R$)",
            min_value=0.0,
            max_value=max(0.0, round(bruto - 0.01, 2)),
            value=0.0,
            step=1.0,
            format="%.2f",
            help="Validado no Oracle: nao negativo e menor que o valor bruto (-20015).",
        )
    with col2:
        forma = st.selectbox(
            "Forma de Pagamento",
            options=["PIX", "DINHEIRO", "CARTAO_DEBITO", "CARTAO_CREDITO"],
            help="Restricao CHECK CK_PAGAMENTO_FORMA no Oracle (-20016).",
        )

    liquido_prev = round(bruto - float(desconto), 2)
    st.metric("Valor Liquido a Receber", fmt_brl(liquido_prev))

    c_cancel, c_ok = st.columns(2)
    with c_cancel:
        if st.button("Voltar", width="stretch"):
            st.rerun()
    with c_ok:
        if st.button("Confirmar Recebimento", type="primary", width="stretch"):
            try:
                pago = actions["concluir_atendimento"](
                    int(ag["id_agendamento"]), float(desconto), forma
                )
                set_console(
                    "ok",
                    f"Atendimento #{ag['id_agendamento']} concluido via PRC_CONCLUIR_ATENDIMENTO. "
                    f"Valor pago (OUT): {fmt_brl(pago)} ({forma}).",
                    "COMMIT",
                )
                st.rerun()
            except BarbeariaBusinessError as exc:
                handle_business_error(exc)
                st.error(f"{exc.ora_code}: {exc.message}")


@st.dialog("Cancelar Atendimento", width="small")
def dialog_cancelar_atendimento(ag: dict[str, Any], actions: dict[str, Any]) -> None:
    st.markdown(
        f"Cancelar **OS #{ag['id_agendamento']}** de **{ag['cliente_nome']}** "
        f"({ag['data_formatada']} {ag['hora_inicio']})?"
    )
    motivo = st.text_input(
        "Motivo do cancelamento (opcional)",
        value="Solicitado pelo cliente",
        max_chars=180,
    )
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Voltar", width="stretch"):
            st.rerun()
    with c2:
        if st.button("Confirmar Cancelamento", type="primary", width="stretch"):
            try:
                actions["cancelar_atendimento"](int(ag["id_agendamento"]), motivo)
                set_console(
                    "ok",
                    f"Agendamento #{ag['id_agendamento']} cancelado via PKG_BARBEARIA.PRC_CANCELAR_ATENDIMENTO.",
                    "COMMIT",
                )
                st.rerun()
            except BarbeariaBusinessError as exc:
                handle_business_error(exc)
                st.error(f"{exc.ora_code}: {exc.message}")


# ------------------------------------------------------------------------------
# PAGINAS DO SISTEMA DE BARBEARIA
# ------------------------------------------------------------------------------


def render_painel_do_dia(data: dict[str, Any], actions: dict[str, Any]) -> None:
    kpis = data["kpis"]
    agenda = data["agenda"]
    faturamento = data["faturamento"]
    pag_forma = data["pagamentos_por_forma"]

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric(
        "Total de OS",
        int(kpis["total_agendamentos"]),
        help="Total de ordens de servico registradas em TB_AGENDAMENTO.",
    )
    c2.metric(
        "Em Aberto",
        int(kpis["agendamentos_abertos"]),
        help="Agendamentos com status AGENDADO ou EM_ANDAMENTO.",
    )
    c3.metric(
        "Concluidos",
        int(kpis["agendamentos_concluidos"]),
        help="Atendimentos finalizados e quitados em TB_PAGAMENTO.",
    )
    c4.metric(
        "Faturamento",
        fmt_brl(kpis["faturamento_liquido"]),
        help="Soma de valor_pago em TB_PAGAMENTO apos descontos.",
    )
    c5.metric(
        "Auditoria",
        int(kpis["total_logs"]),
        help="Registros gravados pelas triggers DML e PRC_REGISTRAR_ERRO_LOG.",
    )

    st.markdown("")
    col_left, col_right = st.columns([1.35, 1.0], gap="large")

    with col_left:
        with st.container(border=True):
            st.subheader("Fila de Atendimento (Em Aberto)")
            abertos = [
                a for a in agenda if a["status"] in ("EM_ANDAMENTO", "AGENDADO")
            ]
            if not abertos:
                st.info("Nenhum atendimento em aberto no momento.")
            else:
                for ag in abertos[:6]:
                    c_info, c_act = st.columns([2.0, 1.5])
                    with c_info:
                        st.markdown(
                            f"<div class='os-title'>#{ag['id_agendamento']} · {ag['cliente_nome']} "
                            f"<span class='status-badge status-{ag['status']}'>{ag['status']}</span></div>"
                            f"<div class='os-meta'>{ag['data_formatada']} · {ag['hora_inicio']} - {ag['hora_fim']} "
                            f"({ag['duracao_minutos']} min) · Barbeiro: <strong>{ag['barbeiro_nome']}</strong></div>"
                            f"<div class='os-meta'>{ag.get('servicos_resumo') or '-'} · "
                            f"Previsto: <strong>{fmt_brl(ag['valor_previsto'])}</strong></div>",
                            unsafe_allow_html=True,
                        )
                    with c_act:
                        b1, b2 = st.columns(2)
                        with b1:
                            if ag["status"] == "AGENDADO":
                                if st.button(
                                    "Iniciar",
                                    key=f"dash_ini_{ag['id_agendamento']}",
                                    width="stretch",
                                ):
                                    try:
                                        actions["iniciar_atendimento"](
                                            int(ag["id_agendamento"])
                                        )
                                        set_console(
                                            "ok",
                                            f"OS #{ag['id_agendamento']} iniciada (EM_ANDAMENTO) via PKG_BARBEARIA.PRC_INICIAR_ATENDIMENTO.",
                                            "COMMIT",
                                        )
                                        st.rerun()
                                    except BarbeariaBusinessError as exc:
                                        handle_business_error(exc)
                                        st.rerun()
                        with b2:
                            if st.button(
                                "Caixa",
                                key=f"dash_concl_{ag['id_agendamento']}",
                                type="primary",
                                width="stretch",
                            ):
                                dialog_concluir_atendimento(ag, actions)
                    st.divider()

    with col_right:
        with st.container(border=True):
            st.subheader("Faturamento por Barbeiro")
            df_fat = pd.DataFrame(faturamento)
            if not df_fat.empty and df_fat["total_liquido"].sum() > 0:
                df_agg = (
                    df_fat.groupby("barbeiro_nome", as_index=False)[
                        ["total_liquido", "comissao_calculada"]
                    ]
                    .sum()
                    .sort_values("total_liquido", ascending=True)
                )
                fig = go.Figure()
                fig.add_trace(
                    go.Bar(
                        y=df_agg["barbeiro_nome"],
                        x=df_agg["total_liquido"],
                        name="Liquido (R$)",
                        orientation="h",
                        marker_color="#D4A353",
                    )
                )
                fig.add_trace(
                    go.Bar(
                        y=df_agg["barbeiro_nome"],
                        x=df_agg["comissao_calculada"],
                        name="Comissao (R$)",
                        orientation="h",
                        marker_color="#3B82F6",
                    )
                )
                fig.update_layout(barmode="group")
                st.plotly_chart(style_plotly_fig(fig, height=270), width="stretch")
            else:
                st.info("Ainda nao ha pagamentos concluidos para exibir o grafico.")

        with st.container(border=True):
            st.subheader("Formas de Pagamento")
            df_pag = pd.DataFrame(pag_forma)
            if not df_pag.empty:
                fig_pag = px.pie(
                    df_pag,
                    values="total_pago",
                    names="forma_pagamento",
                    hole=0.52,
                    color_discrete_sequence=["#D4A353", "#3B82F6", "#22C55E", "#A855F7"],
                )
                fig_pag.update_traces(textposition="inside", textinfo="percent+label")
                st.plotly_chart(style_plotly_fig(fig_pag, height=240), width="stretch")
            else:
                st.info("Nenhum pagamento registrado.")


def render_agenda(data: dict[str, Any], actions: dict[str, Any]) -> None:
    agenda = data["agenda"]
    barbeiros = data["barbeiros"]

    with st.container(border=True):
        f1, f2, f3, f4 = st.columns([1.2, 1.4, 1.4, 1.0])
        with f1:
            filtro_status = st.selectbox(
                "Status",
                options=["Todos", "AGENDADO", "EM_ANDAMENTO", "CONCLUIDO", "CANCELADO"],
            )
        with f2:
            nomes_b = ["Todos"] + [b["nome"] for b in barbeiros]
            filtro_barbeiro = st.selectbox("Barbeiro", options=nomes_b)
        with f3:
            busca_cliente = st.text_input(
                "Buscar cliente ou servico",
                placeholder="Digite nome, telefone ou servico...",
            )
        with f4:
            modo_visao = st.selectbox("Visualizacao", options=["Cards (Agenda)", "Tabela"])

    filtrados = []
    termo = busca_cliente.strip().lower()
    for a in agenda:
        if filtro_status != "Todos" and a["status"] != filtro_status:
            continue
        if filtro_barbeiro != "Todos" and a["barbeiro_nome"] != filtro_barbeiro:
            continue
        if termo:
            blob = (
                f"{a['cliente_nome']} {a['cliente_telefone']} "
                f"{a.get('servicos_resumo') or ''} #{a['id_agendamento']}"
            ).lower()
            if termo not in blob:
                continue
        filtrados.append(a)

    st.caption(f"Exibindo {len(filtrados)} de {len(agenda)} agendamento(s) via `VW_AGENDA_DO_DIA`.")

    if not filtrados:
        st.warning("Nenhum agendamento corresponde aos filtros selecionados.")
        return

    if modo_visao == "Tabela":
        df = pd.DataFrame(filtrados)[
            [
                "id_agendamento",
                "data_formatada",
                "hora_inicio",
                "hora_fim",
                "duracao_minutos",
                "cliente_nome",
                "barbeiro_nome",
                "servicos_resumo",
                "valor_previsto",
                "valor_pago",
                "forma_pagamento",
                "status",
            ]
        ]
        st.dataframe(
            df,
            width="stretch",
            hide_index=True,
            column_config={
                "id_agendamento": st.column_config.NumberColumn("ID", format="#%d"),
                "data_formatada": "Data",
                "hora_inicio": "Inicio",
                "hora_fim": "Fim",
                "duracao_minutos": st.column_config.NumberColumn("Min", format="%d m"),
                "cliente_nome": "Cliente",
                "barbeiro_nome": "Barbeiro",
                "servicos_resumo": "Servicos",
                "valor_previsto": st.column_config.NumberColumn("Previsto", format="R$ %.2f"),
                "valor_pago": st.column_config.NumberColumn("Pago", format="R$ %.2f"),
                "forma_pagamento": "Pagamento",
                "status": "Status",
            },
        )
        return

    for ag in filtrados:
        aberto = ag["status"] in ("AGENDADO", "EM_ANDAMENTO")
        with st.container(border=True):
            c_time, c_main, c_val, c_actions = st.columns([1.0, 2.5, 1.1, 1.8])
            with c_time:
                st.markdown(
                    f"<div class='os-time'>{ag['hora_inicio']} - {ag['hora_fim']}</div>"
                    f"<div class='os-date'>{ag['data_formatada']} · {ag['duracao_minutos']} min</div>"
                    f"<div class='os-date'>OS #{ag['id_agendamento']}</div>",
                    unsafe_allow_html=True,
                )
            with c_main:
                obs_html = (
                    f"<div class='os-meta'>Obs.: {ag['observacoes']}</div>"
                    if ag.get("observacoes")
                    else ""
                )
                st.markdown(
                    f"<div class='os-title'>{ag['cliente_nome']} "
                    f"<span class='status-badge status-{ag['status']}'>{ag['status']}</span></div>"
                    f"<div class='os-meta'>Tel.: {ag['cliente_telefone']} · Barbeiro: "
                    f"<strong>{ag['barbeiro_nome']}</strong></div>"
                    f"<div class='os-meta'>Servicos: {ag.get('servicos_resumo') or '-'}</div>"
                    f"{obs_html}",
                    unsafe_allow_html=True,
                )
            with c_val:
                pago_txt = (
                    f"<div class='os-meta'>Pago: <strong>{fmt_brl(ag['valor_pago'])}</strong> ({ag['forma_pagamento']})</div>"
                    if ag["valor_pago"] is not None
                    else "<div class='os-meta'>Aguardando quitacao</div>"
                )
                st.markdown(
                    f"<div class='os-price'>{fmt_brl(ag['valor_previsto'])}</div>"
                    f"{pago_txt}",
                    unsafe_allow_html=True,
                )
            with c_actions:
                r1a, r1b = st.columns(2)
                with r1a:
                    if st.button(
                        "Total (FNC)",
                        key=f"ag_tot_{ag['id_agendamento']}",
                        width="stretch",
                    ):
                        try:
                            tot = actions["calcular_total"](int(ag["id_agendamento"]))
                            set_console(
                                "ok",
                                f"FNC_CALCULAR_TOTAL_AGENDAMENTO({ag['id_agendamento']}) retornou {fmt_brl(tot)} (soma historica de TB_ITEM_AGENDAMENTO).",
                                "FUNCTION OK",
                            )
                            st.rerun()
                        except BarbeariaBusinessError as exc:
                            handle_business_error(exc)
                            st.rerun()
                with r1b:
                    if ag["status"] == "AGENDADO":
                        if st.button(
                            "Iniciar",
                            key=f"ag_ini_{ag['id_agendamento']}",
                            width="stretch",
                        ):
                            try:
                                actions["iniciar_atendimento"](int(ag["id_agendamento"]))
                                set_console(
                                    "ok",
                                    f"Agendamento #{ag['id_agendamento']} iniciado (EM_ANDAMENTO) via PKG_BARBEARIA.PRC_INICIAR_ATENDIMENTO.",
                                    "COMMIT",
                                )
                                st.rerun()
                            except BarbeariaBusinessError as exc:
                                handle_business_error(exc)
                                st.rerun()

                if aberto:
                    r2a, r2b = st.columns(2)
                    with r2a:
                        if st.button(
                            "Concluir",
                            key=f"ag_con_{ag['id_agendamento']}",
                            type="primary",
                            width="stretch",
                        ):
                            dialog_concluir_atendimento(ag, actions)
                    with r2b:
                        if st.button(
                            "Cancelar",
                            key=f"ag_can_{ag['id_agendamento']}",
                            width="stretch",
                        ):
                            dialog_cancelar_atendimento(ag, actions)


def render_novo_agendamento(data: dict[str, Any], actions: dict[str, Any]) -> None:
    clientes = data["clientes"]
    barbeiros = data["barbeiros"]
    servicos = data["servicos"]
    agenda = data["agenda"]

    if not clientes or not barbeiros or not servicos:
        st.warning("Cadastre clientes, barbeiros e servicos antes de criar agendamentos.")
        return

    col_form, col_summary = st.columns([1.65, 1.0], gap="large")

    with col_form:
        with st.container(border=True):
            st.subheader("1. Cliente, Profissional e Horario")
            c1, c2 = st.columns(2)
            with c1:
                cli_labels = {
                    f"{c['nome']} ({c['telefone']})": c for c in clientes
                }
                sel_cli_lbl = st.selectbox("Cliente", options=list(cli_labels.keys()))
                sel_cli = cli_labels[sel_cli_lbl]
            with c2:
                barb_labels = {
                    f"{b['nome']} ({b['percentual_comissao']:.0f}%)"
                    + (" [INATIVO]" if b["ativo"] == "N" else ""): b
                    for b in barbeiros
                }
                sel_barb_lbl = st.selectbox("Barbeiro", options=list(barb_labels.keys()))
                sel_barb = barb_labels[sel_barb_lbl]

            d1, d2 = st.columns(2)
            with d1:
                data_ag = st.date_input("Data do Atendimento", value=date(2026, 12, 7))
            with d2:
                hora_ag = st.time_input("Horario de Inicio", value=time(14, 0), step=900)

            obs = st.text_input(
                "Observacoes da Ordem de Servico",
                placeholder="Ex.: Degrade navalhado, preferencia por maquina 1 nas laterais",
                max_chars=255,
            )

        with st.container(border=True):
            st.subheader("2. Servicos do Catalogo (SYS.ODCINUMBERLIST)")
            st.caption("Selecione um ou mais servicos. O preco e congelado no ato do agendamento.")
            categorias: dict[str, list[dict[str, Any]]] = {}
            for s in servicos:
                categorias.setdefault(s["categoria"], []).append(s)

            selecionados: list[dict[str, Any]] = []
            for cat, items in categorias.items():
                st.markdown(f"**{cat}**")
                cols = st.columns(2)
                for idx, srv in enumerate(items):
                    with cols[idx % 2]:
                        inativo_tag = " [INATIVO]" if srv["ativo"] == "N" else ""
                        label = (
                            f"{srv['nome']}{inativo_tag} · "
                            f"{fmt_brl(srv['preco'])} · {srv['duracao_minutos']}m"
                        )
                        checked = st.checkbox(
                            label,
                            key=f"novo_srv_{srv['id_servico']}",
                        )
                        if checked:
                            selecionados.append(srv)

    inicio_dt = datetime.combine(data_ag, hora_ag)
    total_min = sum(int(s["duracao_minutos"]) for s in selecionados)
    total_valor = sum(float(s["preco"]) for s in selecionados)
    fim_dt = inicio_dt + timedelta(minutes=total_min)

    with col_summary:
        with st.container(border=True):
            st.subheader("Resumo da Reserva")
            st.markdown(f"**Cliente:** {sel_cli['nome']}")
            st.markdown(f"**Barbeiro:** {sel_barb['nome']}")
            st.markdown(
                f"**Inicio:** {inicio_dt.strftime('%d/%m/%Y %H:%M')}  \n"
                f"**Termino previsto:** {fim_dt.strftime('%d/%m/%Y %H:%M') if total_min else '-'}"
            )
            st.markdown(f"**Duracao total:** {total_min} min")
            if selecionados:
                for s in selecionados:
                    st.markdown(f"- {s['nome']} ({fmt_brl(s['preco'])})")
            else:
                st.caption("Nenhum servico selecionado.")
            st.metric("Valor Previsto", fmt_brl(total_valor))

            if st.button("Confirmar Agendamento (COMMIT)", type="primary", width="stretch"):
                try:
                    res = actions["criar_agendamento"](
                        int(sel_cli["id_cliente"]),
                        int(sel_barb["id_barbeiro"]),
                        inicio_dt,
                        [int(s["id_servico"]) for s in selecionados],
                        obs,
                    )
                    set_console(
                        "ok",
                        f"Agendamento #{res['id_agendamento']} criado via PRC_CRIAR_AGENDAMENTO e confirmado (COMMIT). "
                        f"Total (FNC): {fmt_brl(res['total'])}.",
                        f"ID={res['id_agendamento']}",
                    )
                    st.rerun()
                except BarbeariaBusinessError as exc:
                    handle_business_error(exc)
                    st.rerun()

        with st.container(border=True):
            st.markdown("**Testes de Regras PL/SQL**")
            st.caption(
                "Dispara excecoes controladas no Oracle (`RAISE_APPLICATION_ERROR`) e registra no log autonomo."
            )
            if st.button("Simular Conflito de Horario (-20001)", width="stretch"):
                ocupado = next(
                    (
                        a
                        for a in agenda
                        if a["id_barbeiro"] == sel_barb["id_barbeiro"]
                        and a["status"] != "CANCELADO"
                    ),
                    None,
                )
                if not ocupado:
                    set_console(
                        "err",
                        "Nenhum agendamento ativo encontrado para este barbeiro simular colisao.",
                        "AVISO",
                    )
                    st.rerun()
                else:
                    dt_col = datetime.strptime(
                        f"{ocupado['data_formatada']} {ocupado['hora_inicio']}",
                        "%d/%m/%Y %H:%M",
                    )
                    first_srv = next((s for s in servicos if s["ativo"] == "S"), servicos[0])
                    try:
                        actions["criar_agendamento"](
                            int(sel_cli["id_cliente"]),
                            int(sel_barb["id_barbeiro"]),
                            dt_col,
                            [int(first_srv["id_servico"])],
                            "Teste de colisao de horario",
                        )
                    except BarbeariaBusinessError as exc:
                        handle_business_error(exc)
                        st.rerun()

            if st.button("Testar Colecao Vazia (-20006)", width="stretch"):
                try:
                    actions["criar_agendamento"](
                        int(sel_cli["id_cliente"]),
                        int(sel_barb["id_barbeiro"]),
                        inicio_dt,
                        [],
                        "Teste de colecao vazia",
                    )
                except BarbeariaBusinessError as exc:
                    handle_business_error(exc)
                    st.rerun()


def render_caixa_comissoes(data: dict[str, Any], actions: dict[str, Any]) -> None:
    barbeiros = data["barbeiros"]
    faturamento = data["faturamento"]

    with st.container(border=True):
        st.subheader("Calculadora Oficial de Comissao (FNC_CALCULAR_COMISSAO_BARBEIRO)")
        st.caption(
            "Executa a function no Oracle com cursor explicito sobre pagamentos concluidos no mes/ano."
        )
        c1, c2, c3, c4 = st.columns([2.0, 1.0, 1.0, 1.2])
        with c1:
            b_map = {
                f"{b['nome']} ({b['percentual_comissao']:.0f}%)": b for b in barbeiros
            }
            sel_b_lbl = st.selectbox("Barbeiro", options=list(b_map.keys()), key="com_b")
            sel_b = b_map[sel_b_lbl]
        with c2:
            mes = st.number_input("Mes (1..12)", min_value=1, max_value=15, value=11)
        with c3:
            ano = st.number_input("Ano", min_value=2000, max_value=2100, value=2026)
        with c4:
            st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
            calcular_clicado = st.button("Calcular no Oracle", type="primary", width="stretch")

        if calcular_clicado:
            try:
                com = actions["calcular_comissao"](
                    int(sel_b["id_barbeiro"]), int(mes), int(ano)
                )
                set_console(
                    "ok",
                    f"FNC_CALCULAR_COMISSAO_BARBEIRO({sel_b['id_barbeiro']}, {int(mes)}, {int(ano)}) = {fmt_brl(com)}",
                    "FUNCTION OK",
                )
                st.success(
                    f"Comissao de **{sel_b['nome']}** em **{int(mes):02d}/{int(ano)}**: **{fmt_brl(com)}**"
                )
            except BarbeariaBusinessError as exc:
                handle_business_error(exc)
                st.error(f"{exc.ora_code}: {exc.message}")

    with st.container(border=True):
        st.subheader("Faturamento Mensal por Barbeiro (VW_FATURAMENTO_MENSAL_BARBEIRO)")
        st.caption("View com LEFT OUTER JOIN preservando barbeiros mesmo sem movimento no periodo.")
        df_fat = pd.DataFrame(faturamento)
        if not df_fat.empty:
            st.dataframe(
                df_fat,
                width="stretch",
                hide_index=True,
                column_config={
                    "id_barbeiro": st.column_config.NumberColumn("ID", format="#%d"),
                    "barbeiro_nome": "Barbeiro",
                    "ativo": "Ativo",
                    "percentual_comissao": st.column_config.NumberColumn("% Comissao", format="%.1f%%"),
                    "competencia_mes": "Competencia",
                    "qtd_atendimentos_pagos": "Qtd Pagos",
                    "total_bruto": st.column_config.NumberColumn("Bruto", format="R$ %.2f"),
                    "total_descontos": st.column_config.NumberColumn("Descontos", format="R$ %.2f"),
                    "total_liquido": st.column_config.NumberColumn("Liquido", format="R$ %.2f"),
                    "comissao_calculada": st.column_config.NumberColumn("Comissao", format="R$ %.2f"),
                },
            )


def render_clientes_catalogo(data: dict[str, Any], actions: dict[str, Any]) -> None:
    tab_cli, tab_srv, tab_barb = st.tabs(["Clientes (TB_CLIENTE)", "Servicos (TB_SERVICO)", "Equipe de Barbeiros"])

    with tab_cli:
        col_cad, col_list = st.columns([1.0, 1.5], gap="large")
        with col_cad:
            with st.container(border=True):
                st.subheader("Novo Cliente")
                st.caption("Validacao de restricoes UNIQUE em telefone, e-mail e CPF no Oracle.")
                with st.form("form_novo_cliente", clear_on_submit=True):
                    nome = st.text_input("Nome Completo *", placeholder="Ex.: Lucas Andrade")
                    telefone = st.text_input("Telefone / WhatsApp *", placeholder="16991234567")
                    email = st.text_input("E-mail", placeholder="lucas@exemplo.com")
                    cpf = st.text_input("CPF", placeholder="000.000.000-00")
                    submitted = st.form_submit_button("Cadastrar Cliente", type="primary", width="stretch")
                if submitted:
                    try:
                        cid = actions["cadastrar_cliente"](nome, telefone, email, cpf)
                        set_console(
                            "ok",
                            f"Cliente '{nome.strip()}' cadastrado em TB_CLIENTE (ID={cid}).",
                            f"CLIENTE #{cid}",
                        )
                        st.rerun()
                    except BarbeariaBusinessError as exc:
                        handle_business_error(exc)
                        st.error(f"{exc.ora_code}: {exc.message}")

        with col_list:
            with st.container(border=True):
                st.subheader(f"Base de Clientes ({len(data['clientes'])})")
                df_cli = pd.DataFrame(data["clientes"])
                st.dataframe(
                    df_cli,
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "id_cliente": st.column_config.NumberColumn("ID", format="#%d"),
                        "nome": "Nome",
                        "telefone": "Telefone",
                        "email": "E-mail",
                        "cpf": "CPF",
                    },
                )

    with tab_srv:
        with st.container(border=True):
            st.subheader("Catalogo de Servicos")
            df_srv = pd.DataFrame(data["servicos"])
            st.dataframe(
                df_srv,
                width="stretch",
                hide_index=True,
                column_config={
                    "id_servico": st.column_config.NumberColumn("ID", format="#%d"),
                    "categoria": "Categoria",
                    "nome": "Servico",
                    "preco": st.column_config.NumberColumn("Preco Base", format="R$ %.2f"),
                    "duracao_minutos": st.column_config.NumberColumn("Duracao", format="%d min"),
                    "ativo": "Ativo",
                },
            )

    with tab_barb:
        with st.container(border=True):
            st.subheader("Profissionais & Comissionamento")
            df_b = pd.DataFrame(data["barbeiros"])
            st.dataframe(
                df_b,
                width="stretch",
                hide_index=True,
                column_config={
                    "id_barbeiro": st.column_config.NumberColumn("ID", format="#%d"),
                    "nome": "Barbeiro",
                    "telefone": "Telefone",
                    "percentual_comissao": st.column_config.NumberColumn("Comissao", format="%.1f%%"),
                    "ativo": "Ativo",
                },
            )


def render_consultas_auditoria(data: dict[str, Any], actions: dict[str, Any]) -> None:
    tab_sql, tab_log = st.tabs(["Consultas Analiticas (SQL)", "Trilha de Auditoria & Erros (Triggers)"])

    with tab_sql:
        with st.container(border=True):
            q_keys = list(ANALYTICAL_QUERIES.keys())
            q_labels = {k: ANALYTICAL_QUERIES[k]["titulo"] for k in q_keys}
            sel_q = st.selectbox(
                "Selecione a consulta SQL (03_consultas_views.sql)",
                options=q_keys,
                format_func=lambda k: q_labels[k],
                index=q_keys.index(st.session_state.selected_query),
            )
            st.session_state.selected_query = sel_q

            try:
                res = actions["executar_consulta"](sel_q)
                st.caption(f"Tecnica SQL: **{res['tecnica']}** · {len(res['rows'])} registro(s)")
                df_q = pd.DataFrame(res["rows"])
                if not df_q.empty:
                    st.dataframe(df_q, width="stretch", hide_index=True)
                    csv = df_q.to_csv(index=False).encode("utf-8")
                    st.download_button(
                        "Exportar Resultado CSV",
                        data=csv,
                        file_name=f"{sel_q}.csv",
                        mime="text/csv",
                    )
                else:
                    st.info("A consulta nao retornou linhas para os dados atuais.")
                with st.expander("Ver SQL executado no Oracle"):
                    st.code(res["sql"], language="sql")
            except BarbeariaBusinessError as exc:
                handle_business_error(exc)
                st.error(f"{exc.ora_code}: {exc.message}")

    with tab_log:
        with st.container(border=True):
            st.subheader("TB_LOG_AUDITORIA (Triggers DML + Log Autonomo)")
            st.caption(
                "Registros gravados automaticamente por TRG_AUDITORIA_AGENDAMENTO, "
                "TRG_AUDITORIA_PAGAMENTO e PKG_BARBEARIA.PRC_REGISTRAR_ERRO_LOG."
            )
            logs = data["logs"]
            if not logs:
                st.info(
                    "Nenhum evento de auditoria registrado ainda. Crie, inicie, conclua, "
                    "cancele um agendamento ou dispare uma validacao PL/SQL para ver os registros."
                )
            else:
                df_logs = pd.DataFrame(logs)
                st.dataframe(
                    df_logs,
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "id_log": st.column_config.NumberColumn("ID Log", format="#%d"),
                        "tabela": "Tabela / Origem",
                        "operacao": "Operacao",
                        "usuario_oracle": "Usuario Oracle",
                        "data_hora": "Data / Hora",
                        "detalhes": "Detalhes",
                    },
                )


# ------------------------------------------------------------------------------
# APLICACAO PRINCIPAL
# ------------------------------------------------------------------------------


def main() -> None:
    init_state()
    health = check_oracle_health()

    with st.sidebar:
        st.markdown(
            """
            <div class="brand-box">
              <div class="brand-badge">B2</div>
              <div>
                <div class="brand-title">Barbearia ARQDBA2</div>
                <div class="brand-sub">Gestao, Agenda &amp; PL/SQL</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        pagina = st.radio(
            "Navegacao",
            options=[
                "Painel do Dia",
                "Agenda & Atendimentos",
                "Novo Agendamento",
                "Caixa & Comissoes",
                "Clientes & Catalogo",
                "Consultas SQL & Auditoria",
            ],
            label_visibility="collapsed",
        )

        st.divider()
        st.markdown("**Conexao Oracle Database**")
        if health["ok"]:
            st.success(
                f"Conectado: Oracle {health['oracle_version']}  \n"
                f"Schema: `{health['schema']}` ({health['valid_objects']} obj VALID)"
            )
            st.session_state.use_demo_mode = False
        else:
            st.warning(f"Oracle indisponivel: {health['error']}")
            demo_toggle = st.toggle(
                "Usar Modo Demo Local",
                value=st.session_state.use_demo_mode,
                help="Simula localmente os dados de 02_dados.sql e as regras de 04_plsql.sql enquanto o Oracle nao estiver conectado.",
            )
            st.session_state.use_demo_mode = demo_toggle
            if demo_toggle:
                if st.button("Resetar Massa Demo", width="stretch"):
                    st.session_state.demo_store.reset()
                    set_console("ok", "Massa inicial do Modo Demo restaurada.", "DEMO RESET")
                    st.rerun()

        if st.button("Atualizar Dados", width="stretch"):
            st.rerun()

    demo_mode = is_demo_active(health)
    if not health["ok"] and not demo_mode:
        st.markdown(
            """
            <div class="page-header">
              <div>
                <h1 class="page-title">Barbearia ARQDBA2 — Configuracao do Banco Oracle</h1>
                <div class="page-subtitle">Conecte o Oracle Database via python-oracledb (Thin Mode) ou ative o Modo Demo na barra lateral.</div>
              </div>
              <span class="source-pill err">ORACLE OFFLINE</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.error(
            f"Nao foi possivel conectar ao Oracle: {health['error']}\n\n"
            "1. Copie `app/.env.example` para `app/.env` e preencha `ORACLE_USER`, `ORACLE_PASSWORD` e `ORACLE_DSN`.\n"
            "2. Execute `python3 app/setup_db.py --testes` para criar tabelas, views e rotinas PL/SQL.\n"
            "3. Caso queira visualizar a interface sem banco ativo, ative **Usar Modo Demo Local** no menu lateral."
        )
        return

    actions = get_backend_actions(demo_mode)
    try:
        data = actions["fetch_dashboard"]()
    except Exception as exc:
        st.error(f"Erro ao carregar dados do painel: {exc}")
        return

    subtitles = {
        "Painel do Dia": "Resumo operacional, atendimentos na cadeira e desempenho da equipe.",
        "Agenda & Atendimentos": "Ordens de servico via VW_AGENDA_DO_DIA com acoes PL/SQL em tempo real.",
        "Novo Agendamento": "Reserva de horario com bloqueio SELECT ... FOR UPDATE e validacao de conflitos.",
        "Caixa & Comissoes": "Consolidacao mensal via VW_FATURAMENTO_MENSAL_BARBEIRO e FNC_CALCULAR_COMISSAO_BARBEIRO.",
        "Clientes & Catalogo": "Cadastro de clientes (TB_CLIENTE), servicos por categoria e barbeiros.",
        "Consultas SQL & Auditoria": "Execucao das consultas analiticas e auditoria automatica por triggers DML.",
    }
    if health["ok"]:
        pill_cls = "ok"
        pill_txt = f"ORACLE {health['oracle_version']} · {health['schema']}"
    else:
        pill_cls = "demo"
        pill_txt = "MODO DEMO LOCAL (SIMULACAO)"

    st.markdown(
        f"""
        <div class="page-header">
          <div>
            <h1 class="page-title">{pagina}</h1>
            <div class="page-subtitle">{subtitles[pagina]}</div>
          </div>
          <span class="source-pill {pill_cls}">{pill_txt}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c_state = st.session_state.console
    c_cls = "ok" if c_state["kind"] == "ok" else ("err" if c_state["kind"] == "err" else "")
    st.markdown(
        f"""
        <div class="console-box {c_cls}">
          <div><strong>Console Oracle / PL/SQL:</strong> {c_state['msg']}</div>
          <span class="console-code">{c_state['code']}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if pagina == "Painel do Dia":
        render_painel_do_dia(data, actions)
    elif pagina == "Agenda & Atendimentos":
        render_agenda(data, actions)
    elif pagina == "Novo Agendamento":
        render_novo_agendamento(data, actions)
    elif pagina == "Caixa & Comissoes":
        render_caixa_comissoes(data, actions)
    elif pagina == "Clientes & Catalogo":
        render_clientes_catalogo(data, actions)
    elif pagina == "Consultas SQL & Auditoria":
        render_consultas_auditoria(data, actions)


if __name__ == "__main__":
    main()

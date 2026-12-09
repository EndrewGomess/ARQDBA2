"""Interface HostBarber em Streamlit integrada ao Oracle Database & PL/SQL.

Segue integralmente o modelo visual e operacional do prototipo HostBarber:
- Cabecalho escuro (#141518) com identidade HostBarber e navegacao limpa
- Vitrine clara (#FFFFFF) com destaques em teal (#0099AD)
- Hero da unidade unica, cards da equipe com fotos, sessoes pendentes com imagens
- Calendario mensal interativo para dias posteriores e agendamento rapido
- Escopo completo: Reserva, Ciclo de OS, Caixa & Comissoes, Clientes/Barbeiros/Servicos e Relatorios
"""

from __future__ import annotations

import calendar
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

APP_DIR = Path(__file__).resolve().parent
IMG_DIR = APP_DIR / "static" / "img"
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from barbearia_service import (  # noqa: E402
    ANALYTICAL_QUERIES,
    BarbeariaBusinessError,
    DemoBarbeariaStore,
    check_oracle_health,
    fetch_dashboard_oracle,
    oracle_atualizar_barbeiro,
    oracle_atualizar_cliente,
    oracle_atualizar_servico,
    oracle_cadastrar_barbeiro,
    oracle_cadastrar_cliente,
    oracle_cadastrar_servico,
    oracle_calcular_comissao_barbeiro,
    oracle_calcular_total_agendamento,
    oracle_cancelar_atendimento,
    oracle_concluir_atendimento,
    oracle_criar_agendamento,
    oracle_executar_consulta,
    oracle_iniciar_atendimento,
)


st.set_page_config(
    page_title="HostBarber — Gestao & Agendamento de Barbearia",
    layout="wide",
    initial_sidebar_state="collapsed",
)

BARBER_IMAGES = [
    ("barber_fade_cut.jpg", "Cortes Degrade & Tesoura", "5.0", 142),
    ("barber_beard_trim.jpg", "Barba Terapia & Navalha", "5.0", 98),
    ("barber_portrait_marcos.jpg", "Visagismo & Hidratacao", "4.9", 116),
    ("barber_portrait_pedro.jpg", "Cortes Classicos", "4.8", 64),
]

SERVICE_IMAGES = {
    "Corte tradicional": "barber_classic_cut.jpg",
    "Corte degrade": "barber_fade_cut.jpg",
    "Barba completa": "barber_beard_trim.jpg",
    "Sobrancelha": "barber_grooming_care.jpg",
    "Hidratacao": "barber_grooming_care.jpg",
    "Acabamento": "barber_tools_heritage.jpg",
    "Coloracao descontinuada": "barber_shop_interior.jpg",
}

MONTH_NAMES = [
    "Janeiro", "Fevereiro", "Marco", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
]
QUICK_SLOTS = ["09:00", "10:00", "11:00", "14:00", "15:00", "16:00", "17:00", "18:00"]

REPORT_TITLES = {
    "q1_faturamento_pagamento": "1. Faturamento por Barbeiro e Pagamento",
    "q2_desempenho_servicos": "2. Desempenho dos Servicos",
    "q3_clientes_acima_media": "3. Clientes Acima da Media",
    "q4_clientes_sem_agenda_futura": "4. Clientes Sem Agenda Aberta",
    "q5_receita_realizada_vs_cancelada": "5. Receita Realizada vs Cancelada",
}

HOSTBARBER_CSS = """
<style>
  .block-container {
    padding-top: 1rem;
    padding-bottom: 2.5rem;
    max-width: 1280px;
  }
  .hb-header {
    background: #141518;
    color: #FFFFFF;
    border-radius: 12px;
    padding: 16px 22px;
    margin-bottom: 14px;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
  }
  .hb-brand {
    display: flex;
    align-items: baseline;
    gap: 10px;
  }
  .hb-logo {
    font-size: 24px;
    font-weight: 800;
    letter-spacing: -0.5px;
    color: #FFFFFF;
  }
  .hb-dot { color: #0099AD; }
  .hb-sub {
    font-size: 11px;
    font-weight: 700;
    color: #9CA3AF;
    text-transform: uppercase;
    letter-spacing: 0.9px;
  }
  .hb-pill {
    font-size: 12px;
    font-weight: 600;
    padding: 5px 12px;
    border-radius: 999px;
    background: #1E2025;
    border: 1px solid #323640;
    color: #E5E7EB;
  }
  .hb-pill.ok { border-color: #16A34A; color: #86EFAC; }
  .hb-pill.demo { border-color: #D97706; color: #FDE68A; }
  .hb-eyebrow {
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    color: #0099AD;
    margin-bottom: 4px;
  }
  .hb-hero-title {
    font-size: 26px;
    font-weight: 800;
    color: #16181D;
    line-height: 1.2;
    margin: 0 0 8px 0;
  }
  .hb-hero-desc {
    font-size: 14px;
    color: #4B5563;
    margin-bottom: 12px;
  }
  .status-badge {
    display: inline-block;
    padding: 3px 9px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 700;
  }
  .status-AGENDADO { background: #DBEAFE; color: #2563EB; }
  .status-EM_ANDAMENTO { background: #FEF3C7; color: #D97706; }
  .status-CONCLUIDO { background: #DCFCE7; color: #16A34A; }
  .status-CANCELADO { background: #FEE2E2; color: #DC2626; }
  [data-testid="stMetric"] {
    background-color: #F7F8FA;
    border: 1px solid #E5E7EB;
    border-radius: 10px;
    padding: 12px 14px;
  }
  [data-testid="stMetricLabel"] {
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.35px;
    color: #6B7280;
  }
  [data-testid="stMetricValue"] {
    color: #0099AD;
    font-weight: 800;
    font-size: 1.45rem;
  }
</style>
"""
st.markdown(HOSTBARBER_CSS, unsafe_allow_html=True)


def fmt_brl(value: Any) -> str:
    if value is None:
        return "-"
    num = float(value)
    return "R$ " + f"{num:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def get_service_img(service_name: str, category: str) -> str:
    fname = SERVICE_IMAGES.get(service_name)
    if not fname:
        if category == "Barba":
            fname = "barber_beard_trim.jpg"
        elif category == "Cuidados":
            fname = "barber_grooming_care.jpg"
        else:
            fname = "barber_classic_cut.jpg"
    return str(IMG_DIR / fname)


def get_session_img(ag: dict[str, Any]) -> str:
    resumo = (ag.get("servicos_resumo") or "").lower()
    if "barba" in resumo:
        fname = "barber_beard_trim.jpg"
    elif "degrade" in resumo:
        fname = "barber_fade_cut.jpg"
    elif "hidratacao" in resumo or "sobrancelha" in resumo:
        fname = "barber_grooming_care.jpg"
    elif "acabamento" in resumo:
        fname = "barber_tools_heritage.jpg"
    elif "corte tradicional" in resumo:
        fname = "barber_classic_cut.jpg"
    else:
        idx = max(0, int(ag.get("id_barbeiro") or 1) - 1)
        fname = BARBER_IMAGES[idx % len(BARBER_IMAGES)][0]
    return str(IMG_DIR / fname)


def init_state() -> None:
    if "demo_store" not in st.session_state:
        st.session_state.demo_store = DemoBarbeariaStore()
    if "use_demo_mode" not in st.session_state:
        st.session_state.use_demo_mode = True
    if "toast" not in st.session_state:
        st.session_state.toast = None
    if "nav_page" not in st.session_state:
        st.session_state.nav_page = "Barbearia & Servicos"
    if "cal_year" not in st.session_state:
        st.session_state.cal_year = 2026
    if "cal_month" not in st.session_state:
        st.session_state.cal_month = 12
    if "selected_day" not in st.session_state:
        st.session_state.selected_day = date(2026, 12, 8)
    if "filter_barber_id" not in st.session_state:
        st.session_state.filter_barber_id = None


def set_toast(ok: bool, msg: str) -> None:
    st.session_state.toast = {"ok": ok, "msg": msg}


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
            "atualizar_cliente": store.atualizar_cliente,
            "cadastrar_barbeiro": store.cadastrar_barbeiro,
            "atualizar_barbeiro": store.atualizar_barbeiro,
            "cadastrar_servico": store.cadastrar_servico,
            "atualizar_servico": store.atualizar_servico,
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
        "atualizar_cliente": oracle_atualizar_cliente,
        "cadastrar_barbeiro": oracle_cadastrar_barbeiro,
        "atualizar_barbeiro": oracle_atualizar_barbeiro,
        "cadastrar_servico": oracle_cadastrar_servico,
        "atualizar_servico": oracle_atualizar_servico,
        "executar_consulta": oracle_executar_consulta,
    }


def style_plotly_fig(fig: go.Figure, height: int = 290) -> go.Figure:
    fig.update_layout(
        height=height,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(color="#16181D", size=12),
        margin=dict(l=16, r=16, t=34, b=16),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    fig.update_xaxes(showgrid=False, linecolor="#E5E7EB", automargin=True)
    fig.update_yaxes(gridcolor="#F1F5F9", zerolinecolor="#E5E7EB", automargin=True)
    return fig


# ------------------------------------------------------------------------------
# DIALOGS DE OPERACAO HOSTBARBER
# ------------------------------------------------------------------------------


@st.dialog("Reservar Horario — HostBarber", width="medium")
def dialog_reservar(
    data: dict[str, Any],
    actions: dict[str, Any],
    default_barber_id: int | None = None,
    default_service_id: int | None = None,
    default_dt: datetime | None = None,
) -> None:
    clientes = data["clientes"]
    barbeiros = data["barbeiros"]
    servicos = data["servicos"]
    agenda = data["agenda"]

    c1, c2 = st.columns(2)
    with c1:
        cli_map = {f"{c['nome']} ({c['telefone']})": c for c in clientes}
        sel_cli = cli_map[st.selectbox("Cliente", options=list(cli_map.keys()))]
    with c2:
        barb_opts = list(barbeiros)
        b_labels = [
            f"{b['nome']}" + (" (Indisponivel)" if b["ativo"] == "N" else "")
            for b in barb_opts
        ]
        default_b_idx = 0
        if default_barber_id is not None:
            for idx, b in enumerate(barb_opts):
                if b["id_barbeiro"] == default_barber_id:
                    default_b_idx = idx
                    break
        sel_b_idx = st.selectbox(
            "Barbeiro", options=range(len(barb_opts)), format_func=lambda i: b_labels[i], index=default_b_idx
        )
        sel_barb = barb_opts[sel_b_idx]

    dt_init = default_dt or datetime.combine(st.session_state.selected_day, time(14, 0))
    d1, d2 = st.columns(2)
    with d1:
        dt_date = st.date_input("Data", value=dt_init.date())
    with d2:
        dt_time = st.time_input("Horario de Inicio", value=dt_init.time(), step=900)

    ocupados = [
        a
        for a in agenda
        if a["id_barbeiro"] == sel_barb["id_barbeiro"] and a["status"] != "CANCELADO"
    ]
    if ocupados:
        resumo_ocup = ", ".join(
            f"{a['data_formatada']} {a['hora_inicio']}-{a['hora_fim']}" for a in ocupados[:5]
        )
        st.caption(f"Horarios ja ocupados para {sel_barb['nome']}: {resumo_ocup}")

    st.markdown("**Servicos**")
    selected_srvs = []
    cols = st.columns(2)
    for idx, s in enumerate(servicos):
        with cols[idx % 2]:
            tag = " (Indisponivel)" if s["ativo"] == "N" else ""
            chk = st.checkbox(
                f"{s['nome']}{tag} · {fmt_brl(s['preco'])} · {s['duracao_minutos']}m",
                value=(s["id_servico"] == default_service_id),
                key=f"dlg_srv_{s['id_servico']}",
            )
            if chk:
                selected_srvs.append(s)

    obs = st.text_input("Observacoes", placeholder="Ex.: Preferencia por navalha", max_chars=255)
    total_min = sum(int(s["duracao_minutos"]) for s in selected_srvs)
    total_val = sum(float(s["preco"]) for s in selected_srvs)
    st.info(f"Duracao estimada: **{total_min} min** · Valor total previsto: **{fmt_brl(total_val)}**")

    b_cancel, b_ok = st.columns(2)
    with b_cancel:
        if st.button("Cancelar", width="stretch"):
            st.rerun()
    with b_ok:
        if st.button("Confirmar Reserva", type="primary", width="stretch"):
            inicio_dt = datetime.combine(dt_date, dt_time)
            try:
                res = actions["criar_agendamento"](
                    int(sel_cli["id_cliente"]),
                    int(sel_barb["id_barbeiro"]),
                    inicio_dt,
                    [int(s["id_servico"]) for s in selected_srvs],
                    obs,
                )
                st.session_state.selected_day = dt_date
                st.session_state.cal_year = dt_date.year
                st.session_state.cal_month = dt_date.month
                set_toast(
                    True,
                    f"Reserva #{res['id_agendamento']} confirmada para {dt_date.strftime('%d/%m/%Y')} as {dt_time.strftime('%H:%M')}! Total: {fmt_brl(res['total'])}.",
                )
                st.rerun()
            except BarbeariaBusinessError as exc:
                st.error(exc.message)


@st.dialog("Finalizar Atendimento", width="medium")
def dialog_concluir(ag: dict[str, Any], actions: dict[str, Any]) -> None:
    st.markdown(f"**Atendimento #{ag['id_agendamento']}** — {ag['cliente_nome']} com **{ag['barbeiro_nome']}**")
    st.caption(f"{ag['data_formatada']} {ag['hora_inicio']} - {ag['hora_fim']} · {ag.get('servicos_resumo') or '-'}")
    bruto = float(ag.get("valor_previsto") or 0.0)
    st.info(f"Total dos servicos: **{fmt_brl(bruto)}**")

    c1, c2 = st.columns(2)
    with c1:
        desconto = st.number_input(
            "Desconto (R$)",
            min_value=0.0,
            max_value=max(0.0, round(bruto - 0.01, 2)),
            value=0.0,
            step=1.0,
            format="%.2f",
        )
    with c2:
        forma = st.selectbox("Forma de Pagamento", options=["PIX", "DINHEIRO", "CARTAO_DEBITO", "CARTAO_CREDITO"])

    st.metric("Valor a Receber", fmt_brl(round(bruto - float(desconto), 2)))

    b1, b2 = st.columns(2)
    with b1:
        if st.button("Voltar", width="stretch"):
            st.rerun()
    with b2:
        if st.button("Confirmar Pagamento", type="primary", width="stretch"):
            try:
                pago = actions["concluir_atendimento"](int(ag["id_agendamento"]), float(desconto), forma)
                set_toast(True, f"Atendimento #{ag['id_agendamento']} finalizado! Pagamento: {fmt_brl(pago)} ({forma}).")
                st.rerun()
            except BarbeariaBusinessError as exc:
                st.error(exc.message)


@st.dialog("Cancelar Atendimento", width="small")
def dialog_cancelar(ag: dict[str, Any], actions: dict[str, Any]) -> None:
    st.markdown(f"Cancelar atendimento **#{ag['id_agendamento']}** de **{ag['cliente_nome']}**?")
    motivo = st.text_input("Motivo (opcional)", value="Solicitado pelo cliente", max_chars=180)
    b1, b2 = st.columns(2)
    with b1:
        if st.button("Voltar", width="stretch"):
            st.rerun()
    with b2:
        if st.button("Confirmar Cancelamento", type="primary", width="stretch"):
            try:
                actions["cancelar_atendimento"](int(ag["id_agendamento"]), motivo)
                set_toast(True, f"Atendimento #{ag['id_agendamento']} cancelado.")
                st.rerun()
            except BarbeariaBusinessError as exc:
                st.error(exc.message)


# ------------------------------------------------------------------------------
# SECOES DO HOSTBARBER
# ------------------------------------------------------------------------------


def render_pending_section(
    pendentes: list[dict[str, Any]], actions: dict[str, Any], key_prefix: str, limit: int | None = None
) -> None:
    items = pendentes[:limit] if limit else pendentes
    if not items:
        st.info("Nenhuma sessao pendente no momento.")
        return

    cols = st.columns(3)
    for idx, ag in enumerate(items):
        with cols[idx % 3]:
            with st.container(border=True):
                st.image(get_session_img(ag), width="stretch")
                st.markdown(
                    f"**#{ag['id_agendamento']} · {ag['cliente_nome']}**  \n"
                    f"<span class='status-badge status-{ag['status']}'>{ag['status']}</span> "
                    f"&nbsp; {ag['data_formatada']} · {ag['hora_inicio']} - {ag['hora_fim']}",
                    unsafe_allow_html=True,
                )
                st.caption(f"Barbeiro: {ag['barbeiro_nome']} · {ag.get('servicos_resumo') or '-'} · {fmt_brl(ag['valor_previsto'])}")
                b1, b2, b3 = st.columns(3)
                with b1:
                    if ag["status"] == "AGENDADO":
                        if st.button("Iniciar", key=f"{key_prefix}_ini_{ag['id_agendamento']}", width="stretch"):
                            try:
                                actions["iniciar_atendimento"](int(ag["id_agendamento"]))
                                set_toast(True, f"Atendimento #{ag['id_agendamento']} iniciado.")
                                st.rerun()
                            except BarbeariaBusinessError as exc:
                                set_toast(False, exc.message)
                                st.rerun()
                with b2:
                    if st.button("Concluir", key=f"{key_prefix}_con_{ag['id_agendamento']}", type="primary", width="stretch"):
                        dialog_concluir(ag, actions)
                with b3:
                    if st.button("Cancelar", key=f"{key_prefix}_can_{ag['id_agendamento']}", width="stretch"):
                        dialog_cancelar(ag, actions)


def render_vitrine_page(data: dict[str, Any], actions: dict[str, Any]) -> None:
    barbeiros = data["barbeiros"]
    servicos = data["servicos"]
    agenda = data["agenda"]

    # Hero da HostBarber
    with st.container(border=True):
        c_text, c_img = st.columns([1.3, 1.0], gap="large")
        with c_text:
            st.markdown("<div class='hb-eyebrow'>Unidade Unica · Araraquara, SP</div>", unsafe_allow_html=True)
            st.markdown("<h1 class='hb-hero-title'>HostBarber — Gestao de Agenda & Atendimentos</h1>", unsafe_allow_html=True)
            st.markdown(
                "<p class='hb-hero-desc'>Gerencie os profissionais da casa, acompanhe horarios futuros no calendario e realize agendamentos, atendimentos ou recebimentos com praticidade.</p>",
                unsafe_allow_html=True,
            )
            a1, a2 = st.columns(2)
            with a1:
                if st.button("Agendar Horario", type="primary", width="stretch", key="hero_book"):
                    dialog_reservar(data, actions)
            with a2:
                if st.button("Abrir Calendario & Sessoes", width="stretch", key="hero_cal"):
                    st.session_state.nav_page = "Calendario & Agenda"
                    st.rerun()
        with c_img:
            st.image(str(IMG_DIR / "barber_classic_facade.jpg"), width="stretch")

    # Equipe
    st.subheader(f"Nossa Equipe ({len(barbeiros)} barbeiros)")
    b_cols = st.columns(min(4, max(1, len(barbeiros))))
    for idx, b in enumerate(barbeiros):
        fname, esp, nota, aval = BARBER_IMAGES[idx % len(BARBER_IMAGES)]
        with b_cols[idx % len(b_cols)]:
            with st.container(border=True):
                st.image(str(IMG_DIR / fname), width="stretch")
                status_lbl = "Disponivel" if b["ativo"] == "S" else "Indisponivel"
                st.markdown(f"**{b['nome']}** · {nota} ★ ({aval})")
                st.caption(f"{esp} · {status_lbl}")
                if st.button(
                    "Filtrar" if st.session_state.filter_barber_id != b["id_barbeiro"] else "Mostrar Todos",
                    key=f"sel_b_{b['id_barbeiro']}",
                    width="stretch",
                ):
                    st.session_state.filter_barber_id = (
                        None if st.session_state.filter_barber_id == b["id_barbeiro"] else b["id_barbeiro"]
                    )
                    st.rerun()

    # Sessoes Pendentes com imagens
    st.subheader("Sessoes Pendentes & Proximos Atendimentos")
    pendentes = sorted(
        [a for a in agenda if a["status"] in ("AGENDADO", "EM_ANDAMENTO")],
        key=lambda a: (datetime.strptime(a["data_formatada"], "%d/%m/%Y"), a["hora_inicio"]),
    )
    render_pending_section(pendentes, actions, key_prefix="vit", limit=6)

    # Catalogo de Servicos por Barbeiro
    st.subheader("Catalogo de Servicos")
    cat_filter = st.radio(
        "Categoria",
        options=["Todos", "Cabelo", "Barba", "Cuidados"],
        horizontal=True,
        label_visibility="collapsed",
    )
    listed_barbers = (
        [b for b in barbeiros if b["id_barbeiro"] == st.session_state.filter_barber_id]
        if st.session_state.filter_barber_id
        else barbeiros
    )
    filtered_srvs = [s for s in servicos if cat_filter == "Todos" or s["categoria"] == cat_filter]

    for b_idx, b in enumerate(listed_barbers):
        fname, esp, nota, _ = BARBER_IMAGES[b_idx % len(BARBER_IMAGES)]
        with st.container(border=True):
            c_photo, c_list = st.columns([1.0, 2.3], gap="large")
            with c_photo:
                st.image(str(IMG_DIR / fname), width="stretch")
                st.markdown(f"**{b['nome']}** ({nota} ★)")
                st.caption(f"{esp} · Tel.: {b['telefone']}")
            with c_list:
                for s in filtered_srvs:
                    r_img, r_txt, r_price, r_btn = st.columns([0.65, 2.2, 0.9, 0.9])
                    with r_img:
                        st.image(get_service_img(s["nome"], s["categoria"]), width="stretch")
                    with r_txt:
                        inativo_txt = " (Indisponivel)" if s["ativo"] == "N" else ""
                        st.markdown(f"**{s['nome']}{inativo_txt}**")
                        st.caption(f"Categoria: {s['categoria']}")
                    with r_price:
                        st.markdown(f"**{fmt_brl(s['preco'])}**")
                        st.caption(f"{s['duracao_minutos']} min")
                    with r_btn:
                        if st.button(
                            "Reservar",
                            key=f"res_{b['id_barbeiro']}_{s['id_servico']}",
                            type="primary" if (b["ativo"] == "S" and s["ativo"] == "S") else "secondary",
                            width="stretch",
                        ):
                            dialog_reservar(
                                data,
                                actions,
                                default_barber_id=b["id_barbeiro"],
                                default_service_id=s["id_servico"],
                            )


def render_calendario_agenda_page(data: dict[str, Any], actions: dict[str, Any]) -> None:
    kpis = data["kpis"]
    agenda = data["agenda"]
    barbeiros = data["barbeiros"]

    with st.container(border=True):
        c_txt, c_img = st.columns([1.4, 0.9], gap="large")
        with c_txt:
            st.markdown("<div class='hb-eyebrow'>HostBarber · Controle Diario e Futuro</div>", unsafe_allow_html=True)
            st.subheader("Calendario & Agenda de Atendimentos")
            st.caption("Navegue pelos meses para verificar dias posteriores com horario reservado, acompanhar sessoes pendentes e criar novos agendamentos.")
        with c_img:
            st.image(str(IMG_DIR / "barber_shop_interior.jpg"), width="stretch")

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Agendamentos", int(kpis["total_agendamentos"]))
    m2.metric("Pendentes", int(kpis["agendamentos_abertos"]))
    m3.metric("Concluidos", int(kpis["agendamentos_concluidos"]))
    m4.metric("Faturamento", fmt_brl(kpis["faturamento_liquido"]))
    m5.metric("Movimentacoes", int(kpis["total_logs"]))

    st.markdown("")
    col_cal, col_day = st.columns([1.15, 1.0], gap="large")

    by_date: dict[str, list[dict[str, Any]]] = {}
    for ag in agenda:
        by_date.setdefault(ag["data_formatada"], []).append(ag)

    with col_cal:
        with st.container(border=True):
            h_title, h_prev, h_today, h_next = st.columns([2.2, 0.8, 0.8, 0.8])
            with h_title:
                st.subheader(f"{MONTH_NAMES[st.session_state.cal_month - 1]} {st.session_state.cal_year}")
            with h_prev:
                if st.button("< Ant.", width="stretch"):
                    if st.session_state.cal_month == 1:
                        st.session_state.cal_month = 12
                        st.session_state.cal_year -= 1
                    else:
                        st.session_state.cal_month -= 1
                    st.rerun()
            with h_today:
                if st.button("Hoje", width="stretch"):
                    st.session_state.cal_year = 2026
                    st.session_state.cal_month = 12
                    st.session_state.selected_day = date(2026, 12, 7)
                    st.rerun()
            with h_next:
                if st.button("Prox. >", width="stretch"):
                    if st.session_state.cal_month == 12:
                        st.session_state.cal_month = 1
                        st.session_state.cal_year += 1
                    else:
                        st.session_state.cal_month += 1
                    st.rerun()

            calendar.setfirstweekday(calendar.SUNDAY)
            weeks = calendar.monthcalendar(st.session_state.cal_year, st.session_state.cal_month)
            wd_cols = st.columns(7)
            for idx, wd in enumerate(["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sab"]):
                wd_cols[idx].markdown(f"<div style='text-align:center;font-size:11px;font-weight:700;color:#6B7280;'>{wd}</div>", unsafe_allow_html=True)

            for w_idx, week in enumerate(weeks):
                d_cols = st.columns(7)
                for d_idx, day_num in enumerate(week):
                    if day_num == 0:
                        d_cols[d_idx].markdown("")
                        continue
                    cur_d = date(st.session_state.cal_year, st.session_state.cal_month, day_num)
                    br_str = cur_d.strftime("%d/%m/%Y")
                    day_list = [a for a in by_date.get(br_str, []) if a["status"] != "CANCELADO"]
                    pend_cnt = sum(1 for a in day_list if a["status"] in ("AGENDADO", "EM_ANDAMENTO"))
                    done_cnt = sum(1 for a in day_list if a["status"] == "CONCLUIDO")
                    lbl = f"{day_num}"
                    if pend_cnt:
                        lbl = f"{day_num} ({pend_cnt})"
                    elif done_cnt:
                        lbl = f"{day_num} ✓"
                    is_sel = cur_d == st.session_state.selected_day
                    if d_cols[d_idx].button(
                        lbl,
                        key=f"cal_{st.session_state.cal_year}_{st.session_state.cal_month}_{day_num}_{w_idx}",
                        type="primary" if is_sel else "secondary",
                        width="stretch",
                    ):
                        st.session_state.selected_day = cur_d
                        st.rerun()

    sel_day: date = st.session_state.selected_day
    sel_br = sel_day.strftime("%d/%m/%Y")
    day_items = sorted(by_date.get(sel_br, []), key=lambda a: a["hora_inicio"])

    with col_day:
        with st.container(border=True):
            d_head, d_btn = st.columns([2.0, 1.2])
            with d_head:
                st.subheader(f"Agenda de {sel_br}")
            with d_btn:
                if st.button("+ Agendar neste dia", type="primary", width="stretch"):
                    dialog_reservar(data, actions, default_dt=datetime.combine(sel_day, time(14, 0)))

            st.caption("Horarios rapidos para agendar:")
            slot_cols = st.columns(4)
            for idx, hhmm in enumerate(QUICK_SLOTS):
                hh, mm = map(int, hhmm.split(":"))
                if slot_cols[idx % 4].button(f"+ {hhmm}", key=f"qs_{sel_br}_{hhmm}", width="stretch"):
                    dialog_reservar(data, actions, default_dt=datetime.combine(sel_day, time(hh, mm)))

            if not day_items:
                st.info("Nenhum atendimento agendado para esta data.")
            else:
                for ag in day_items:
                    r_img, r_info, r_act = st.columns([0.8, 2.0, 1.0])
                    with r_img:
                        st.image(get_session_img(ag), width="stretch")
                    with r_info:
                        st.markdown(f"**{ag['hora_inicio']} - {ag['hora_fim']}** · {ag['cliente_nome']}")
                        st.caption(f"{ag['barbeiro_nome']} · {ag.get('servicos_resumo') or '-'} · {ag['status']}")
                    with r_act:
                        if ag["status"] in ("AGENDADO", "EM_ANDAMENTO"):
                            if st.button("Concluir", key=f"day_con_{ag['id_agendamento']}", type="primary", width="stretch"):
                                dialog_concluir(ag, actions)

    st.subheader("Sessoes Pendentes (Aguardando / Em Atendimento)")
    pendentes = sorted(
        [a for a in agenda if a["status"] in ("AGENDADO", "EM_ANDAMENTO")],
        key=lambda a: (datetime.strptime(a["data_formatada"], "%d/%m/%Y"), a["hora_inicio"]),
    )
    render_pending_section(pendentes, actions, key_prefix="agp")

    with st.container(border=True):
        st.subheader("Historico Geral da Agenda")
        f1, f2, f3 = st.columns([1.2, 1.2, 1.6])
        with f1:
            f_status = st.selectbox("Status", ["Todos", "AGENDADO", "EM_ANDAMENTO", "CONCLUIDO", "CANCELADO"])
        with f2:
            f_barb = st.selectbox("Barbeiro", ["Todos"] + [b["nome"] for b in barbeiros])
        with f3:
            f_busca = st.text_input("Buscar cliente ou servico", placeholder="Nome, telefone ou servico...")

        rows = [
            a
            for a in agenda
            if (f_status == "Todos" or a["status"] == f_status)
            and (f_barb == "Todos" or a["barbeiro_nome"] == f_barb)
            and (
                not f_busca.strip()
                or f_busca.strip().lower()
                in f"{a['cliente_nome']} {a['cliente_telefone']} {a.get('servicos_resumo') or ''} #{a['id_agendamento']}".lower()
            )
        ]
        if rows:
            df = pd.DataFrame(rows)[
                [
                    "id_agendamento", "data_formatada", "hora_inicio", "hora_fim",
                    "cliente_nome", "barbeiro_nome", "servicos_resumo",
                    "valor_previsto", "valor_pago", "forma_pagamento", "status",
                ]
            ]
            st.dataframe(df, width="stretch", hide_index=True)
        else:
            st.warning("Nenhum atendimento encontrado para os filtros atuais.")


def render_comissoes_caixa_page(data: dict[str, Any], actions: dict[str, Any]) -> None:
    barbeiros = data["barbeiros"]
    faturamento = data["faturamento"]
    pag_forma = data["pagamentos_por_forma"]

    with st.container(border=True):
        c_txt, c_img = st.columns([1.4, 0.9], gap="large")
        with c_txt:
            st.markdown("<div class='hb-eyebrow'>HostBarber · Financeiro</div>", unsafe_allow_html=True)
            st.subheader("Comissoes & Fechamento de Caixa")
            st.caption("Acompanhe os recebimentos por forma de pagamento, descontos e repasse mensal da equipe.")
        with c_img:
            st.image(str(IMG_DIR / "barber_reception_desk.jpg"), width="stretch")

    c_chart1, c_chart2 = st.columns(2, gap="large")
    with c_chart1:
        with st.container(border=True):
            st.subheader("Faturamento x Comissao")
            df_fat = pd.DataFrame(faturamento)
            if not df_fat.empty and df_fat["total_liquido"].sum() > 0:
                df_agg = df_fat.groupby("barbeiro_nome", as_index=False)[["total_liquido", "comissao_calculada"]].sum()
                fig = go.Figure()
                fig.add_trace(go.Bar(x=df_agg["barbeiro_nome"], y=df_agg["total_liquido"], name="Liquido", marker_color="#0099AD"))
                fig.add_trace(go.Bar(x=df_agg["barbeiro_nome"], y=df_agg["comissao_calculada"], name="Comissao", marker_color="#F59E0B"))
                fig.update_layout(barmode="group")
                st.plotly_chart(style_plotly_fig(fig), width="stretch")
            else:
                st.info("Ainda nao ha pagamentos concluidos.")
    with c_chart2:
        with st.container(border=True):
            st.subheader("Receita por Forma de Pagamento")
            df_pag = pd.DataFrame(pag_forma)
            if not df_pag.empty:
                fig_pag = px.pie(
                    df_pag,
                    values="total_pago",
                    names="forma_pagamento",
                    hole=0.5,
                    color_discrete_sequence=["#0099AD", "#2563EB", "#16A34A", "#F59E0B"],
                )
                st.plotly_chart(style_plotly_fig(fig_pag), width="stretch")
            else:
                st.info("Nenhum pagamento registrado.")

    with st.container(border=True):
        st.subheader("Calculadora de Comissao Mensal")
        c1, c2, c3, c4 = st.columns([2.0, 1.0, 1.0, 1.2])
        with c1:
            b_map = {f"{b['nome']} ({b['percentual_comissao']:.0f}%)": b for b in barbeiros}
            sel_b = b_map[st.selectbox("Barbeiro", options=list(b_map.keys()), key="com_barb")]
        with c2:
            mes = st.number_input("Mes", min_value=1, max_value=15, value=11)
        with c3:
            ano = st.number_input("Ano", min_value=2000, max_value=2100, value=2026)
        with c4:
            st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
            calc = st.button("Calcular Comissao", type="primary", width="stretch")
        if calc:
            try:
                val = actions["calcular_comissao"](int(sel_b["id_barbeiro"]), int(mes), int(ano))
                st.success(f"Comissao de **{sel_b['nome']}** em **{int(mes):02d}/{int(ano)}**: **{fmt_brl(val)}**")
            except BarbeariaBusinessError as exc:
                st.error(exc.message)

    with st.container(border=True):
        st.subheader("Faturamento Mensal por Barbeiro")
        st.dataframe(pd.DataFrame(faturamento), width="stretch", hide_index=True)


def render_clientes_catalogo_page(data: dict[str, Any], actions: dict[str, Any]) -> None:
    with st.container(border=True):
        c_txt, c_img = st.columns([1.4, 0.9], gap="large")
        with c_txt:
            st.markdown("<div class='hb-eyebrow'>HostBarber · Cadastros</div>", unsafe_allow_html=True)
            st.subheader("Clientes, Barbeiros & Catalogo de Servicos")
            st.caption("Cadastre e atualize clientes, ajuste comissoes e disponibilidade da equipe e gerencie precos do catalogo.")
        with c_img:
            st.image(str(IMG_DIR / "barber_classic_cut.jpg"), width="stretch")

    t_cli, t_barb, t_srv = st.tabs(["Clientes", "Equipe de Barbeiros", "Catalogo de Servicos"])

    with t_cli:
        c_form, c_tbl = st.columns([1.0, 1.6], gap="large")
        with c_form:
            with st.container(border=True):
                st.subheader("Cadastrar Cliente")
                with st.form("hb_form_cli", clear_on_submit=True):
                    nome = st.text_input("Nome completo *")
                    tel = st.text_input("Telefone / WhatsApp *")
                    email = st.text_input("E-mail")
                    cpf = st.text_input("CPF")
                    if st.form_submit_button("Salvar Cliente", type="primary", width="stretch"):
                        try:
                            actions["cadastrar_cliente"](nome, tel, email, cpf)
                            set_toast(True, f"Cliente '{nome.strip()}' cadastrado com sucesso.")
                            st.rerun()
                        except BarbeariaBusinessError as exc:
                            st.error(exc.message)
        with c_tbl:
            with st.container(border=True):
                st.subheader(f"Base de Clientes ({len(data['clientes'])})")
                st.dataframe(pd.DataFrame(data["clientes"]), width="stretch", hide_index=True)

    with t_barb:
        b_form, b_tbl = st.columns([1.0, 1.5], gap="large")
        with b_form:
            with st.container(border=True):
                st.subheader("Novo Barbeiro")
                with st.form("hb_form_barb", clear_on_submit=True):
                    b_nome = st.text_input("Nome do profissional *")
                    b_tel = st.text_input("Telefone *")
                    b_com = st.number_input("Comissao (%)", min_value=0.0, max_value=100.0, value=35.0, step=1.0)
                    b_atv = st.selectbox("Status", ["S", "N"], format_func=lambda x: "Disponivel" if x == "S" else "Indisponivel")
                    if st.form_submit_button("Cadastrar Barbeiro", type="primary", width="stretch"):
                        try:
                            actions["cadastrar_barbeiro"](b_nome, b_tel, float(b_com), b_atv)
                            set_toast(True, f"Barbeiro '{b_nome.strip()}' cadastrado.")
                            st.rerun()
                        except BarbeariaBusinessError as exc:
                            st.error(exc.message)
        with b_tbl:
            with st.container(border=True):
                st.subheader("Profissionais")
                st.dataframe(pd.DataFrame(data["barbeiros"]), width="stretch", hide_index=True)

    with t_srv:
        s_form, s_tbl = st.columns([1.0, 1.6], gap="large")
        with s_form:
            with st.container(border=True):
                st.subheader("Novo Servico")
                cats = data.get("categorias") or [{"id_categoria": 1, "nome": "Cabelo"}, {"id_categoria": 2, "nome": "Barba"}, {"id_categoria": 3, "nome": "Cuidados"}]
                with st.form("hb_form_srv", clear_on_submit=True):
                    cat_map = {c["nome"]: c["id_categoria"] for c in cats}
                    s_cat = st.selectbox("Categoria *", options=list(cat_map.keys()))
                    s_nome = st.text_input("Nome do servico *")
                    s_preco = st.number_input("Preco (R$)", min_value=1.0, value=45.0, step=1.0)
                    s_dur = st.number_input("Duracao (min)", min_value=5, value=30, step=5)
                    s_atv = st.selectbox("Status", ["S", "N"], format_func=lambda x: "Ativo" if x == "S" else "Inativo")
                    if st.form_submit_button("Cadastrar Servico", type="primary", width="stretch"):
                        try:
                            actions["cadastrar_servico"](cat_map[s_cat], s_nome, float(s_preco), int(s_dur), s_atv)
                            set_toast(True, f"Servico '{s_nome.strip()}' adicionado ao catalogo.")
                            st.rerun()
                        except BarbeariaBusinessError as exc:
                            st.error(exc.message)
        with s_tbl:
            with st.container(border=True):
                st.subheader("Servicos Cadastrados")
                st.dataframe(pd.DataFrame(data["servicos"]), width="stretch", hide_index=True)


def render_relatorios_historico_page(data: dict[str, Any], actions: dict[str, Any]) -> None:
    with st.container(border=True):
        c_txt, c_img = st.columns([1.4, 0.9], gap="large")
        with c_txt:
            st.markdown("<div class='hb-eyebrow'>HostBarber · Indicadores & Auditoria</div>", unsafe_allow_html=True)
            st.subheader("Relatorios Gerenciais & Historico")
            st.caption("Consulte o desempenho dos servicos, clientes recorrentes, receita perdida em cancelamentos e log de movimentacoes.")
        with c_img:
            st.image(str(IMG_DIR / "barber_tools_heritage.jpg"), width="stretch")

    t_rel, t_hist = st.tabs(["Relatorios Gerenciais", "Historico de Movimentacoes"])
    with t_rel:
        with st.container(border=True):
            q_keys = list(ANALYTICAL_QUERIES.keys())
            sel_q = st.selectbox("Selecione o relatorio", options=q_keys, format_func=lambda k: REPORT_TITLES.get(k, k))
            try:
                res = actions["executar_consulta"](sel_q)
                df_q = pd.DataFrame(res["rows"])
                if not df_q.empty:
                    st.dataframe(df_q, width="stretch", hide_index=True)
                    st.download_button(
                        "Exportar CSV",
                        data=df_q.to_csv(index=False).encode("utf-8"),
                        file_name=f"{sel_q}.csv",
                        mime="text/csv",
                    )
                else:
                    st.info("Nenhum registro encontrado para este relatorio.")
            except BarbeariaBusinessError as exc:
                st.error(exc.message)

    with t_hist:
        with st.container(border=True):
            logs = data["logs"]
            if logs:
                st.dataframe(pd.DataFrame(logs), width="stretch", hide_index=True)
            else:
                st.info("Nenhuma movimentacao registrada ainda.")


def main() -> None:
    init_state()
    health = check_oracle_health()
    demo_mode = not health["ok"] and st.session_state.use_demo_mode

    if health["ok"]:
        pill_html = f"<span class='hb-pill ok'>Conectado · {health['schema']}</span>"
    else:
        pill_html = "<span class='hb-pill demo'>HostBarber Online</span>"

    st.markdown(
        f"""
        <div class="hb-header">
          <div class="hb-brand">
            <span class="hb-logo">HostBarber<span class="hb-dot">.</span></span>
            <span class="hb-sub">Araraquara · Gestao</span>
          </div>
          <div>{pill_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    pages = [
        "Barbearia & Servicos",
        "Calendario & Agenda",
        "Comissoes & Caixa",
        "Clientes & Catalogo",
        "Relatorios & Historico",
    ]
    nav_cols = st.columns([4.5, 1.2])
    with nav_cols[0]:
        sel_page = st.radio(
            "Navegacao",
            options=pages,
            index=pages.index(st.session_state.nav_page) if st.session_state.nav_page in pages else 0,
            horizontal=True,
            label_visibility="collapsed",
        )
        if sel_page != st.session_state.nav_page:
            st.session_state.nav_page = sel_page

    actions = get_backend_actions(demo_mode)
    data = actions["fetch_dashboard"]()

    with nav_cols[1]:
        if st.button("+ Novo Agendamento", type="primary", width="stretch"):
            dialog_reservar(data, actions)

    if st.session_state.toast:
        t = st.session_state.toast
        if t["ok"]:
            st.success(t["msg"])
        else:
            st.error(t["msg"])
        st.session_state.toast = None

    if st.session_state.nav_page == "Barbearia & Servicos":
        render_vitrine_page(data, actions)
    elif st.session_state.nav_page == "Calendario & Agenda":
        render_calendario_agenda_page(data, actions)
    elif st.session_state.nav_page == "Comissoes & Caixa":
        render_comissoes_caixa_page(data, actions)
    elif st.session_state.nav_page == "Clientes & Catalogo":
        render_clientes_catalogo_page(data, actions)
    elif st.session_state.nav_page == "Relatorios & Historico":
        render_relatorios_historico_page(data, actions)


if __name__ == "__main__":
    main()

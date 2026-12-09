"""Camada de servicos da Barbearia ARQDBA2 para a interface Streamlit.

Conecta-se ao Oracle Database (Thin Mode) via app/db.py para executar views,
consultas analiticas, functions, procedures e triggers DML. Quando o Oracle nao
esta configurado/acessivel, oferece um simulador local opcional com a mesma
massa inicial (sql/02_dados.sql) e regras de negocio (sql/04_plsql.sql).
"""

from __future__ import annotations

import copy
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

from db import fetch_all_dicts, get_connection, parse_oracle_error  # noqa: E402


ANALYTICAL_QUERIES: dict[str, dict[str, str]] = {
    "q1_faturamento_pagamento": {
        "titulo": "1. Faturamento e Ticket Medio por Barbeiro e Forma de Pagamento",
        "tecnica": "JOIN + GROUP BY + HAVING + Agregacoes",
        "sql": """
            SELECT b.nome AS barbeiro,
                   p.forma_pagamento,
                   COUNT(p.id_pagamento) AS qtd_pagamentos,
                   SUM(p.valor_bruto) AS faturamento_bruto,
                   SUM(p.valor_desconto) AS descontos,
                   SUM(p.valor_pago) AS faturamento_liquido,
                   ROUND(AVG(p.valor_pago), 2) AS ticket_medio
              FROM TB_PAGAMENTO p
              JOIN TB_AGENDAMENTO a ON a.id_agendamento = p.id_agendamento
              JOIN TB_BARBEIRO b    ON b.id_barbeiro    = a.id_barbeiro
             WHERE a.status = 'CONCLUIDO'
             GROUP BY b.nome, p.forma_pagamento
            HAVING SUM(p.valor_pago) > 0
             ORDER BY faturamento_liquido DESC, b.nome
        """,
    },
    "q2_desempenho_servicos": {
        "titulo": "2. Desempenho de Todos os Servicos do Catalogo",
        "tecnica": "LEFT OUTER JOIN + Subconsulta inline + Agregacao",
        "sql": """
            SELECT cs.nome AS categoria,
                   s.nome AS servico,
                   s.ativo,
                   s.preco AS preco_catalogo,
                   COUNT(mov.id_item) AS qtd_contratacoes,
                   NVL(SUM(mov.preco_cobrado), 0) AS receita_historica,
                   NVL(ROUND(AVG(mov.preco_cobrado), 2), 0) AS preco_medio_cobrado
              FROM TB_SERVICO s
              JOIN TB_CATEGORIA_SERVICO cs ON cs.id_categoria = s.id_categoria
              LEFT OUTER JOIN (
                  SELECT i.id_item, i.id_servico, i.preco_cobrado
                    FROM TB_ITEM_AGENDAMENTO i
                    JOIN TB_AGENDAMENTO a ON a.id_agendamento = i.id_agendamento
                   WHERE a.status <> 'CANCELADO'
              ) mov ON mov.id_servico = s.id_servico
             GROUP BY cs.nome, s.nome, s.ativo, s.preco
             ORDER BY qtd_contratacoes DESC, receita_historica DESC, s.nome
        """,
    },
    "q3_clientes_acima_media": {
        "titulo": "3. Clientes com Gasto Acima da Media dos Pagamentos",
        "tecnica": "JOIN + Subconsulta Escalar + HAVING",
        "sql": """
            SELECT c.id_cliente,
                   c.nome AS cliente,
                   c.telefone,
                   COUNT(DISTINCT a.id_agendamento) AS atendimentos_concluidos,
                   SUM(p.valor_pago) AS total_gasto,
                   ROUND((SELECT AVG(p2.valor_pago) FROM TB_PAGAMENTO p2), 2) AS media_geral
              FROM TB_CLIENTE c
              JOIN TB_AGENDAMENTO a ON a.id_cliente = c.id_cliente
              JOIN TB_PAGAMENTO p   ON p.id_agendamento = a.id_agendamento
             WHERE a.status = 'CONCLUIDO'
             GROUP BY c.id_cliente, c.nome, c.telefone
            HAVING SUM(p.valor_pago) >= (SELECT AVG(p2.valor_pago) FROM TB_PAGAMENTO p2)
             ORDER BY total_gasto DESC, c.nome
        """,
    },
    "q4_clientes_sem_agenda_futura": {
        "titulo": "4. Clientes Sem Agendamentos Futuros em Aberto",
        "tecnica": "Subconsulta Correlacionada + NOT EXISTS",
        "sql": """
            SELECT c.id_cliente,
                   c.nome AS cliente,
                   c.telefone,
                   c.email,
                   (SELECT MAX(a_ult.data_hora_inicio)
                      FROM TB_AGENDAMENTO a_ult
                     WHERE a_ult.id_cliente = c.id_cliente) AS ultimo_agendamento
              FROM TB_CLIENTE c
             WHERE NOT EXISTS (
                 SELECT 1
                   FROM TB_AGENDAMENTO a
                  WHERE a.id_cliente = c.id_cliente
                    AND a.status IN ('AGENDADO', 'EM_ANDAMENTO')
             )
             ORDER BY c.nome
        """,
    },
    "q5_receita_realizada_vs_cancelada": {
        "titulo": "5. Receita Realizada vs Receita Perdida em Cancelamentos",
        "tecnica": "Operador de Conjunto (UNION ALL) + JOIN + Agregacao",
        "sql": """
            SELECT 'RECEITA_REALIZADA' AS tipo_movimento,
                   b.nome AS barbeiro,
                   COUNT(DISTINCT a.id_agendamento) AS qtd_agendamentos,
                   SUM(p.valor_pago) AS valor_total
              FROM TB_AGENDAMENTO a
              JOIN TB_BARBEIRO b  ON b.id_barbeiro = a.id_barbeiro
              JOIN TB_PAGAMENTO p ON p.id_agendamento = a.id_agendamento
             WHERE a.status = 'CONCLUIDO'
             GROUP BY b.nome
            UNION ALL
            SELECT 'RECEITA_CANCELADA_PREVISTA' AS tipo_movimento,
                   b.nome AS barbeiro,
                   COUNT(DISTINCT a.id_agendamento) AS qtd_agendamentos,
                   SUM(i.preco_cobrado) AS valor_total
              FROM TB_AGENDAMENTO a
              JOIN TB_BARBEIRO b         ON b.id_barbeiro = a.id_barbeiro
              JOIN TB_ITEM_AGENDAMENTO i ON i.id_agendamento = a.id_agendamento
             WHERE a.status = 'CANCELADO'
             GROUP BY b.nome
             ORDER BY barbeiro, tipo_movimento
        """,
    },
}


class BarbeariaBusinessError(RuntimeError):
    """Erro de regra de negocio Oracle/PLSQL com codigo ORA e id de log opcional."""

    def __init__(
        self,
        message: str,
        ora_code: str = "ORA-20000",
        code: int = -20000,
        id_log: int | None = None,
        rotina: str = "",
    ) -> None:
        super().__init__(message)
        self.message = message
        self.ora_code = ora_code
        self.code = code
        self.id_log = id_log
        self.rotina = rotina


def _log_error_autonomo(origem: str, err_info: dict[str, Any]) -> int | None:
    """Registra erro no log autonomo via PKG_BARBEARIA.PRC_REGISTRAR_ERRO_LOG."""
    try:
        with get_connection() as log_conn:
            with log_conn.cursor() as cur:
                out_log = cur.var(int)
                cur.callproc(
                    "PKG_BARBEARIA.PRC_REGISTRAR_ERRO_LOG",
                    [
                        origem,
                        int(err_info.get("code") or -1),
                        err_info.get("message", ""),
                        out_log,
                    ],
                )
                return out_log.getvalue()
    except Exception:
        return None


def _raise_oracle_error(exc: Exception, origem: str) -> None:
    err = parse_oracle_error(exc)
    log_id = _log_error_autonomo(origem, err)
    raise BarbeariaBusinessError(
        message=err["message"],
        ora_code=err["ora_code"],
        code=int(err["code"]),
        id_log=log_id,
        rotina=origem,
    ) from exc


# ==============================================================================
# MODO ORACLE REAL (python-oracledb Thin Mode)
# ==============================================================================


def check_oracle_health() -> dict[str, Any]:
    """Verifica conectividade com o Oracle e conta objetos VALID do esquema."""
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT USER FROM DUAL")
                user = cur.fetchone()[0]
                cur.execute("SELECT COUNT(*) FROM USER_OBJECTS WHERE status = 'VALID'")
                valid_objs = int(cur.fetchone()[0])
            return {
                "ok": True,
                "oracle_version": conn.version,
                "schema": user,
                "valid_objects": valid_objs,
                "error": None,
            }
    except Exception as exc:
        err = parse_oracle_error(exc)
        return {
            "ok": False,
            "oracle_version": None,
            "schema": None,
            "valid_objects": 0,
            "error": err["message"],
        }


def fetch_dashboard_oracle() -> dict[str, Any]:
    """Carrega KPIs, views, cadastros e trilha de auditoria do Oracle."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM TB_AGENDAMENTO) AS total_agendamentos,
                    (SELECT COUNT(*) FROM TB_AGENDAMENTO WHERE status IN ('AGENDADO', 'EM_ANDAMENTO')) AS agendamentos_abertos,
                    (SELECT COUNT(*) FROM TB_AGENDAMENTO WHERE status = 'CONCLUIDO') AS agendamentos_concluidos,
                    (SELECT NVL(SUM(valor_pago), 0) FROM TB_PAGAMENTO) AS faturamento_liquido,
                    (SELECT COUNT(*) FROM TB_LOG_AUDITORIA) AS total_logs
                  FROM DUAL
                """
            )
            kpis = fetch_all_dicts(cur)[0]

            cur.execute(
                """
                SELECT id_agendamento, data_formatada, hora_inicio, hora_fim,
                       duracao_minutos, status, id_cliente, cliente_nome,
                       cliente_telefone, id_barbeiro, barbeiro_nome,
                       servicos_resumo, valor_previsto, valor_desconto,
                       valor_pago, forma_pagamento, observacoes
                  FROM VW_AGENDA_DO_DIA
                 ORDER BY data_agenda DESC, hora_inicio ASC, id_agendamento DESC
                """
            )
            agenda = fetch_all_dicts(cur)

            cur.execute("SELECT id_cliente, nome, telefone, email, cpf FROM TB_CLIENTE ORDER BY nome")
            clientes = fetch_all_dicts(cur)

            cur.execute(
                "SELECT id_barbeiro, nome, telefone, percentual_comissao, ativo FROM TB_BARBEIRO ORDER BY nome"
            )
            barbeiros = fetch_all_dicts(cur)

            cur.execute("SELECT id_categoria, nome, descricao FROM TB_CATEGORIA_SERVICO ORDER BY nome")
            categorias = fetch_all_dicts(cur)

            cur.execute(
                """
                SELECT s.id_servico, s.id_categoria, s.nome, c.nome AS categoria, s.preco, s.duracao_minutos, s.ativo
                  FROM TB_SERVICO s
                  JOIN TB_CATEGORIA_SERVICO c ON c.id_categoria = s.id_categoria
                 ORDER BY c.nome, s.nome
                """
            )
            servicos = fetch_all_dicts(cur)

            cur.execute(
                """
                SELECT id_barbeiro, barbeiro_nome, ativo, percentual_comissao,
                       competencia_mes, qtd_atendimentos_pagos, total_bruto,
                       total_descontos, total_liquido, comissao_calculada
                  FROM VW_FATURAMENTO_MENSAL_BARBEIRO
                 ORDER BY total_liquido DESC, barbeiro_nome
                """
            )
            faturamento = fetch_all_dicts(cur)

            cur.execute(
                """
                SELECT id_log, tabela, operacao, usuario_oracle,
                       TO_CHAR(data_hora, 'DD/MM/YYYY HH24:MI:SS') AS data_hora,
                       detalhes
                  FROM TB_LOG_AUDITORIA
                 ORDER BY id_log DESC
                 FETCH FIRST 50 ROWS ONLY
                """
            )
            logs = fetch_all_dicts(cur)

            cur.execute(
                """
                SELECT forma_pagamento, COUNT(*) AS qtd, NVL(SUM(valor_pago), 0) AS total_pago
                  FROM TB_PAGAMENTO
                 GROUP BY forma_pagamento
                 ORDER BY total_pago DESC
                """
            )
            pagamentos_por_forma = fetch_all_dicts(cur)

    return {
        "kpis": kpis,
        "agenda": agenda,
        "clientes": clientes,
        "barbeiros": barbeiros,
        "categorias": categorias,
        "servicos": servicos,
        "faturamento": faturamento,
        "logs": logs,
        "pagamentos_por_forma": pagamentos_por_forma,
    }


def oracle_calcular_total_agendamento(id_agendamento: int) -> float:
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                total = cur.callfunc("FNC_CALCULAR_TOTAL_AGENDAMENTO", float, [id_agendamento])
                return float(total)
    except Exception as exc:
        _raise_oracle_error(exc, "FNC_CALCULAR_TOTAL_AGENDAMENTO")
        raise


def oracle_calcular_comissao_barbeiro(id_barbeiro: int, mes: int, ano: int) -> float:
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                comissao = cur.callfunc(
                    "FNC_CALCULAR_COMISSAO_BARBEIRO", float, [id_barbeiro, mes, ano]
                )
                return float(comissao)
    except Exception as exc:
        _raise_oracle_error(exc, "FNC_CALCULAR_COMISSAO_BARBEIRO")
        raise


def oracle_criar_agendamento(
    id_cliente: int | None,
    id_barbeiro: int | None,
    inicio_dt: datetime,
    servicos: list[int],
    observacoes: str | None = None,
) -> dict[str, Any]:
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                odci_type = conn.gettype("SYS.ODCINUMBERLIST")
                odci_list = odci_type.newobject([int(x) for x in servicos])
                out_id = cur.var(int)
                cur.callproc(
                    "PRC_CRIAR_AGENDAMENTO",
                    [
                        int(id_cliente) if id_cliente is not None else None,
                        int(id_barbeiro) if id_barbeiro is not None else None,
                        inicio_dt,
                        odci_list,
                        out_id,
                        observacoes.strip() if observacoes and observacoes.strip() else None,
                    ],
                )
                conn.commit()
                new_id = int(out_id.getvalue())
                total = float(cur.callfunc("FNC_CALCULAR_TOTAL_AGENDAMENTO", float, [new_id]))
                return {"id_agendamento": new_id, "total": total}
    except Exception as exc:
        _raise_oracle_error(exc, "PRC_CRIAR_AGENDAMENTO")
        raise


def oracle_iniciar_atendimento(id_agendamento: int) -> None:
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.callproc("PKG_BARBEARIA.PRC_INICIAR_ATENDIMENTO", [int(id_agendamento)])
                conn.commit()
    except Exception as exc:
        _raise_oracle_error(exc, "PKG_BARBEARIA.PRC_INICIAR_ATENDIMENTO")
        raise


def oracle_cancelar_atendimento(id_agendamento: int, motivo: str | None = None) -> None:
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.callproc(
                    "PKG_BARBEARIA.PRC_CANCELAR_ATENDIMENTO",
                    [int(id_agendamento), motivo.strip() if motivo and motivo.strip() else None],
                )
                conn.commit()
    except Exception as exc:
        _raise_oracle_error(exc, "PKG_BARBEARIA.PRC_CANCELAR_ATENDIMENTO")
        raise


def oracle_concluir_atendimento(
    id_agendamento: int, desconto: float, forma_pagamento: str
) -> float:
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                out_pago = cur.var(float)
                cur.callproc(
                    "PRC_CONCLUIR_ATENDIMENTO",
                    [int(id_agendamento), float(desconto), forma_pagamento, out_pago],
                )
                conn.commit()
                return float(out_pago.getvalue())
    except Exception as exc:
        _raise_oracle_error(exc, "PRC_CONCLUIR_ATENDIMENTO")
        raise


def oracle_cadastrar_cliente(
    nome: str, telefone: str, email: str | None = None, cpf: str | None = None
) -> int:
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                out_id = cur.var(int)
                cur.execute(
                    """
                    INSERT INTO TB_CLIENTE (nome, telefone, email, cpf)
                    VALUES (:1, :2, :3, :4)
                    RETURNING id_cliente INTO :5
                    """,
                    [
                        nome.strip(),
                        telefone.strip(),
                        email.strip() if email and email.strip() else None,
                        cpf.strip() if cpf and cpf.strip() else None,
                        out_id,
                    ],
                )
                conn.commit()
                val = out_id.getvalue()
                return int(val[0] if isinstance(val, list) else val)
    except Exception as exc:
        _raise_oracle_error(exc, "INSERT TB_CLIENTE")
        raise


def oracle_atualizar_cliente(
    id_cliente: int, nome: str, telefone: str, email: str | None = None, cpf: str | None = None
) -> None:
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE TB_CLIENTE
                       SET nome = :1, telefone = :2, email = :3, cpf = :4
                     WHERE id_cliente = :5
                    """,
                    [
                        nome.strip(),
                        telefone.strip(),
                        email.strip() if email and email.strip() else None,
                        cpf.strip() if cpf and cpf.strip() else None,
                        int(id_cliente),
                    ],
                )
                conn.commit()
    except Exception as exc:
        _raise_oracle_error(exc, "UPDATE TB_CLIENTE")
        raise


def oracle_cadastrar_barbeiro(
    nome: str, telefone: str, percentual_comissao: float, ativo: str = "S"
) -> int:
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                out_id = cur.var(int)
                cur.execute(
                    """
                    INSERT INTO TB_BARBEIRO (nome, telefone, percentual_comissao, ativo)
                    VALUES (:1, :2, :3, :4)
                    RETURNING id_barbeiro INTO :5
                    """,
                    [nome.strip(), telefone.strip(), float(percentual_comissao), ativo, out_id],
                )
                conn.commit()
                val = out_id.getvalue()
                return int(val[0] if isinstance(val, list) else val)
    except Exception as exc:
        _raise_oracle_error(exc, "INSERT TB_BARBEIRO")
        raise


def oracle_atualizar_barbeiro(
    id_barbeiro: int, percentual_comissao: float, ativo: str
) -> None:
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE TB_BARBEIRO
                       SET percentual_comissao = :1, ativo = :2
                     WHERE id_barbeiro = :3
                    """,
                    [float(percentual_comissao), ativo, int(id_barbeiro)],
                )
                conn.commit()
    except Exception as exc:
        _raise_oracle_error(exc, "UPDATE TB_BARBEIRO")
        raise


def oracle_cadastrar_servico(
    id_categoria: int, nome: str, preco: float, duracao_minutos: int, ativo: str = "S"
) -> int:
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                out_id = cur.var(int)
                cur.execute(
                    """
                    INSERT INTO TB_SERVICO (id_categoria, nome, preco, duracao_minutos, ativo)
                    VALUES (:1, :2, :3, :4, :5)
                    RETURNING id_servico INTO :6
                    """,
                    [int(id_categoria), nome.strip(), float(preco), int(duracao_minutos), ativo, out_id],
                )
                conn.commit()
                val = out_id.getvalue()
                return int(val[0] if isinstance(val, list) else val)
    except Exception as exc:
        _raise_oracle_error(exc, "INSERT TB_SERVICO")
        raise


def oracle_atualizar_servico(
    id_servico: int, preco: float, duracao_minutos: int, ativo: str
) -> None:
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE TB_SERVICO
                       SET preco = :1, duracao_minutos = :2, ativo = :3
                     WHERE id_servico = :4
                    """,
                    [float(preco), int(duracao_minutos), ativo, int(id_servico)],
                )
                conn.commit()
    except Exception as exc:
        _raise_oracle_error(exc, "UPDATE TB_SERVICO")
        raise


def oracle_executar_consulta(qid: str) -> dict[str, Any]:
    qinfo = ANALYTICAL_QUERIES[qid]
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(qinfo["sql"])
                rows = fetch_all_dicts(cur)
                cols = [c[0].lower() for c in cur.description] if cur.description else []
        return {
            "titulo": qinfo["titulo"],
            "tecnica": qinfo["tecnica"],
            "sql": qinfo["sql"].strip(),
            "columns": cols,
            "rows": rows,
        }
    except Exception as exc:
        _raise_oracle_error(exc, f"CONSULTA {qid}")
        raise


# ==============================================================================
# SIMULADOR LOCAL OPCIONAL (APENAS QUANDO ORACLE NAO ESTA CONECTADO)
# Espelha exatamente a massa de sql/02_dados.sql e as regras de sql/04_plsql.sql
# ==============================================================================


class DemoBarbeariaStore:
    """Estado em memoria para preview da interface sem Oracle conectado."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        base = datetime(2026, 11, 30)
        nomes_cli = [
            "Ana Lima",
            "Bruno Souza",
            "Carla Alves",
            "Diego Santos",
            "Elisa Rocha",
            "Fabio Costa",
            "Gabriela Dias",
            "Henrique Melo",
            "Isabela Luz",
            "Joao Reis",
        ]
        self.clientes = [
            {
                "id_cliente": i,
                "nome": nome,
                "telefone": f"169900000{i:02d}",
                "email": f"cliente{i:02d}@cp2.example.invalid",
                "cpf": None,
            }
            for i, nome in enumerate(nomes_cli, start=1)
        ]
        nomes_b = ["Rafael Martins", "Lucas Oliveira", "Marcos Ribeiro", "Pedro Ferreira"]
        self.barbeiros = [
            {
                "id_barbeiro": i,
                "nome": nome,
                "telefone": f"169800000{i:02d}",
                "percentual_comissao": float(30 + i),
                "ativo": "N" if i == 4 else "S",
            }
            for i, nome in enumerate(nomes_b, start=1)
        ]
        self.categorias = [
            {"id_categoria": 1, "nome": "Cabelo", "descricao": "Cortes e acabamentos"},
            {"id_categoria": 2, "nome": "Barba", "descricao": "Modelagem e barboterapia"},
            {"id_categoria": 3, "nome": "Cuidados", "descricao": "Tratamentos e sobrancelha"},
        ]
        self.servicos = [
            {"id_servico": 1, "id_categoria": 1, "nome": "Corte tradicional", "categoria": "Cabelo", "preco": 40.0, "duracao_minutos": 30, "ativo": "S"},
            {"id_servico": 2, "id_categoria": 1, "nome": "Corte degrade", "categoria": "Cabelo", "preco": 50.0, "duracao_minutos": 40, "ativo": "S"},
            {"id_servico": 3, "id_categoria": 2, "nome": "Barba completa", "categoria": "Barba", "preco": 30.0, "duracao_minutos": 20, "ativo": "S"},
            {"id_servico": 4, "id_categoria": 3, "nome": "Sobrancelha", "categoria": "Cuidados", "preco": 15.0, "duracao_minutos": 10, "ativo": "S"},
            {"id_servico": 5, "id_categoria": 3, "nome": "Hidratacao", "categoria": "Cuidados", "preco": 25.0, "duracao_minutos": 20, "ativo": "S"},
            {"id_servico": 6, "id_categoria": 1, "nome": "Acabamento", "categoria": "Cabelo", "preco": 20.0, "duracao_minutos": 15, "ativo": "S"},
            {"id_servico": 7, "id_categoria": 1, "nome": "Coloracao descontinuada", "categoria": "Cabelo", "preco": 80.0, "duracao_minutos": 60, "ativo": "N"},
        ]
        seed_ag = [
            (1, 1, base - timedelta(days=1) + timedelta(hours=9), [1, 3], "CONCLUIDO", 5.0, "PIX"),
            (2, 2, base - timedelta(days=1) + timedelta(hours=10), [2, 4], "CONCLUIDO", 0.0, "DINHEIRO"),
            (3, 3, base - timedelta(days=1) + timedelta(hours=11), [1, 5], "CONCLUIDO", 5.0, "CARTAO_DEBITO"),
            (4, 1, base + timedelta(hours=9), [2, 3], "EM_ANDAMENTO", 0.0, None),
            (5, 1, base + timedelta(hours=10), [1, 4], "AGENDADO", 0.0, None),
            (6, 2, base + timedelta(hours=9), [1, 3], "AGENDADO", 0.0, None),
            (7, 3, base + timedelta(hours=14), [2], "CANCELADO", 0.0, None),
            (8, 3, base + timedelta(hours=14), [1, 4], "AGENDADO", 0.0, None),
            (9, 2, base + timedelta(hours=11), [6], "CANCELADO", 0.0, None),
            (10, 3, base + timedelta(hours=15), [5, 6], "AGENDADO", 0.0, None),
            (1, 1, datetime(2026, 12, 8, 10, 0), [2, 3], "AGENDADO", 0.0, None),
            (3, 2, datetime(2026, 12, 8, 15, 0), [1, 5], "AGENDADO", 0.0, None),
            (6, 3, datetime(2026, 12, 10, 14, 0), [3, 4], "AGENDADO", 0.0, None),
            (9, 1, datetime(2026, 12, 12, 11, 0), [1], "AGENDADO", 0.0, None),
        ]
        self.agendamentos: list[dict[str, Any]] = []
        self.itens: list[dict[str, Any]] = []
        self.pagamentos: list[dict[str, Any]] = []
        self.logs: list[dict[str, Any]] = []
        self._next_ag = 1
        self._next_pag = 1
        self._next_log = 1

        srv_map = {s["id_servico"]: s for s in self.servicos}
        for cid, bid, inicio, sids, status, desc, forma in seed_ag:
            mins = sum(srv_map[sid]["duracao_minutos"] for sid in sids)
            total = sum(srv_map[sid]["preco"] for sid in sids)
            fim = inicio + timedelta(minutes=mins)
            ag_id = self._next_ag
            self._next_ag += 1
            self.agendamentos.append(
                {
                    "id_agendamento": ag_id,
                    "id_cliente": cid,
                    "id_barbeiro": bid,
                    "inicio": inicio,
                    "fim": fim,
                    "status": status,
                    "observacoes": "Massa ficticia CP2",
                }
            )
            for sid in sids:
                self.itens.append(
                    {
                        "id_agendamento": ag_id,
                        "id_servico": sid,
                        "preco_cobrado": srv_map[sid]["preco"],
                    }
                )
            if status == "CONCLUIDO":
                self.pagamentos.append(
                    {
                        "id_pagamento": self._next_pag,
                        "id_agendamento": ag_id,
                        "valor_bruto": total,
                        "valor_desconto": desc,
                        "valor_pago": round(total - desc, 2),
                        "forma_pagamento": forma,
                        "data_pagamento": fim,
                    }
                )
                self._next_pag += 1

    def _add_log(self, tabela: str, operacao: str, detalhes: str) -> int:
        lid = self._next_log
        self._next_log += 1
        self.logs.insert(
            0,
            {
                "id_log": lid,
                "tabela": tabela,
                "operacao": operacao,
                "usuario_oracle": "DEMO_LOCAL",
                "data_hora": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
                "detalhes": detalhes[:500],
            },
        )
        return lid

    def _fail(self, code: int, msg: str, origem: str) -> None:
        lid = self._add_log("ERRO_PLSQL", "INSERT", f"[{origem}] SQLCODE={code} - {msg}")
        raise BarbeariaBusinessError(
            message=msg,
            ora_code=f"ORA-{abs(code):05d}",
            code=code,
            id_log=lid,
            rotina=origem,
        )

    def fetch_dashboard(self) -> dict[str, Any]:
        cli_map = {c["id_cliente"]: c for c in self.clientes}
        barb_map = {b["id_barbeiro"]: b for b in self.barbeiros}
        srv_map = {s["id_servico"]: s for s in self.servicos}
        pag_map = {p["id_agendamento"]: p for p in self.pagamentos}

        agenda = []
        for ag in sorted(
            self.agendamentos,
            key=lambda x: (x["inicio"].date(), x["inicio"].time(), x["id_agendamento"]),
            reverse=True,
        ):
            ag_itens = [it for it in self.itens if it["id_agendamento"] == ag["id_agendamento"]]
            srv_names = sorted(srv_map[it["id_servico"]]["nome"] for it in ag_itens)
            previsto = round(sum(it["preco_cobrado"] for it in ag_itens), 2)
            pag = pag_map.get(ag["id_agendamento"])
            c = cli_map[ag["id_cliente"]]
            b = barb_map[ag["id_barbeiro"]]
            agenda.append(
                {
                    "id_agendamento": ag["id_agendamento"],
                    "data_formatada": ag["inicio"].strftime("%d/%m/%Y"),
                    "hora_inicio": ag["inicio"].strftime("%H:%M"),
                    "hora_fim": ag["fim"].strftime("%H:%M"),
                    "duracao_minutos": int((ag["fim"] - ag["inicio"]).total_seconds() // 60),
                    "status": ag["status"],
                    "id_cliente": c["id_cliente"],
                    "cliente_nome": c["nome"],
                    "cliente_telefone": c["telefone"],
                    "id_barbeiro": b["id_barbeiro"],
                    "barbeiro_nome": b["nome"],
                    "servicos_resumo": " + ".join(srv_names),
                    "valor_previsto": previsto,
                    "valor_desconto": pag["valor_desconto"] if pag else None,
                    "valor_pago": pag["valor_pago"] if pag else None,
                    "forma_pagamento": pag["forma_pagamento"] if pag else None,
                    "observacoes": ag["observacoes"],
                }
            )

        faturamento = []
        for b in self.barbeiros:
            ags_b = {
                ag["id_agendamento"]
                for ag in self.agendamentos
                if ag["id_barbeiro"] == b["id_barbeiro"] and ag["status"] == "CONCLUIDO"
            }
            pags_b = [p for p in self.pagamentos if p["id_agendamento"] in ags_b]
            if not pags_b:
                faturamento.append(
                    {
                        "id_barbeiro": b["id_barbeiro"],
                        "barbeiro_nome": b["nome"],
                        "ativo": b["ativo"],
                        "percentual_comissao": b["percentual_comissao"],
                        "competencia_mes": "SEM_MOV",
                        "qtd_atendimentos_pagos": 0,
                        "total_bruto": 0.0,
                        "total_descontos": 0.0,
                        "total_liquido": 0.0,
                        "comissao_calculada": 0.0,
                    }
                )
            else:
                by_comp: dict[str, list[dict[str, Any]]] = {}
                for p in pags_b:
                    comp = p["data_pagamento"].strftime("%Y-%m")
                    by_comp.setdefault(comp, []).append(p)
                for comp, plist in by_comp.items():
                    bruto = round(sum(p["valor_bruto"] for p in plist), 2)
                    desc = round(sum(p["valor_desconto"] for p in plist), 2)
                    liq = round(sum(p["valor_pago"] for p in plist), 2)
                    com = round(liq * (b["percentual_comissao"] / 100.0), 2)
                    faturamento.append(
                        {
                            "id_barbeiro": b["id_barbeiro"],
                            "barbeiro_nome": b["nome"],
                            "ativo": b["ativo"],
                            "percentual_comissao": b["percentual_comissao"],
                            "competencia_mes": comp,
                            "qtd_atendimentos_pagos": len(plist),
                            "total_bruto": bruto,
                            "total_descontos": desc,
                            "total_liquido": liq,
                            "comissao_calculada": com,
                        }
                    )
        faturamento.sort(key=lambda x: (-x["total_liquido"], x["barbeiro_nome"]))

        pag_forma: dict[str, dict[str, Any]] = {}
        for p in self.pagamentos:
            f = p["forma_pagamento"]
            entry = pag_forma.setdefault(f, {"forma_pagamento": f, "qtd": 0, "total_pago": 0.0})
            entry["qtd"] += 1
            entry["total_pago"] = round(entry["total_pago"] + p["valor_pago"], 2)

        kpis = {
            "total_agendamentos": len(self.agendamentos),
            "agendamentos_abertos": sum(
                1 for a in self.agendamentos if a["status"] in ("AGENDADO", "EM_ANDAMENTO")
            ),
            "agendamentos_concluidos": sum(
                1 for a in self.agendamentos if a["status"] == "CONCLUIDO"
            ),
            "faturamento_liquido": round(sum(p["valor_pago"] for p in self.pagamentos), 2),
            "total_logs": len(self.logs),
        }

        return {
            "kpis": kpis,
            "agenda": agenda,
            "clientes": sorted(copy.deepcopy(self.clientes), key=lambda x: x["nome"]),
            "barbeiros": sorted(copy.deepcopy(self.barbeiros), key=lambda x: x["nome"]),
            "categorias": copy.deepcopy(self.categorias),
            "servicos": sorted(
                copy.deepcopy(self.servicos), key=lambda x: (x["categoria"], x["nome"])
            ),
            "faturamento": faturamento,
            "logs": copy.deepcopy(self.logs[:50]),
            "pagamentos_por_forma": sorted(
                pag_forma.values(), key=lambda x: x["total_pago"], reverse=True
            ),
        }

    def calcular_total(self, id_agendamento: int) -> float:
        ag = next((a for a in self.agendamentos if a["id_agendamento"] == id_agendamento), None)
        if not ag:
            self._fail(-20011, "Agendamento inexistente.", "FNC_CALCULAR_TOTAL_AGENDAMENTO")
        its = [i for i in self.itens if i["id_agendamento"] == id_agendamento]
        if not its:
            self._fail(-20012, "Agendamento sem itens.", "FNC_CALCULAR_TOTAL_AGENDAMENTO")
        return round(sum(i["preco_cobrado"] for i in its), 2)

    def calcular_comissao(self, id_barbeiro: int, mes: int, ano: int) -> float:
        if mes < 1 or mes > 12:
            self._fail(-20018, "Mes invalido: informe inteiro entre 1 e 12.", "FNC_CALCULAR_COMISSAO_BARBEIRO")
        if ano < 2000 or ano > 2100:
            self._fail(-20018, "Ano invalido: informe inteiro entre 2000 e 2100.", "FNC_CALCULAR_COMISSAO_BARBEIRO")
        b = next((x for x in self.barbeiros if x["id_barbeiro"] == id_barbeiro), None)
        if not b:
            self._fail(-20004, "Barbeiro inexistente.", "FNC_CALCULAR_COMISSAO_BARBEIRO")
        assert b is not None
        ags = {
            a["id_agendamento"]
            for a in self.agendamentos
            if a["id_barbeiro"] == id_barbeiro and a["status"] == "CONCLUIDO"
        }
        total_liq = sum(
            p["valor_pago"]
            for p in self.pagamentos
            if p["id_agendamento"] in ags
            and p["data_pagamento"].month == mes
            and p["data_pagamento"].year == ano
        )
        return round(total_liq * (b["percentual_comissao"] / 100.0), 2)

    def criar_agendamento(
        self,
        id_cliente: int | None,
        id_barbeiro: int | None,
        inicio_dt: datetime,
        servicos: list[int],
        observacoes: str | None = None,
    ) -> dict[str, Any]:
        if id_cliente is None or id_barbeiro is None or inicio_dt is None:
            self._fail(-20002, "Informe cliente, barbeiro e inicio.", "PRC_CRIAR_AGENDAMENTO")
        if not servicos:
            self._fail(-20006, "Informe ao menos um servico.", "PRC_CRIAR_AGENDAMENTO")
        if not any(c["id_cliente"] == id_cliente for c in self.clientes):
            self._fail(-20003, "Cliente inexistente.", "PRC_CRIAR_AGENDAMENTO")
        b = next((x for x in self.barbeiros if x["id_barbeiro"] == id_barbeiro), None)
        if not b:
            self._fail(-20004, "Barbeiro inexistente.", "PRC_CRIAR_AGENDAMENTO")
        assert b is not None
        if b["ativo"] != "S":
            self._fail(-20005, "Barbeiro inativo.", "PRC_CRIAR_AGENDAMENTO")
        if len(set(servicos)) != len(servicos):
            self._fail(-20010, "Servico repetido na colecao.", "PRC_CRIAR_AGENDAMENTO")

        srv_map = {s["id_servico"]: s for s in self.servicos}
        minutos = 0
        for sid in servicos:
            s = srv_map.get(sid)
            if not s:
                self._fail(-20008, f"Servico inexistente: {sid}", "PRC_CRIAR_AGENDAMENTO")
            assert s is not None
            if s["ativo"] != "S":
                self._fail(-20009, f"Servico inativo: {sid}", "PRC_CRIAR_AGENDAMENTO")
            minutos += s["duracao_minutos"]

        fim = inicio_dt + timedelta(minutes=minutos)
        for ag in self.agendamentos:
            if (
                ag["id_barbeiro"] == id_barbeiro
                and ag["status"] != "CANCELADO"
                and inicio_dt < ag["fim"]
                and fim > ag["inicio"]
            ):
                self._fail(-20001, "Horario indisponivel para este barbeiro.", "PRC_CRIAR_AGENDAMENTO")

        new_id = self._next_ag
        self._next_ag += 1
        self.agendamentos.append(
            {
                "id_agendamento": new_id,
                "id_cliente": id_cliente,
                "id_barbeiro": id_barbeiro,
                "inicio": inicio_dt,
                "fim": fim,
                "status": "AGENDADO",
                "observacoes": observacoes.strip() if observacoes and observacoes.strip() else None,
            }
        )
        for sid in servicos:
            self.itens.append(
                {
                    "id_agendamento": new_id,
                    "id_servico": sid,
                    "preco_cobrado": srv_map[sid]["preco"],
                }
            )
        self._add_log(
            "TB_AGENDAMENTO",
            "INSERT",
            f"Agendamento ID={new_id} criado (cliente={id_cliente}, barbeiro={id_barbeiro}, "
            f"inicio={inicio_dt.strftime('%Y-%m-%d %H:%M')}, status=AGENDADO)",
        )
        return {"id_agendamento": new_id, "total": self.calcular_total(new_id)}

    def iniciar_atendimento(self, id_agendamento: int) -> None:
        ag = next((a for a in self.agendamentos if a["id_agendamento"] == id_agendamento), None)
        if not ag:
            self._fail(-20011, "Agendamento inexistente.", "PKG_BARBEARIA.PRC_INICIAR_ATENDIMENTO")
        assert ag is not None
        if ag["status"] != "AGENDADO":
            self._fail(
                -20019,
                "Somente agendamentos com status AGENDADO podem ser iniciados.",
                "PKG_BARBEARIA.PRC_INICIAR_ATENDIMENTO",
            )
        old = ag["status"]
        ag["status"] = "EM_ANDAMENTO"
        self._add_log(
            "TB_AGENDAMENTO",
            "UPDATE",
            f"Agendamento ID={id_agendamento} alterado (status: {old} -> EM_ANDAMENTO)",
        )

    def cancelar_atendimento(self, id_agendamento: int, motivo: str | None = None) -> None:
        ag = next((a for a in self.agendamentos if a["id_agendamento"] == id_agendamento), None)
        if not ag:
            self._fail(-20011, "Agendamento inexistente.", "PKG_BARBEARIA.PRC_CANCELAR_ATENDIMENTO")
        assert ag is not None
        if ag["status"] not in ("AGENDADO", "EM_ANDAMENTO"):
            self._fail(
                -20020,
                "Nao e possivel cancelar atendimento ja concluido ou cancelado.",
                "PKG_BARBEARIA.PRC_CANCELAR_ATENDIMENTO",
            )
        old = ag["status"]
        ag["status"] = "CANCELADO"
        if motivo and motivo.strip():
            prev = ag.get("observacoes")
            ag["observacoes"] = (f"{prev} | Cancelado: {motivo.strip()}" if prev else f"Cancelado: {motivo.strip()}")[:255]
        self._add_log(
            "TB_AGENDAMENTO",
            "UPDATE",
            f"Agendamento ID={id_agendamento} alterado (status: {old} -> CANCELADO)",
        )

    def concluir_atendimento(
        self, id_agendamento: int, desconto: float, forma_pagamento: str
    ) -> float:
        ag = next((a for a in self.agendamentos if a["id_agendamento"] == id_agendamento), None)
        if not ag:
            self._fail(-20011, "Agendamento inexistente.", "PRC_CONCLUIR_ATENDIMENTO")
        assert ag is not None
        if ag["status"] not in ("AGENDADO", "EM_ANDAMENTO"):
            self._fail(
                -20013,
                "Somente agendado ou em andamento pode ser concluido.",
                "PRC_CONCLUIR_ATENDIMENTO",
            )
        if any(p["id_agendamento"] == id_agendamento for p in self.pagamentos):
            self._fail(-20014, "Agendamento ja possui pagamento.", "PRC_CONCLUIR_ATENDIMENTO")
        bruto = self.calcular_total(id_agendamento)
        if desconto is None or desconto < 0 or desconto >= bruto:
            self._fail(
                -20015,
                "Desconto deve ser informado, nao negativo e menor que o bruto.",
                "PRC_CONCLUIR_ATENDIMENTO",
            )
        desconto_r = round(float(desconto), 2)
        liquido = round(bruto - desconto_r, 2)
        if liquido <= 0:
            self._fail(
                -20015,
                "Desconto arredondado deve manter o valor pago positivo.",
                "PRC_CONCLUIR_ATENDIMENTO",
            )
        forma = (forma_pagamento or "").strip().upper()
        if forma not in ("PIX", "DINHEIRO", "CARTAO_DEBITO", "CARTAO_CREDITO"):
            self._fail(-20016, "Forma de pagamento invalida ou nula.", "PRC_CONCLUIR_ATENDIMENTO")

        pid = self._next_pag
        self._next_pag += 1
        self.pagamentos.append(
            {
                "id_pagamento": pid,
                "id_agendamento": id_agendamento,
                "valor_bruto": bruto,
                "valor_desconto": desconto_r,
                "valor_pago": liquido,
                "forma_pagamento": forma,
                "data_pagamento": datetime.now(),
            }
        )
        old = ag["status"]
        ag["status"] = "CONCLUIDO"
        self._add_log(
            "TB_PAGAMENTO",
            "INSERT",
            f"Pagamento ID={pid} (agendamento={id_agendamento}, bruto={bruto}, desconto={desconto_r}, pago={liquido}, forma={forma})",
        )
        self._add_log(
            "TB_AGENDAMENTO",
            "UPDATE",
            f"Agendamento ID={id_agendamento} alterado (status: {old} -> CONCLUIDO)",
        )
        return liquido

    def cadastrar_cliente(
        self, nome: str, telefone: str, email: str | None = None, cpf: str | None = None
    ) -> int:
        nome_c = nome.strip()
        tel_c = telefone.strip()
        email_c = email.strip() if email and email.strip() else None
        cpf_c = cpf.strip() if cpf and cpf.strip() else None
        if not nome_c or not tel_c:
            self._fail(-1400, "Nome e telefone sao obrigatorios.", "INSERT TB_CLIENTE")
        if any(c["telefone"] == tel_c for c in self.clientes):
            self._fail(-1, "restricao exclusiva (UK_CLIENTE_TELEFONE) violada.", "INSERT TB_CLIENTE")
        if email_c and any(c["email"] == email_c for c in self.clientes):
            self._fail(-1, "restricao exclusiva (UK_CLIENTE_EMAIL) violada.", "INSERT TB_CLIENTE")
        if cpf_c and any(c["cpf"] == cpf_c for c in self.clientes):
            self._fail(-1, "restricao exclusiva (UK_CLIENTE_CPF) violada.", "INSERT TB_CLIENTE")
        cid = max((c["id_cliente"] for c in self.clientes), default=0) + 1
        self.clientes.append(
            {
                "id_cliente": cid,
                "nome": nome_c,
                "telefone": tel_c,
                "email": email_c,
                "cpf": cpf_c,
            }
        )
        return cid

    def atualizar_cliente(
        self, id_cliente: int, nome: str, telefone: str, email: str | None = None, cpf: str | None = None
    ) -> None:
        cli = next((c for c in self.clientes if c["id_cliente"] == id_cliente), None)
        if not cli:
            self._fail(-1403, "Cliente nao encontrado.", "UPDATE TB_CLIENTE")
        assert cli is not None
        nome_c = nome.strip()
        tel_c = telefone.strip()
        email_c = email.strip() if email and email.strip() else None
        cpf_c = cpf.strip() if cpf and cpf.strip() else None
        if not nome_c or not tel_c:
            self._fail(-1400, "Nome e telefone sao obrigatorios.", "UPDATE TB_CLIENTE")
        if any(c["id_cliente"] != id_cliente and c["telefone"] == tel_c for c in self.clientes):
            self._fail(-1, "restricao exclusiva (UK_CLIENTE_TELEFONE) violada.", "UPDATE TB_CLIENTE")
        if email_c and any(c["id_cliente"] != id_cliente and c["email"] == email_c for c in self.clientes):
            self._fail(-1, "restricao exclusiva (UK_CLIENTE_EMAIL) violada.", "UPDATE TB_CLIENTE")
        if cpf_c and any(c["id_cliente"] != id_cliente and c["cpf"] == cpf_c for c in self.clientes):
            self._fail(-1, "restricao exclusiva (UK_CLIENTE_CPF) violada.", "UPDATE TB_CLIENTE")
        cli["nome"] = nome_c
        cli["telefone"] = tel_c
        cli["email"] = email_c
        cli["cpf"] = cpf_c

    def cadastrar_barbeiro(
        self, nome: str, telefone: str, percentual_comissao: float, ativo: str = "S"
    ) -> int:
        nome_b = nome.strip()
        tel_b = telefone.strip()
        com = float(percentual_comissao)
        if not nome_b or not tel_b:
            self._fail(-1400, "Nome e telefone sao obrigatorios.", "INSERT TB_BARBEIRO")
        if com < 0 or com > 100:
            self._fail(-2290, "Comissao deve estar entre 0% e 100%.", "INSERT TB_BARBEIRO")
        bid = max((b["id_barbeiro"] for b in self.barbeiros), default=0) + 1
        self.barbeiros.append(
            {
                "id_barbeiro": bid,
                "nome": nome_b,
                "telefone": tel_b,
                "percentual_comissao": com,
                "ativo": "N" if ativo == "N" else "S",
            }
        )
        return bid

    def atualizar_barbeiro(
        self, id_barbeiro: int, percentual_comissao: float, ativo: str
    ) -> None:
        b = next((x for x in self.barbeiros if x["id_barbeiro"] == id_barbeiro), None)
        if not b:
            self._fail(-1403, "Barbeiro nao encontrado.", "UPDATE TB_BARBEIRO")
        assert b is not None
        com = float(percentual_comissao)
        if com < 0 or com > 100:
            self._fail(-2290, "Comissao deve estar entre 0% e 100%.", "UPDATE TB_BARBEIRO")
        b["percentual_comissao"] = com
        b["ativo"] = "N" if ativo == "N" else "S"

    def cadastrar_servico(
        self, id_categoria: int, nome: str, preco: float, duracao_minutos: int, ativo: str = "S"
    ) -> int:
        cat = next((c for c in self.categorias if c["id_categoria"] == id_categoria), None)
        nome_s = nome.strip()
        p = float(preco)
        d = int(duracao_minutos)
        if not cat or not nome_s:
            self._fail(-1400, "Categoria e nome do servico sao obrigatorios.", "INSERT TB_SERVICO")
        if any(s["nome"].lower() == nome_s.lower() for s in self.servicos):
            self._fail(-1, "restricao exclusiva (UK_SERVICO_NOME) violada.", "INSERT TB_SERVICO")
        if p <= 0 or d <= 0:
            self._fail(-2290, "Preco e duracao devem ser maiores que zero.", "INSERT TB_SERVICO")
        sid = max((s["id_servico"] for s in self.servicos), default=0) + 1
        self.servicos.append(
            {
                "id_servico": sid,
                "id_categoria": id_categoria,
                "nome": nome_s,
                "categoria": cat["nome"],
                "preco": p,
                "duracao_minutos": d,
                "ativo": "N" if ativo == "N" else "S",
            }
        )
        return sid

    def atualizar_servico(
        self, id_servico: int, preco: float, duracao_minutos: int, ativo: str
    ) -> None:
        s = next((x for x in self.servicos if x["id_servico"] == id_servico), None)
        if not s:
            self._fail(-1403, "Servico nao encontrado.", "UPDATE TB_SERVICO")
        assert s is not None
        p = float(preco)
        d = int(duracao_minutos)
        if p <= 0 or d <= 0:
            self._fail(-2290, "Preco e duracao devem ser maiores que zero.", "UPDATE TB_SERVICO")
        s["preco"] = p
        s["duracao_minutos"] = d
        s["ativo"] = "N" if ativo == "N" else "S"

    def executar_consulta(self, qid: str) -> dict[str, Any]:
        qinfo = ANALYTICAL_QUERIES[qid]
        cli_map = {c["id_cliente"]: c for c in self.clientes}
        barb_map = {b["id_barbeiro"]: b for b in self.barbeiros}
        ag_map = {a["id_agendamento"]: a for a in self.agendamentos}

        rows: list[dict[str, Any]] = []
        if qid == "q1_faturamento_pagamento":
            grp: dict[tuple[str, str], list[dict[str, Any]]] = {}
            for p in self.pagamentos:
                ag = ag_map[p["id_agendamento"]]
                if ag["status"] != "CONCLUIDO":
                    continue
                key = (barb_map[ag["id_barbeiro"]]["nome"], p["forma_pagamento"])
                grp.setdefault(key, []).append(p)
            for (b_nome, forma), plist in grp.items():
                liq = round(sum(x["valor_pago"] for x in plist), 2)
                if liq > 0:
                    rows.append(
                        {
                            "barbeiro": b_nome,
                            "forma_pagamento": forma,
                            "qtd_pagamentos": len(plist),
                            "faturamento_bruto": round(sum(x["valor_bruto"] for x in plist), 2),
                            "descontos": round(sum(x["valor_desconto"] for x in plist), 2),
                            "faturamento_liquido": liq,
                            "ticket_medio": round(liq / len(plist), 2),
                        }
                    )
            rows.sort(key=lambda r: (-r["faturamento_liquido"], r["barbeiro"]))

        elif qid == "q2_desempenho_servicos":
            for s in self.servicos:
                movs = [
                    it
                    for it in self.itens
                    if it["id_servico"] == s["id_servico"]
                    and ag_map[it["id_agendamento"]]["status"] != "CANCELADO"
                ]
                qtd = len(movs)
                rec = round(sum(m["preco_cobrado"] for m in movs), 2)
                rows.append(
                    {
                        "categoria": s["categoria"],
                        "servico": s["nome"],
                        "ativo": s["ativo"],
                        "preco_catalogo": s["preco"],
                        "qtd_contratacoes": qtd,
                        "receita_historica": rec,
                        "preco_medio_cobrado": round(rec / qtd, 2) if qtd else 0.0,
                    }
                )
            rows.sort(key=lambda r: (-r["qtd_contratacoes"], -r["receita_historica"], r["servico"]))

        elif qid == "q3_clientes_acima_media":
            media = (
                round(sum(p["valor_pago"] for p in self.pagamentos) / len(self.pagamentos), 2)
                if self.pagamentos
                else 0.0
            )
            by_cli: dict[int, list[dict[str, Any]]] = {}
            for p in self.pagamentos:
                ag = ag_map[p["id_agendamento"]]
                if ag["status"] == "CONCLUIDO":
                    by_cli.setdefault(ag["id_cliente"], []).append(p)
            for cid, plist in by_cli.items():
                tot = round(sum(x["valor_pago"] for x in plist), 2)
                if tot >= media:
                    c = cli_map[cid]
                    rows.append(
                        {
                            "id_cliente": cid,
                            "cliente": c["nome"],
                            "telefone": c["telefone"],
                            "atendimentos_concluidos": len(plist),
                            "total_gasto": tot,
                            "media_geral": media,
                        }
                    )
            rows.sort(key=lambda r: (-r["total_gasto"], r["cliente"]))

        elif qid == "q4_clientes_sem_agenda_futura":
            for c in sorted(self.clientes, key=lambda x: x["nome"]):
                ags_c = [a for a in self.agendamentos if a["id_cliente"] == c["id_cliente"]]
                if not any(a["status"] in ("AGENDADO", "EM_ANDAMENTO") for a in ags_c):
                    ult = max((a["inicio"] for a in ags_c), default=None)
                    rows.append(
                        {
                            "id_cliente": c["id_cliente"],
                            "cliente": c["nome"],
                            "telefone": c["telefone"],
                            "email": c["email"],
                            "ultimo_agendamento": ult.strftime("%Y-%m-%d %H:%M") if ult else None,
                        }
                    )

        elif qid == "q5_receita_realizada_vs_cancelada":
            real_map: dict[str, list[float]] = {}
            for p in self.pagamentos:
                ag = ag_map[p["id_agendamento"]]
                if ag["status"] == "CONCLUIDO":
                    b_nome = barb_map[ag["id_barbeiro"]]["nome"]
                    real_map.setdefault(b_nome, []).append(p["valor_pago"])
            for b_nome, vals in real_map.items():
                rows.append(
                    {
                        "tipo_movimento": "RECEITA_REALIZADA",
                        "barbeiro": b_nome,
                        "qtd_agendamentos": len(vals),
                        "valor_total": round(sum(vals), 2),
                    }
                )
            canc_map: dict[str, list[float]] = {}
            for ag in self.agendamentos:
                if ag["status"] == "CANCELADO":
                    b_nome = barb_map[ag["id_barbeiro"]]["nome"]
                    tot_ag = sum(
                        it["preco_cobrado"]
                        for it in self.itens
                        if it["id_agendamento"] == ag["id_agendamento"]
                    )
                    canc_map.setdefault(b_nome, []).append(tot_ag)
            for b_nome, vals in canc_map.items():
                rows.append(
                    {
                        "tipo_movimento": "RECEITA_CANCELADA_PREVISTA",
                        "barbeiro": b_nome,
                        "qtd_agendamentos": len(vals),
                        "valor_total": round(sum(vals), 2),
                    }
                )
            rows.sort(key=lambda r: (r["barbeiro"], r["tipo_movimento"]))

        cols = list(rows[0].keys()) if rows else []
        return {
            "titulo": qinfo["titulo"],
            "tecnica": qinfo["tecnica"],
            "sql": qinfo["sql"].strip(),
            "columns": cols,
            "rows": rows,
        }

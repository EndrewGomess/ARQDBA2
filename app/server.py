"""Servidor Web e API REST da Barbearia ARQDBA2 (Python stdlib + python-oracledb)."""

from __future__ import annotations

import json
import mimetypes
import os
import sys
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import oracledb

from db import APP_DIR, OracleConfig, fetch_all_dicts, get_connection, parse_oracle_error


STATIC_DIR = APP_DIR / "static"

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


def log_error_autonomo(origem: str, err_info: dict[str, Any]) -> int | None:
    """Grava erro no log autonomo via PKG_BARBEARIA.PRC_REGISTRAR_ERRO_LOG."""
    try:
        with get_connection() as log_conn:
            with log_conn.cursor() as cur:
                out_log = cur.var(int)
                cur.callproc(
                    "PKG_BARBEARIA.PRC_REGISTRAR_ERRO_LOG",
                    [origem, int(err_info.get("code") or -1), err_info.get("message", ""), out_log],
                )
                return out_log.getvalue()
    except Exception:
        return None


class BarbeariaHandler(BaseHTTPRequestHandler):
    server_version = "BarbeariaARQDBA2/1.0"

    def log_message(self, format: str, *args: Any) -> None:
        # Log HTTP enxuto no console
        sys.stderr.write(f"[HTTP] {self.address_string()} - {format % args}\n")

    def send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw) if raw.strip() else {}

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path in ("/", "/index.html", "/prototipo", "/prototipo.html"):
            proto_path = STATIC_DIR / "prototipo.html"
            data = proto_path.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        if path.startswith("/static/"):
            rel = path[len("/static/"):]
            target = (STATIC_DIR / rel).resolve()
            if not str(target).startswith(str(STATIC_DIR.resolve())) or not target.is_file():
                self.send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "Arquivo estatico nao encontrado."})
                return
            mime, _ = mimetypes.guess_type(str(target))
            data = target.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", mime or "application/octet-stream")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        if not path.startswith("/api/"):
            self.send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "Rota nao encontrada."})
            return

        try:
            with get_connection() as conn:
                if path == "/api/health":
                    with conn.cursor() as cur:
                        cur.execute("SELECT USER FROM DUAL")
                        user = cur.fetchone()[0]
                        cur.execute("SELECT COUNT(*) FROM USER_OBJECTS WHERE status = 'VALID'")
                        valid_objs = cur.fetchone()[0]
                    self.send_json(
                        HTTPStatus.OK,
                        {
                            "ok": True,
                            "oracle_version": conn.version,
                            "schema": user,
                            "valid_objects": valid_objs,
                        },
                    )
                    return

                if path == "/api/dashboard":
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

                        cur.execute("SELECT id_barbeiro, nome, telefone, percentual_comissao, ativo FROM TB_BARBEIRO ORDER BY nome")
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
                            SELECT forma_pagamento, COUNT(*) AS qtd, NVL(SUM(valor_pago), 0) AS total_pago
                              FROM TB_PAGAMENTO
                             GROUP BY forma_pagamento
                             ORDER BY total_pago DESC
                            """
                        )
                        pagamentos_por_forma = fetch_all_dicts(cur)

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

                    self.send_json(
                        HTTPStatus.OK,
                        {
                            "ok": True,
                            "kpis": kpis,
                            "agenda": agenda,
                            "clientes": clientes,
                            "barbeiros": barbeiros,
                            "categorias": categorias,
                            "servicos": servicos,
                            "faturamento": faturamento,
                            "pagamentos_por_forma": pagamentos_por_forma,
                            "logs": logs,
                            "consultas": [
                                {"id": k, "titulo": v["titulo"], "tecnica": v["tecnica"]}
                                for k, v in ANALYTICAL_QUERIES.items()
                            ],
                        },
                    )
                    return

                if path == "/api/total-agendamento":
                    id_ag = int(qs.get("id", ["0"])[0])
                    with conn.cursor() as cur:
                        total = cur.callfunc("FNC_CALCULAR_TOTAL_AGENDAMENTO", float, [id_ag])
                    self.send_json(
                        HTTPStatus.OK,
                        {
                            "ok": True,
                            "id_agendamento": id_ag,
                            "total": total,
                            "rotina": "FNC_CALCULAR_TOTAL_AGENDAMENTO",
                        },
                    )
                    return

                if path == "/api/comissao":
                    id_b = int(qs.get("id_barbeiro", ["0"])[0])
                    mes = int(qs.get("mes", ["0"])[0])
                    ano = int(qs.get("ano", ["0"])[0])
                    with conn.cursor() as cur:
                        comissao = cur.callfunc("FNC_CALCULAR_COMISSAO_BARBEIRO", float, [id_b, mes, ano])
                    self.send_json(
                        HTTPStatus.OK,
                        {
                            "ok": True,
                            "id_barbeiro": id_b,
                            "mes": mes,
                            "ano": ano,
                            "comissao": comissao,
                            "rotina": "FNC_CALCULAR_COMISSAO_BARBEIRO",
                        },
                    )
                    return

                if path == "/api/consulta":
                    qid = qs.get("id", [""])[0]
                    qinfo = ANALYTICAL_QUERIES.get(qid)
                    if not qinfo:
                        self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "Consulta desconhecida."})
                        return
                    with conn.cursor() as cur:
                        cur.execute(qinfo["sql"])
                        rows = fetch_all_dicts(cur)
                        cols = [c[0].lower() for c in cur.description] if cur.description else []
                    self.send_json(
                        HTTPStatus.OK,
                        {
                            "ok": True,
                            "titulo": qinfo["titulo"],
                            "tecnica": qinfo["tecnica"],
                            "columns": cols,
                            "rows": rows,
                        },
                    )
                    return

                self.send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "Endpoint GET desconhecido."})
        except Exception as exc:
            err = parse_oracle_error(exc)
            log_id = log_error_autonomo(f"GET {path}", err)
            self.send_json(
                HTTPStatus.BAD_REQUEST,
                {"ok": False, "error": err["message"], "ora_code": err["ora_code"], "code": err["code"], "id_log": log_id},
            )

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if not path.startswith("/api/"):
            self.send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "Rota nao encontrada."})
            return

        try:
            body = self.read_json_body()
        except Exception as exc:
            self.send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": f"JSON invalido: {exc}"})
            return

        try:
            with get_connection() as conn:
                if path == "/api/agendamentos":
                    id_cliente = body.get("id_cliente")
                    id_barbeiro = body.get("id_barbeiro")
                    inicio_str = body.get("inicio", "")
                    servicos = body.get("servicos") or []
                    obs = body.get("observacoes")

                    inicio_dt = datetime.fromisoformat(inicio_str) if inicio_str else None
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
                                obs,
                            ],
                        )
                        conn.commit()
                        new_id = int(out_id.getvalue())
                        total = cur.callfunc("FNC_CALCULAR_TOTAL_AGENDAMENTO", float, [new_id])
                    self.send_json(
                        HTTPStatus.CREATED,
                        {
                            "ok": True,
                            "id_agendamento": new_id,
                            "total": total,
                            "mensagem": f"Agendamento #{new_id} criado via PRC_CRIAR_AGENDAMENTO e confirmado (COMMIT). Total: R$ {total:.2f}.",
                        },
                    )
                    return

                if path == "/api/agendamentos/iniciar":
                    id_ag = int(body["id_agendamento"])
                    with conn.cursor() as cur:
                        cur.callproc("PKG_BARBEARIA.PRC_INICIAR_ATENDIMENTO", [id_ag])
                        conn.commit()
                    self.send_json(
                        HTTPStatus.OK,
                        {
                            "ok": True,
                            "mensagem": f"Agendamento #{id_ag} iniciado (EM_ANDAMENTO) via PKG_BARBEARIA.PRC_INICIAR_ATENDIMENTO.",
                        },
                    )
                    return

                if path == "/api/agendamentos/cancelar":
                    id_ag = int(body["id_agendamento"])
                    motivo = body.get("motivo")
                    with conn.cursor() as cur:
                        cur.callproc("PKG_BARBEARIA.PRC_CANCELAR_ATENDIMENTO", [id_ag, motivo])
                        conn.commit()
                    self.send_json(
                        HTTPStatus.OK,
                        {
                            "ok": True,
                            "mensagem": f"Agendamento #{id_ag} cancelado via PKG_BARBEARIA.PRC_CANCELAR_ATENDIMENTO.",
                        },
                    )
                    return

                if path == "/api/agendamentos/concluir":
                    id_ag = int(body["id_agendamento"])
                    desconto = float(body.get("desconto", 0))
                    forma = str(body.get("forma_pagamento", ""))
                    with conn.cursor() as cur:
                        out_pago = cur.var(float)
                        cur.callproc("PRC_CONCLUIR_ATENDIMENTO", [id_ag, desconto, forma, out_pago])
                        conn.commit()
                        pago = float(out_pago.getvalue())
                    self.send_json(
                        HTTPStatus.OK,
                        {
                            "ok": True,
                            "valor_pago": pago,
                            "mensagem": f"Atendimento #{id_ag} concluido via PRC_CONCLUIR_ATENDIMENTO! Valor pago (OUT): R$ {pago:.2f}.",
                        },
                    )
                    return

                if path == "/api/clientes":
                    nome = str(body.get("nome", "")).strip()
                    telefone = str(body.get("telefone", "")).strip()
                    email = str(body.get("email", "")).strip() or None
                    cpf = str(body.get("cpf", "")).strip() or None
                    with conn.cursor() as cur:
                        out_id = cur.var(int)
                        cur.execute(
                            """
                            INSERT INTO TB_CLIENTE (nome, telefone, email, cpf)
                            VALUES (:1, :2, :3, :4)
                            RETURNING id_cliente INTO :5
                            """,
                            [nome, telefone, email, cpf, out_id],
                        )
                        conn.commit()
                        new_cid = out_id.getvalue()[0] if isinstance(out_id.getvalue(), list) else out_id.getvalue()
                    self.send_json(
                        HTTPStatus.CREATED,
                        {"ok": True, "id_cliente": new_cid, "mensagem": f"Cliente '{nome}' cadastrado (ID={new_cid})."},
                    )
                    return

                if path == "/api/clientes/atualizar":
                    id_cli = int(body["id_cliente"])
                    nome = str(body.get("nome", "")).strip()
                    telefone = str(body.get("telefone", "")).strip()
                    email = str(body.get("email", "")).strip() or None
                    cpf = str(body.get("cpf", "")).strip() or None
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            UPDATE TB_CLIENTE
                               SET nome = :1, telefone = :2, email = :3, cpf = :4
                             WHERE id_cliente = :5
                            """,
                            [nome, telefone, email, cpf, id_cli],
                        )
                        conn.commit()
                    self.send_json(HTTPStatus.OK, {"ok": True, "mensagem": f"Cliente '{nome}' atualizado."})
                    return

                if path == "/api/barbeiros":
                    nome = str(body.get("nome", "")).strip()
                    telefone = str(body.get("telefone", "")).strip()
                    comissao = float(body.get("percentual_comissao", 30))
                    ativo = "N" if str(body.get("ativo", "S")).upper() == "N" else "S"
                    with conn.cursor() as cur:
                        out_id = cur.var(int)
                        cur.execute(
                            """
                            INSERT INTO TB_BARBEIRO (nome, telefone, percentual_comissao, ativo)
                            VALUES (:1, :2, :3, :4)
                            RETURNING id_barbeiro INTO :5
                            """,
                            [nome, telefone, comissao, ativo, out_id],
                        )
                        conn.commit()
                        new_bid = out_id.getvalue()[0] if isinstance(out_id.getvalue(), list) else out_id.getvalue()
                    self.send_json(HTTPStatus.CREATED, {"ok": True, "id_barbeiro": new_bid, "mensagem": f"Barbeiro '{nome}' cadastrado."})
                    return

                if path == "/api/barbeiros/atualizar":
                    id_b = int(body["id_barbeiro"])
                    comissao = float(body.get("percentual_comissao", 30))
                    ativo = "N" if str(body.get("ativo", "S")).upper() == "N" else "S"
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            UPDATE TB_BARBEIRO
                               SET percentual_comissao = :1, ativo = :2
                             WHERE id_barbeiro = :3
                            """,
                            [comissao, ativo, id_b],
                        )
                        conn.commit()
                    self.send_json(HTTPStatus.OK, {"ok": True, "mensagem": "Dados do barbeiro atualizados."})
                    return

                if path == "/api/servicos":
                    id_cat = int(body["id_categoria"])
                    nome = str(body.get("nome", "")).strip()
                    preco = float(body.get("preco", 0))
                    duracao = int(body.get("duracao_minutos", 30))
                    ativo = "N" if str(body.get("ativo", "S")).upper() == "N" else "S"
                    with conn.cursor() as cur:
                        out_id = cur.var(int)
                        cur.execute(
                            """
                            INSERT INTO TB_SERVICO (id_categoria, nome, preco, duracao_minutos, ativo)
                            VALUES (:1, :2, :3, :4, :5)
                            RETURNING id_servico INTO :6
                            """,
                            [id_cat, nome, preco, duracao, ativo, out_id],
                        )
                        conn.commit()
                        new_sid = out_id.getvalue()[0] if isinstance(out_id.getvalue(), list) else out_id.getvalue()
                    self.send_json(HTTPStatus.CREATED, {"ok": True, "id_servico": new_sid, "mensagem": f"Servico '{nome}' cadastrado."})
                    return

                if path == "/api/servicos/atualizar":
                    id_s = int(body["id_servico"])
                    preco = float(body.get("preco", 0))
                    duracao = int(body.get("duracao_minutos", 30))
                    ativo = "N" if str(body.get("ativo", "S")).upper() == "N" else "S"
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            UPDATE TB_SERVICO
                               SET preco = :1, duracao_minutos = :2, ativo = :3
                             WHERE id_servico = :4
                            """,
                            [preco, duracao, ativo, id_s],
                        )
                        conn.commit()
                    self.send_json(HTTPStatus.OK, {"ok": True, "mensagem": "Servico atualizado no catalogo."})
                    return

                self.send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "Endpoint POST desconhecido."})
        except Exception as exc:
            err = parse_oracle_error(exc)
            log_id = log_error_autonomo(f"POST {path}", err)
            self.send_json(
                HTTPStatus.BAD_REQUEST,
                {
                    "ok": False,
                    "error": err["message"],
                    "ora_code": err["ora_code"],
                    "code": err["code"],
                    "id_log": log_id,
                },
            )


def main() -> int:
    offline_preview = "--offline-preview" in sys.argv
    if not offline_preview:
        try:
            OracleConfig.from_env()
        except Exception as exc:
            print(f"ERRO de configuracao: {exc}", file=sys.stderr)
            return 1

    host = os.environ.get("APP_HOST", "127.0.0.1")
    port = int(os.environ.get("APP_PORT", "8080"))
    httpd = ThreadingHTTPServer((host, port), BarbeariaHandler)
    print(f"Barbearia ARQDBA2 Web App rodando em http://{host}:{port}")
    print(f"Prototipo Booksy-style disponivel em http://{host}:{port}/prototipo")
    print("Pressione Ctrl+C para encerrar.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor encerrado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

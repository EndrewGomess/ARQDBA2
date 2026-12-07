"""Interface CLI e roteiro automatizado de demonstracao ao vivo (ARQDBA2).

Executa no terminal o fluxo completo de agendamento, functions, procedures,
triggers de auditoria, tratamento de excecoes e calculo de comissoes no Oracle.
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timedelta

import oracledb

from db import fetch_all_dicts, get_connection, parse_oracle_error


def header(title: str) -> None:
    print("\n" + "=" * 76)
    print(f" {title}")
    print("=" * 76)


def show_overview(conn: oracledb.Connection) -> None:
    header("1. VISAO GERAL DO BANCO (VW_AGENDA_DO_DIA & VW_FATURAMENTO_MENSAL_BARBEIRO)")
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id_agendamento, data_formatada, hora_inicio, hora_fim, status,
                   cliente_nome, barbeiro_nome, valor_previsto, valor_pago
              FROM VW_AGENDA_DO_DIA
             ORDER BY data_agenda, hora_inicio, id_agendamento
            """
        )
        rows = fetch_all_dicts(cur)
        print(f"Agendamentos registrados ({len(rows)}):")
        for r in rows:
            pago = f"R$ {r['valor_pago']:.2f}" if r["valor_pago"] is not None else "-"
            print(
                f"  #{r['id_agendamento']:>2} | {r['data_formatada']} {r['hora_inicio']}-{r['hora_fim']} | "
                f"{r['status']:<12} | {r['cliente_nome']:<16} | {r['barbeiro_nome']:<16} | "
                f"Prev: R$ {r['valor_previsto']:.2f} | Pago: {pago}"
            )

        cur.execute(
            """
            SELECT barbeiro_nome, competencia_mes, qtd_atendimentos_pagos,
                   total_liquido, percentual_comissao, comissao_calculada
              FROM VW_FATURAMENTO_MENSAL_BARBEIRO
             ORDER BY total_liquido DESC, barbeiro_nome
            """
        )
        fat = fetch_all_dicts(cur)
        print("\nFaturamento Mensal por Barbeiro:")
        for f in fat:
            print(
                f"  {f['barbeiro_nome']:<18} | Comp: {f['competencia_mes']:<7} | "
                f"Qtd: {f['qtd_atendimentos_pagos']} | Liquido: R$ {f['total_liquido']:.2f} | "
                f"Comissao ({f['percentual_comissao']}%): R$ {f['comissao_calculada']:.2f}"
            )


def run_live_demo(conn: oracledb.Connection, cleanup: bool = True) -> None:
    show_overview(conn)

    with conn.cursor() as cur:
        cur.execute("SELECT id_cliente, nome FROM TB_CLIENTE ORDER BY id_cliente FETCH FIRST 1 ROWS ONLY")
        id_cliente, nome_cliente = cur.fetchone()
        cur.execute("SELECT id_barbeiro, nome FROM TB_BARBEIRO WHERE ativo = 'S' ORDER BY id_barbeiro FETCH FIRST 1 ROWS ONLY")
        id_barbeiro, nome_barbeiro = cur.fetchone()
        cur.execute("SELECT id_servico, nome, preco, duracao_minutos FROM TB_SERVICO WHERE ativo = 'S' ORDER BY id_servico FETCH FIRST 2 ROWS ONLY")
        servicos = cur.fetchall()

    servico_ids = [int(s[0]) for s in servicos]
    nomes_servicos = ", ".join(f"{s[1]} (R$ {s[2]:.2f}, {s[3]}min)" for s in servicos)
    inicio = datetime(2026, 12, 7, 15, 0)

    header("2. CRIACAO DE AGENDAMENTO VIA PRC_CRIAR_AGENDAMENTO + FNC_CALCULAR_TOTAL_AGENDAMENTO")
    print(f"Cliente: {nome_cliente} (ID={id_cliente})")
    print(f"Barbeiro: {nome_barbeiro} (ID={id_barbeiro})")
    print(f"Servicos: {nomes_servicos}")
    print(f"Inicio: {inicio.strftime('%d/%m/%Y %H:%M')}")

    id_agendamento = None
    with conn.cursor() as cur:
        odci_type = conn.gettype("SYS.ODCINUMBERLIST")
        odci_list = odci_type.newobject(servico_ids)
        out_id = cur.var(int)
        cur.callproc(
            "PRC_CRIAR_AGENDAMENTO",
            [id_cliente, id_barbeiro, inicio, odci_list, out_id, "Demo ao vivo CLI"],
        )
        conn.commit()
        id_agendamento = int(out_id.getvalue())
        total = cur.callfunc("FNC_CALCULAR_TOTAL_AGENDAMENTO", float, [id_agendamento])
        print(f"-> Sucesso! Agendamento criado ID={id_agendamento} (COMMIT realizado).")
        print(f"-> FNC_CALCULAR_TOTAL_AGENDAMENTO({id_agendamento}) = R$ {total:.2f}")

    header("3. SIMULACAO DE EXCECAO DE NEGOCIO: DOUBLE-BOOKING (ORA-20001)")
    colisao_inicio = inicio + timedelta(minutes=10)
    print(f"Tentando agendar mesmo barbeiro as {colisao_inicio.strftime('%d/%m/%Y %H:%M')}...")
    with conn.cursor() as cur:
        odci_type = conn.gettype("SYS.ODCINUMBERLIST")
        odci_list = odci_type.newobject([servico_ids[0]])
        out_id2 = cur.var(int)
        try:
            cur.callproc(
                "PRC_CRIAR_AGENDAMENTO",
                [id_cliente, id_barbeiro, colisao_inicio, odci_list, out_id2, "Conflito esperado"],
            )
        except Exception as exc:
            err = parse_oracle_error(exc)
            conn.rollback()
            print(f"-> Excecao capturada corretamente: {err['ora_code']} ({err['code']}) - {err['message']}")
            out_log = cur.var(int)
            cur.callproc(
                "PKG_BARBEARIA.PRC_REGISTRAR_ERRO_LOG",
                ["CLI_DEMO", err["code"], err["message"], out_log],
            )
            print(f"-> Erro registrado de forma autonoma em TB_LOG_AUDITORIA (id_log={out_log.getvalue()}).")

    header("4. CICLO DE VIDA (INICIAR -> CONCLUIR -> TENTATIVA DUPLICADA ORA-20013)")
    with conn.cursor() as cur:
        cur.callproc("PKG_BARBEARIA.PRC_INICIAR_ATENDIMENTO", [id_agendamento])
        conn.commit()
        print(f"-> PKG_BARBEARIA.PRC_INICIAR_ATENDIMENTO({id_agendamento}) -> status EM_ANDAMENTO.")

        out_pago = cur.var(float)
        cur.callproc("PRC_CONCLUIR_ATENDIMENTO", [id_agendamento, 5.0, "PIX", out_pago])
        conn.commit()
        print(f"-> PRC_CONCLUIR_ATENDIMENTO({id_agendamento}, desconto=5.00, PIX) -> valor_pago OUT = R$ {out_pago.getvalue():.2f}")

        try:
            cur.callproc("PRC_CONCLUIR_ATENDIMENTO", [id_agendamento, 0.0, "PIX", out_pago])
        except Exception as exc:
            err = parse_oracle_error(exc)
            conn.rollback()
            print(f"-> Rejeicao de conclusao duplicada: {err['ora_code']} ({err['code']}) - {err['message']}")

    header("5. CALCULO DE COMISSAO VIA FNC_CALCULAR_COMISSAO_BARBEIRO")
    with conn.cursor() as cur:
        comissao = cur.callfunc("FNC_CALCULAR_COMISSAO_BARBEIRO", float, [id_barbeiro, 12, 2026])
        print(f"-> Comissao de {nome_barbeiro} em 12/2026 = R$ {comissao:.2f}")

    header("6. TRILHA DE AUDITORIA AUTOMATICA (TRG_AUDITORIA_AGENDAMENTO / PAGAMENTO)")
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id_log, tabela, operacao, usuario_oracle,
                   TO_CHAR(data_hora, 'DD/MM HH24:MI:SS') AS momento, detalhes
              FROM TB_LOG_AUDITORIA
             ORDER BY id_log DESC
             FETCH FIRST 8 ROWS ONLY
            """
        )
        for row in fetch_all_dicts(cur):
            print(f"  Log #{row['id_log']} [{row['tabela']} / {row['operacao']}] {row['momento']} -> {row['detalhes']}")

    if cleanup and id_agendamento is not None:
        header("7. LIMPEZA DOS REGISTROS DA DEMONSTRACAO")
        with conn.cursor() as cur:
            cur.execute("DELETE FROM TB_AGENDAMENTO WHERE id_agendamento = :1", [id_agendamento])
            cur.execute("DELETE FROM TB_LOG_AUDITORIA WHERE detalhes LIKE :2", [f"%ID={id_agendamento}%"])
            cur.execute("DELETE FROM TB_LOG_AUDITORIA WHERE detalhes LIKE :3", [f"%agendamento={id_agendamento}%"])
            cur.execute("DELETE FROM TB_LOG_AUDITORIA WHERE tabela = 'ERRO_PLSQL' AND detalhes LIKE '%CLI_DEMO%'")
            conn.commit()
        print(f"-> Agendamento #{id_agendamento} e logs da demo removidos; massa original preservada.")


def interactive_menu(conn: oracledb.Connection) -> None:
    while True:
        print("\n--- CLI BARBEARIA ARQDBA2 ---")
        print("1. Listar Agenda (VW_AGENDA_DO_DIA) e Faturamento")
        print("2. Executar Demonstracao Completa Automatizada (sem limpeza)")
        print("3. Executar Demonstracao Completa Automatizada (com limpeza)")
        print("4. Calcular Comissao de Barbeiro (FNC_CALCULAR_COMISSAO_BARBEIRO)")
        print("5. Ver ultimos logs de auditoria (TB_LOG_AUDITORIA)")
        print("0. Sair")
        choice = input("Escolha uma opcao: ").strip()
        if choice == "1":
            show_overview(conn)
        elif choice == "2":
            run_live_demo(conn, cleanup=False)
        elif choice == "3":
            run_live_demo(conn, cleanup=True)
        elif choice == "4":
            try:
                id_b = int(input("ID do barbeiro: ").strip())
                mes = int(input("Mes (1-12): ").strip())
                ano = int(input("Ano (ex: 2026): ").strip())
                with conn.cursor() as cur:
                    val = cur.callfunc("FNC_CALCULAR_COMISSAO_BARBEIRO", float, [id_b, mes, ano])
                print(f"Comissao calculada: R$ {val:.2f}")
            except Exception as exc:
                err = parse_oracle_error(exc)
                print(f"Erro Oracle ({err['ora_code']}): {err['message']}")
        elif choice == "5":
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id_log, tabela, operacao, detalhes FROM TB_LOG_AUDITORIA ORDER BY id_log DESC FETCH FIRST 15 ROWS ONLY"
                )
                for row in fetch_all_dicts(cur):
                    print(f"  #{row['id_log']} [{row['tabela']}/{row['operacao']}] {row['detalhes']}")
        elif choice == "0":
            break
        else:
            print("Opcao invalida.")


def main() -> int:
    parser = argparse.ArgumentParser(description="CLI e Demo ao Vivo da Barbearia ARQDBA2")
    parser.add_argument("--auto", action="store_true", help="Executa o roteiro completo automaticamente.")
    parser.add_argument("--manter", action="store_true", help="No modo --auto, mantem os registros criados ao final.")
    args = parser.parse_args()

    try:
        conn = get_connection()
    except Exception as exc:
        print(f"Erro de conexao Oracle: {exc}", file=sys.stderr)
        return 1

    try:
        if args.auto:
            run_live_demo(conn, cleanup=not args.manter)
        else:
            interactive_menu(conn)
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())

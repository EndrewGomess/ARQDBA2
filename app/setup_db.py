"""Instalador e executor automatizado dos scripts SQL/PLSQL via python-oracledb.

Permite inicializar o banco do zero, executar consultas e rodar todas as suites
de teste sem exigir SQL*Plus instalado na maquina de apresentacao.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Iterable

import oracledb

from db import PROJECT_ROOT, get_connection


SQL_DIR = PROJECT_ROOT / "sql"

INSTALL_ORDER = [
    "01_ddl.sql",
    "02_dados.sql",
    "03_consultas_views.sql",
    "04_plsql.sql",
    "10_seguranca.sql",
    "07_verificar_objetos.sql",
]

TEST_SCRIPTS = [
    "05_testes_plsql.sql",
    "06_demo_checkpoint2.sql",
    "11_testes_entrega_final.sql",
]

PLSQL_START_RE = re.compile(
    r"^\s*(?:DECLARE|BEGIN|CREATE\s+(?:OR\s+REPLACE\s+)?(?:FUNCTION|PROCEDURE|TRIGGER|PACKAGE(?:\s+BODY)?))\b",
    re.IGNORECASE,
)


def flush_dbms_output(cursor: oracledb.Cursor) -> None:
    lines: list[str] = []
    status = cursor.var(int)
    line = cursor.var(str)
    while True:
        cursor.callproc("DBMS_OUTPUT.GET_LINE", [line, status])
        if status.getvalue() != 0:
            break
        lines.append(line.getvalue() or "")
    for item in lines:
        print(f"  [DBMS_OUTPUT] {item}")


def iter_statements(script_path: Path) -> Iterable[tuple[str, str]]:
    """Analisa scripts estilo SQL*Plus e gera pares (tipo, instrucao)."""
    lines = script_path.read_text(encoding="utf-8").splitlines()
    buf: list[str] = []
    in_plsql = False

    def flush_buf() -> str:
        text = "\n".join(buf).strip()
        buf.clear()
        return text

    for raw in lines:
        stripped = raw.strip()

        if not in_plsql and not buf:
            if not stripped or stripped.startswith("--"):
                continue
            upper = stripped.upper()
            if upper.startswith(("SET ", "WHENEVER ", "SHOW ERRORS", "SPOOL", "EXIT")):
                continue
            if upper.startswith("PROMPT "):
                yield ("PROMPT", stripped[7:].strip())
                continue
            if stripped.startswith("@@"):
                inc_name = stripped[2:].strip()
                inc_path = script_path.parent / inc_name
                yield from iter_statements(inc_path)
                continue

        if not buf and PLSQL_START_RE.match(raw):
            in_plsql = True

        if in_plsql:
            if stripped == "/":
                stmt = flush_buf()
                in_plsql = False
                if stmt:
                    yield ("SQL", stmt)
            else:
                buf.append(raw)
        else:
            if stripped == "/":
                stmt = flush_buf()
                if stmt:
                    yield ("SQL", stmt)
                continue
            if stripped.startswith("--") and not buf:
                continue
            buf.append(raw)
            if stripped.endswith(";"):
                stmt = flush_buf()[:-1].strip()
                if stmt:
                    yield ("SQL", stmt)

    leftover = flush_buf()
    if leftover:
        if leftover.endswith(";") and not in_plsql:
            leftover = leftover[:-1].strip()
        if leftover:
            yield ("SQL", leftover)


def run_script(conn: oracledb.Connection, script_path: Path, show_queries: bool = False) -> None:
    print(f"\n=== Executando {script_path.name} ===")
    cur = conn.cursor()
    cur.callproc("DBMS_OUTPUT.ENABLE", [1000000])
    try:
        for kind, content in iter_statements(script_path):
            if kind == "PROMPT":
                print(f"  >> {content}")
                continue
            cur.execute(content)
            if cur.description:
                rows = cur.fetchall()
                if show_queries:
                    cols = [c[0] for c in cur.description]
                    print("  [SELECT] " + " | ".join(cols) + f" ({len(rows)} linhas)")
                    for r in rows[:10]:
                        print("    " + " | ".join(str(x) if x is not None else "NULL" for x in r))
            flush_dbms_output(cur)
        conn.commit()
    finally:
        cur.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Instala e valida o banco da Barbearia no Oracle.")
    parser.add_argument(
        "--apenas-verificar",
        action="store_true",
        help="Nao recria tabelas; apenas roda 07_verificar_objetos.sql.",
    )
    parser.add_argument(
        "--testes",
        action="store_true",
        help="Executa tambem 05_testes_plsql.sql, 06_demo_checkpoint2.sql e 11_testes_entrega_final.sql.",
    )
    parser.add_argument(
        "--mostrar-consultas",
        action="store_true",
        help="Exibe linhas retornadas pelos SELECTs durante a execucao.",
    )
    args = parser.parse_args()

    try:
        conn = get_connection()
    except Exception as exc:
        print(f"ERRO ao conectar no Oracle: {exc}", file=sys.stderr)
        return 1

    try:
        print(f"Conectado ao Oracle Database versao {conn.version}")
        if args.apenas_verificar:
            run_script(conn, SQL_DIR / "07_verificar_objetos.sql", show_queries=args.mostrar_consultas)
        else:
            for name in INSTALL_ORDER:
                run_script(conn, SQL_DIR / name, show_queries=args.mostrar_consultas)

        if args.testes:
            for name in TEST_SCRIPTS:
                run_script(conn, SQL_DIR / name, show_queries=args.mostrar_consultas)
        print("\nTudo executado e validado com sucesso no Oracle!")
        return 0
    except Exception as exc:
        print(f"\nFALHA durante execucao: {exc}", file=sys.stderr)
        return 1
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())

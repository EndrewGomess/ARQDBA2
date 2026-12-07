"""Camada de conexao e tratamento de erros Oracle (python-oracledb Thin Mode)."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import oracledb


PROJECT_ROOT = Path(__file__).resolve().parent.parent
APP_DIR = Path(__file__).resolve().parent


def load_env() -> None:
    """Carrega variaveis de ambiente de .env ou app/.env sem sobrescrever as ja definidas."""
    for env_path in (APP_DIR / ".env", PROJECT_ROOT / ".env"):
        if not env_path.is_file():
            continue
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


@dataclass
class OracleConfig:
    user: str
    password: str
    dsn: str

    @classmethod
    def from_env(cls) -> "OracleConfig":
        load_env()
        user = os.environ.get("ORACLE_USER", "").strip()
        password = os.environ.get("ORACLE_PASSWORD", "")
        dsn = os.environ.get("ORACLE_DSN", "").strip()
        missing = [
            name
            for name, val in (
                ("ORACLE_USER", user),
                ("ORACLE_PASSWORD", password),
                ("ORACLE_DSN", dsn),
            )
            if not val
        ]
        if missing:
            raise RuntimeError(
                "Variaveis de ambiente obrigatorias nao definidas: "
                + ", ".join(missing)
                + ". Configure app/.env (baseado em app/.env.example) ou exporte-as no terminal."
            )
        return cls(user=user, password=password, dsn=dsn)


def get_connection() -> oracledb.Connection:
    """Abre uma nova conexao Oracle usando python-oracledb (modo Thin)."""
    cfg = OracleConfig.from_env()
    return oracledb.connect(user=cfg.user, password=cfg.password, dsn=cfg.dsn)


def parse_oracle_error(exc: Exception) -> dict[str, Any]:
    """Extrai codigo ORA/negocio (-20001..-20020) e mensagem amigavel de uma excecao."""
    raw = str(exc)
    if isinstance(exc, oracledb.DatabaseError) and exc.args:
        err_obj = exc.args[0]
        code = getattr(err_obj, "code", None)
        full_msg = getattr(err_obj, "message", raw) or raw
        first_line = full_msg.splitlines()[0]
        clean_msg = re.sub(r"^ORA-\d{5}:\s*", "", first_line).strip()
        neg_code = -code if isinstance(code, int) and code > 0 else code
        return {
            "code": neg_code,
            "ora_code": f"ORA-{code:05d}" if isinstance(code, int) and code > 0 else "ORACLE",
            "message": clean_msg,
            "raw": full_msg,
        }
    return {
        "code": -1,
        "ora_code": "APP",
        "message": raw,
        "raw": raw,
    }


def fetch_all_dicts(cursor: oracledb.Cursor) -> list[dict[str, Any]]:
    """Converte linhas do cursor em lista de dicionarios serializaveis em JSON."""
    if not cursor.description:
        return []
    columns = [col[0].lower() for col in cursor.description]
    rows = []
    for row in cursor.fetchall():
        item: dict[str, Any] = {}
        for col, val in zip(columns, row):
            if hasattr(val, "isoformat"):
                item[col] = val.isoformat(sep=" ", timespec="minutes")
            elif isinstance(val, (int, float, str)) or val is None:
                item[col] = val
            else:
                item[col] = str(val)
        rows.append(item)
    return rows

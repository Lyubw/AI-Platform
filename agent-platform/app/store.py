import json
import sqlite3
import time
from pathlib import Path
from typing import Any


DB_PATH = Path(__file__).resolve().parents[1] / "agent_platform.sqlite3"


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with connect() as db:
        db.executescript(
            """
            create table if not exists audit_log (
              id integer primary key autoincrement,
              tenant_id text not null,
              user_id text not null,
              action text not null,
              resource text,
              payload_json text not null,
              created_at integer not null
            );

            create table if not exists trace_span (
              id integer primary key autoincrement,
              tenant_id text not null,
              trace_id text not null,
              span_type text not null,
              name text not null,
              latency_ms integer,
              first_token_ms integer,
              input_tokens integer,
              output_tokens integer,
              cost_usd real,
              status text not null,
              error text,
              metadata_json text not null,
              created_at integer not null
            );

            create table if not exists short_memory (
              id integer primary key autoincrement,
              tenant_id text not null,
              user_id text not null,
              conversation_id text not null,
              role text not null,
              content text not null,
              created_at integer not null
            );

            create table if not exists long_memory (
              id integer primary key autoincrement,
              tenant_id text not null,
              user_id text not null,
              memory_type text not null,
              content text not null,
              summary text not null,
              embedding_json text not null,
              importance real not null default 0.5,
              created_at integer not null,
              updated_at integer not null
            );

            create table if not exists prompt_version (
              id integer primary key autoincrement,
              tenant_id text not null,
              prompt_key text not null,
              version text not null,
              template text not null,
              metadata_json text not null,
              created_by text not null,
              created_at integer not null,
              unique(tenant_id, prompt_key, version)
            );

            create table if not exists tool_registry (
              id integer primary key autoincrement,
              tenant_id text not null,
              name text not null,
              description text not null,
              schema_json text not null,
              invoke_json text not null,
              allowed_roles_json text not null,
              source text not null default 'platform',
              enabled integer not null default 1,
              created_at integer not null,
              unique(tenant_id, name)
            );

            create table if not exists mcp_server (
              id integer primary key autoincrement,
              tenant_id text not null,
              name text not null,
              transport text not null,
              endpoint text not null,
              auth_json text not null,
              enabled integer not null default 1,
              created_at integer not null,
              unique(tenant_id, name)
            );

            create table if not exists skill_version (
              id integer primary key autoincrement,
              tenant_id text not null,
              skill_key text not null,
              version text not null,
              definition_json text not null,
              created_by text not null,
              created_at integer not null,
              unique(tenant_id, skill_key, version)
            );

            create table if not exists rag_chunk (
              id integer primary key autoincrement,
              tenant_id text not null,
              kb_id text not null,
              doc_id text not null,
              chunk_no integer not null,
              content text not null,
              embedding_json text not null,
              metadata_json text not null,
              created_at integer not null
            );

            create table if not exists published_agent (
              id integer primary key autoincrement,
              tenant_id text not null,
              agent_id text not null,
              dify_app_id text not null,
              dify_api_key text not null,
              mode text not null,
              enabled integer not null default 1,
              created_at integer not null,
              unique(tenant_id, agent_id)
            );

            create table if not exists model_route (
              id integer primary key autoincrement,
              tenant_id text not null,
              alias text not null,
              provider text not null,
              model text not null,
              priority integer not null default 100,
              rpm_limit integer not null default 60,
              cost_input_per_1k real not null default 0,
              cost_output_per_1k real not null default 0,
              fallback_alias text,
              enabled integer not null default 1,
              created_at integer not null,
              unique(tenant_id, alias, provider, model)
            );
            """
        )


def now() -> int:
    return int(time.time())


def dump(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


def load(data: str) -> Any:
    return json.loads(data)


def audit(tenant_id: str, user_id: str, action: str, resource: str | None, payload: dict[str, Any]) -> None:
    with connect() as db:
        db.execute(
            "insert into audit_log(tenant_id,user_id,action,resource,payload_json,created_at) values(?,?,?,?,?,?)",
            (tenant_id, user_id, action, resource, dump(payload), now()),
        )


def span(tenant_id: str, trace_id: str, span_type: str, name: str, status: str, **fields: Any) -> None:
    with connect() as db:
        db.execute(
            """
            insert into trace_span(
              tenant_id,trace_id,span_type,name,latency_ms,first_token_ms,input_tokens,output_tokens,
              cost_usd,status,error,metadata_json,created_at
            ) values(?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                tenant_id,
                trace_id,
                span_type,
                name,
                fields.get("latency_ms"),
                fields.get("first_token_ms"),
                fields.get("input_tokens"),
                fields.get("output_tokens"),
                fields.get("cost_usd"),
                status,
                fields.get("error"),
                dump(fields.get("metadata", {})),
                now(),
            ),
        )

from typing import Optional
import asyncpg
import aiomysql
import httpx

from app.models.db import Datasource

# Keywords that are never allowed in queries
FORBIDDEN = ["DROP", "DELETE", "TRUNCATE", "INSERT", "UPDATE",
             "ALTER", "CREATE", "GRANT", "REVOKE", "EXEC", "EXECUTE"]


def is_safe_sql(sql: str) -> bool:
    upper = sql.upper()
    return not any(kw in upper for kw in FORBIDDEN)


async def execute_query(datasource: Datasource, sql: str) -> list[dict]:
    """Execute a read-only SQL query against the connected datasource."""
    if not is_safe_sql(sql):
        raise ValueError("Only SELECT queries are permitted.")

    dtype = datasource.type
    config = datasource.config

    if dtype == "postgres":
        return await _postgres(config, sql)
    elif dtype == "mysql":
        return await _mysql(config, sql)
    elif dtype == "shopify":
        return await _shopify(config)
    elif dtype == "stripe":
        return await _stripe(config)
    else:
        raise ValueError(f"Unsupported datasource type: {dtype}")


async def _postgres(config: dict, sql: str) -> list[dict]:
    conn = await asyncpg.connect(
        host=config["host"],
        port=config.get("port", 5432),
        database=config["database"],
        user=config["user"],
        password=config["password"],
        ssl=config.get("ssl", "prefer"),
        command_timeout=30,
    )
    try:
        rows = await conn.fetch(sql)
        return [dict(row) for row in rows]
    finally:
        await conn.close()


async def _mysql(config: dict, sql: str) -> list[dict]:
    conn = await aiomysql.connect(
        host=config["host"],
        port=config.get("port", 3306),
        db=config["database"],
        user=config["user"],
        password=config["password"],
        connect_timeout=10,
    )
    try:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute(sql)
            rows = await cur.fetchall()
            return list(rows)
    finally:
        conn.close()


async def _shopify(config: dict) -> list[dict]:
    """Fetch recent orders from Shopify REST API."""
    shop  = config["shop"]
    token = config["access_token"]
    url   = f"https://{shop}/admin/api/2024-01/orders.json?status=any&limit=250"
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.get(url, headers={"X-Shopify-Access-Token": token})
        resp.raise_for_status()
        return resp.json().get("orders", [])


async def _stripe(config: dict) -> list[dict]:
    """Fetch recent charges from Stripe API."""
    key = config["secret_key"]
    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.get(
            "https://api.stripe.com/v1/charges?limit=100",
            auth=(key, ""),
        )
        resp.raise_for_status()
        return resp.json().get("data", [])


async def get_schema(datasource: Datasource) -> str:
    """Return a human-readable schema string for the AI to reason about."""
    dtype  = datasource.type
    config = datasource.config

    if dtype == "postgres":
        sql = """
            SELECT table_name, column_name, data_type
            FROM information_schema.columns
            WHERE table_schema = 'public'
            ORDER BY table_name, ordinal_position
        """
        rows = await _postgres(config, sql)
        tables: dict[str, list[str]] = {}
        for row in rows:
            t = row["table_name"]
            tables.setdefault(t, []).append(f"{row['column_name']} ({row['data_type']})")
        return "\n".join(
            f"Table: {t}\n  Columns: {', '.join(cols)}"
            for t, cols in tables.items()
        )

    elif dtype == "mysql":
        sql = """
            SELECT TABLE_NAME as table_name, COLUMN_NAME as column_name, DATA_TYPE as data_type
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE()
            ORDER BY TABLE_NAME, ORDINAL_POSITION
        """
        rows = await _mysql(config, sql)
        tables: dict[str, list[str]] = {}
        for row in rows:
            t = row["table_name"]
            tables.setdefault(t, []).append(f"{row['column_name']} ({row['data_type']})")
        return "\n".join(
            f"Table: {t}\n  Columns: {', '.join(cols)}"
            for t, cols in tables.items()
        )

    elif dtype == "shopify":
        return (
            "Table: orders (id, email, total_price, financial_status, fulfillment_status, created_at, line_items)\n"
            "Table: customers (id, email, orders_count, total_spent, created_at)\n"
            "Table: products (id, title, variants, inventory_quantity, created_at)"
        )

    elif dtype == "stripe":
        return (
            "Table: charges (id, amount, currency, status, created, customer_id, description)\n"
            "Table: customers (id, email, created, name)\n"
            "Table: subscriptions (id, customer_id, plan_id, status, current_period_end)"
        )

    return "Schema not available for this datasource type."
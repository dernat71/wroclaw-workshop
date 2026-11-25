"""Reads Pierogi Availability's output port through its data contract. Done for you: you work in app.py.

The app finds the table the way any reader should: from the contract (its server, schema and table), not from a
path someone pasted. Each query opens the database read-only and closes it at once, so `dbt build` can write in
between. Results are cached for a minute.
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st
import yaml

PRODUCT = Path(__file__).resolve().parent.parent / "pierogi-availability"
CONTRACT = PRODUCT / "contract" / "availability.v1.odcs.yaml"


@st.cache_data(ttl=10)
def contract() -> dict:
    """The producer's data contract, as a dictionary."""
    return yaml.safe_load(CONTRACT.read_text())


def _port() -> tuple[Path, str]:
    """The database file and the table of the output port, read from the contract."""
    c = contract()
    server = c["servers"][0]
    table = c["schema"][0].get("physicalName") or c["schema"][0]["name"]
    return (PRODUCT / server["database"]).resolve(), f'{server["schema"]}.{table}'


@st.cache_data(ttl=60)
def _query(sql: str, params: tuple = ()) -> pd.DataFrame:
    database, table = _port()
    with duckdb.connect(str(database), read_only=True) as con:
        con.execute("set TimeZone = 'Europe/Warsaw'")
        return con.execute(sql.replace("{table}", table), list(params)).df()


def promised_hours() -> float | None:
    """The freshness the contract promises, in hours (its `freshness` service level), or None if it promises none."""
    for sla in contract().get("slaProperties") or []:
        if sla.get("property") == "freshness":
            unit = (sla.get("unit") or "d").lower()[0]
            return float(sla["value"]) * {"d": 24, "h": 1, "m": 1 / 60}[unit]
    return None


def latest_update() -> pd.Timestamp:
    """When the latest data behind the table landed."""
    return _query("select max(updated_at) as t from {table}")["t"].iloc[0]


def restaurants() -> pd.DataFrame:
    """The restaurants: restaurant_id, restaurant_name."""
    return _query("select distinct restaurant_id, restaurant_name from {table} order by restaurant_name")


def today(restaurant_id: str) -> pd.DataFrame:
    """Today in one restaurant, one row per flavour: flavour_name, portions_delivered, portions_sold,
    portions_left, sold_out_at."""
    return _query(
        """
        select flavour_name, portions_delivered, portions_sold, portions_left, sold_out_at
        from {table}
        where restaurant_id = ? and day = current_date
        order by portions_left
        """,
        (restaurant_id,),
    )


def sold_out_days(restaurant_id: str) -> pd.DataFrame:
    """The last six weeks in one restaurant, one row per flavour: flavour_name, sold_out_days, days."""
    return _query(
        """
        select flavour_name, count(sold_out_at) as sold_out_days, count(*) as days
        from {table}
        where restaurant_id = ? and day < current_date
        group by all
        order by sold_out_days desc
        """,
        (restaurant_id,),
    )

"""Krasnal Pierogi's mock Snowflake account: one DuckDB file, `krasnal.duckdb`, standing in for one Snowflake database.

Every data product gets a pair of schemas in it, as on the target platform: `<product>_private` for what dbt builds on
the way, `<product>_public` for what other products and apps may read. This script plays the IT team: it publishes the
three source-aligned products the workshop starts from, with data up to the current hour.

    uv run mock_snowflake.py reset     rebuild the database: 6 weeks of history, today up to now
    uv run mock_snowflake.py late      this morning's van is late: today's batches have not arrived (yet)
    uv run mock_snowflake.py sky       a seventh restaurant opens at the Sky Tower: the kitchen and the cash
                                       registers know it, the menu not yet
    uv run mock_snowflake.py status    what is in the database, and how fresh it is
    uv run mock_snowflake.py export    write ../talk-with-your-data/data.sql: the menu and Pierogi Availability's
                                       output port, to load into a real Snowflake account (facilitator only)

Every product reads and writes the same file. DuckDB lets one process write at a time, so stop the Streamlit app
(or let it finish its query) before you run `dbt build`.
"""

from __future__ import annotations

import argparse
import random
from datetime import datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import duckdb

DB = Path(__file__).with_name("krasnal.duckdb")
DAYS = 42  # six weeks of history before today
SEED = 2026
TZ = ZoneInfo("Europe/Warsaw")  # timestamps carry their time zone, like TIMESTAMP_TZ in Snowflake

RESTAURANTS = [
    # id, name, district, demand factor
    ("WRO-RYN", "Krasnal Rynek", "Stare Miasto", 1.6),
    ("WRO-NAD", "Krasnal Nadodrze", "Nadodrze", 1.0),
    ("WRO-OLB", "Krasnal Ołbin", "Śródmieście", 0.9),
    ("WRO-KRZ", "Krasnal Krzyki", "Krzyki", 1.1),
    ("WRO-PSP", "Krasnal Psie Pole", "Psie Pole", 0.7),
    ("WRO-FAB", "Krasnal Fabryczna", "Fabryczna", 0.8),
]
FLAVOURS = [
    # id, Polish name, English name, vegetarian, portions a day in an average restaurant
    ("RUS", "Ruskie", "Potato and cheese", True, 30),
    ("MIE", "Z mięsem", "Meat", False, 22),
    ("KAP", "Z kapustą i grzybami", "Cabbage and mushroom", True, 16),
    ("SZP", "Ze szpinakiem", "Spinach", True, 10),
    ("SER", "Z serem na słodko", "Sweet cheese", True, 12),
    ("TRU", "Z truskawkami", "Strawberry", True, 9),
    ("KAS", "Z kaszą gryczaną", "Buckwheat", True, 7),
]
PIEROGI_PER_PORTION = 10
WEEKDAY = [0.8, 0.85, 0.9, 1.0, 1.2, 1.35, 1.1]  # Monday to Sunday
OPEN, CLOSE = 11, 21  # restaurants sell from 11:00 to 21:00
HOURS = {11: 0.06, 12: 0.13, 13: 0.15, 14: 0.10, 15: 0.06, 16: 0.06, 17: 0.09, 18: 0.13, 19: 0.13, 20: 0.09}
VAN_AT = time(6, 0)  # the kitchen's van delivers every restaurant at 6:00
LOADED_AFTER = timedelta(minutes=20)  # IT's load lands 20 minutes after the event


def poisson(rng: random.Random, lam: float) -> int:
    # Knuth's method: enough for the small rates of one flavour in one hour
    if lam <= 0:
        return 0
    limit, k, p = pow(2.718281828459045, -lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= limit:
            return k
        k += 1


def generate(now: datetime):
    """Batches and hourly sales for the last DAYS days and today up to `now`."""
    batches, sales = [], []
    today = now.date()
    for offset in range(DAYS, -1, -1):
        day = today - timedelta(days=offset)
        rng = random.Random(f"{SEED}-{day.isoformat()}")
        van = datetime.combine(day, VAN_AT, tzinfo=TZ)
        if day == today and now < van + LOADED_AFTER:
            continue  # the van has not been loaded yet today
        for rid, _, _, rf in RESTAURANTS:
            for fid, *_, base in FLAVOURS:
                expected = base * rf * WEEKDAY[day.weekday()]
                # the kitchen cooks a little more or less than the day will need, in trays of 5 portions
                portions = max(5, round(expected * rng.uniform(0.85, 1.15) / 5) * 5)
                batches.append((f"B-{day:%Y%m%d}-{rid[-3:]}-{fid}", rid, fid, portions,
                                van - timedelta(hours=2), van, van + LOADED_AFTER))
                left = portions
                for hour, share in HOURS.items():
                    sold_at = datetime.combine(day, time(hour), tzinfo=TZ)
                    if sold_at + timedelta(hours=1) + LOADED_AFTER > now:
                        break  # this hour is not over, or not loaded yet
                    want = poisson(rng, expected * share * 0.85)
                    sold = min(left, want)
                    left -= sold
                    if sold:
                        sales.append((rid, fid, sold_at, sold, sold_at + timedelta(hours=1) + LOADED_AFTER))
    return batches, sales


def reset():
    now = datetime.now(TZ).replace(second=0, microsecond=0)
    batches, sales = generate(now)
    if DB.exists():
        DB.unlink()
    con = duckdb.connect(str(DB))
    con.execute("set TimeZone = 'Europe/Warsaw'")
    con.execute("""
        create schema menu_public;
        create table menu_public.restaurants (
            restaurant_id varchar primary key, restaurant_name varchar not null, district varchar not null,
            opens_at time not null, closes_at time not null);
        create table menu_public.flavours (
            flavour_id varchar primary key, flavour_name_pl varchar not null, flavour_name varchar not null,
            is_vegetarian boolean not null, pierogi_per_portion integer not null);

        create schema kitchen_batches_public;
        create table kitchen_batches_public.batches (
            batch_id varchar primary key, restaurant_id varchar not null, flavour_id varchar not null,
            portions integer not null, cooked_at timestamptz not null, delivered_at timestamptz not null,
            loaded_at timestamptz not null);

        create schema sales_public;
        create table sales_public.sales (
            restaurant_id varchar not null, flavour_id varchar not null, sold_hour timestamptz not null,
            portions_sold integer not null, loaded_at timestamptz not null);
    """)
    con.executemany("insert into menu_public.restaurants values (?, ?, ?, ?, ?)",
                    [(r, n, d, time(OPEN), time(CLOSE)) for r, n, d, _ in RESTAURANTS])
    con.executemany("insert into menu_public.flavours values (?, ?, ?, ?, ?)",
                    [(f, pl, en, veg, PIEROGI_PER_PORTION) for f, pl, en, veg, _ in FLAVOURS])
    con.executemany("insert into kitchen_batches_public.batches values (?, ?, ?, ?, ?, ?, ?)", batches)
    con.executemany("insert into sales_public.sales values (?, ?, ?, ?, ?)", sales)
    for schema, table, text in [
        ("menu_public", "restaurants", "Krasnal's restaurants in Wrocław. Published by IT from the menu sheet."),
        ("menu_public", "flavours", "The flavours on the menu. One portion is 10 pierogi. Published by IT."),
        ("kitchen_batches_public", "batches", "One row per batch the central kitchen delivers, in portions. Published by IT from the kitchen db, loaded by 6:20."),
        ("sales_public", "sales", "Portions sold per restaurant, flavour and hour, from the cash registers. Published by IT, loaded 20 minutes after each hour."),
    ]:
        con.execute(f"comment on table {schema}.{table} is '{text.replace(chr(39), chr(39) * 2)}'")
    con.close()
    print(f"krasnal.duckdb rebuilt: {len(batches)} batches, {len(sales)} hourly sales rows, "
          f"{DAYS} days of history and today up to {now:%H:%M}.")


def late():
    con = duckdb.connect(str(DB))
    con.execute("set TimeZone = 'Europe/Warsaw'")
    today = datetime.now(TZ).date()
    n = con.execute("select count(*) from kitchen_batches_public.batches where delivered_at::date = ?", [today]).fetchone()[0]
    con.execute("delete from kitchen_batches_public.batches where delivered_at::date = ?", [today])
    con.execute("delete from sales_public.sales where sold_hour::date = ?", [today])
    last = con.execute("select max(loaded_at) from sales_public.sales").fetchone()[0]
    con.close()
    print(f"""The van is late.
  What happened: this morning's van hasn't come. The kitchen's {n} deliveries of today and today's sales are gone
                 from the sources (kitchen_batches_public.batches, sales_public.sales): the newest data left
                 landed at {last:%a %H:%M}.
  What to try:   uv run dbt build      every row is valid, yet one test fails: which one, and why?
  To undo:       uv run ../mock-snowflake/mock_snowflake.py reset""")


def sky():
    con = duckdb.connect(str(DB))
    con.execute("set TimeZone = 'Europe/Warsaw'")
    today = datetime.now(TZ).date()
    # the new restaurant opened a week ago, with the same deliveries and sales as Rynek: only its id is new
    con.execute("""
        insert into kitchen_batches_public.batches
        select replace(batch_id, '-RYN-', '-SKY-'), 'WRO-SKY', flavour_id, portions, cooked_at, delivered_at, loaded_at
        from kitchen_batches_public.batches where restaurant_id = 'WRO-RYN' and delivered_at::date > ?
    """, [today - timedelta(days=7)])
    con.execute("""
        insert into sales_public.sales
        select 'WRO-SKY', flavour_id, sold_hour, portions_sold, loaded_at
        from sales_public.sales where restaurant_id = 'WRO-RYN' and sold_hour::date > ?
    """, [today - timedelta(days=7)])
    con.close()
    print("""A restaurant opens at the Sky Tower.
  What happened: Krasnal Sky Tower (WRO-SKY) opened a week ago. The kitchen delivers it and its cash registers sell
                 (kitchen_batches_public.batches, sales_public.sales), but IT hasn't added it to the menu's
                 restaurants yet (menu_public.restaurants).
  What to try:   uv run dbt build                       one test fails: which one?
                 uv run dbt show -s <the test's name>   the restaurant it names: where did its sales go?
  To undo:       uv run ../mock-snowflake/mock_snowflake.py reset && uv run dbt build""")


def status():
    con = duckdb.connect(str(DB), read_only=True)
    con.execute("set TimeZone = 'Europe/Warsaw'")
    rows = con.execute("""
        select schema_name, table_name from duckdb_tables() where database_name = 'krasnal'
        union all
        select schema_name, view_name from duckdb_views() where database_name = 'krasnal' and not internal
        order by 1, 2
    """).fetchall()
    for schema, table in rows:
        n = con.execute(f'select count(*) from "{schema}"."{table}"').fetchone()[0]
        print(f"  {schema + '.' + table:<52} {n:>6} rows")
    fresh = con.execute("select max(loaded_at) from kitchen_batches_public.batches").fetchone()[0]
    print(f"Latest kitchen batch loaded at {fresh:%Y-%m-%d %H:%M}.")
    con.close()


def _sql(v) -> str:
    """A Python value as a Snowflake SQL literal."""
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, datetime):
        return f"'{v.isoformat(sep=' ')}'::timestamp_tz"
    if hasattr(v, "isoformat"):  # date, time
        return f"'{v.isoformat()}'"
    return "'" + str(v).replace("'", "''") + "'"


def export():
    """The menu and Pierogi Availability's output port as one SQL file for a real Snowflake account: the data of the
    "Talk with your data" exercise. Run `dbt build` in pierogi-availability first, and export on the day: the data is
    dated relative to today."""
    out = Path(__file__).resolve().parent.parent / "talk-with-your-data" / "data.sql"
    con = duckdb.connect(str(DB), read_only=True)
    con.execute("set TimeZone = 'Europe/Warsaw'")
    tables = [
        ("MENU_PUBLIC", "RESTAURANTS", "menu_public.restaurants",
         "restaurant_id varchar primary key, restaurant_name varchar not null, district varchar not null, "
         "opens_at time not null, closes_at time not null"),
        ("MENU_PUBLIC", "FLAVOURS", "menu_public.flavours",
         "flavour_id varchar primary key, flavour_name_pl varchar not null, flavour_name varchar not null, "
         "is_vegetarian boolean not null, pierogi_per_portion integer not null"),
        ("PIEROGI_AVAILABILITY_PUBLIC", "AVAILABILITY", "pierogi_availability_public.availability",
         "day date not null, restaurant_id varchar not null, restaurant_name varchar not null, "
         "flavour_id varchar not null, flavour_name varchar not null, portions_delivered integer not null, "
         "portions_sold integer not null, portions_left integer not null, sold_out_at timestamp_tz, "
         "updated_at timestamp_tz not null"),
    ]
    lines = [
        "-- Generated by `uv run mock_snowflake.py export`: Krasnal's menu and Pierogi Availability's output port,",
        f"-- exported on {datetime.now(TZ):%Y-%m-%d %H:%M}. Run it after setup.sql, as the role that owns KRASNAL.",
        "use database KRASNAL;",
    ]
    for schema, table, source, columns in tables:
        try:
            rows = con.execute(f"select * from {source}").fetchall()
        except duckdb.CatalogException:
            raise SystemExit(f"{source} doesn't exist: run `uv run dbt build` in pierogi-availability first.")
        lines += [f"create schema if not exists {schema};",
                  f"create or replace table {schema}.{table} ({columns});"]
        for i in range(0, len(rows), 500):
            values = ",\n".join("(" + ", ".join(_sql(v) for v in row) + ")" for row in rows[i:i + 500])
            lines.append(f"insert into {schema}.{table} values\n{values};")
    con.close()
    out.write_text("\n".join(lines) + "\n")
    print(f"Wrote {out.relative_to(out.parent.parent)}: run it in Snowflake after setup.sql.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["reset", "late", "sky", "status", "export"])
    {"reset": reset, "late": late, "sky": sky, "status": status, "export": export}[parser.parse_args().command]()

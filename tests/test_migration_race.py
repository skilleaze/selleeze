"""Schema upgrades are atomic: concurrent starts and a half-applied step
(left by older builds) must not leave the database stuck."""

import asyncio
import sqlite3

import pytest

from selleeze import state as st


@pytest.mark.asyncio
async def test_concurrent_init_db_all_succeed(tmp_path):
    db = tmp_path / "selleeze.db"
    states = [st.StateManager(str(db)) if hasattr(st, "StateManager") else None for _ in range(8)]
    if states[0] is None:
        pytest.skip("no StateManager")
    await asyncio.gather(*(s.init_db() for s in states))
    con = sqlite3.connect(db)
    assert con.execute("PRAGMA user_version").fetchone()[0] == len(st.MIGRATIONS)


@pytest.mark.asyncio
async def test_half_applied_step_recovers(tmp_path):
    db = tmp_path / "selleeze.db"
    # Build the schema up to just before the email_status step, then apply its
    # ALTER alone: the state an interrupted older build leaves behind.
    step = next(i for i, m in enumerate(st.MIGRATIONS) if "ADD COLUMN email_status" in m)
    con = sqlite3.connect(db)
    for script in st.MIGRATIONS[:step]:
        con.executescript(script)
    con.execute(f"PRAGMA user_version = {step}")
    con.execute("ALTER TABLE prospects ADD COLUMN email_status TEXT DEFAULT ''")
    con.commit(); con.close()
    await st.StateManager(str(db)).init_db()
    con = sqlite3.connect(db)
    assert con.execute("PRAGMA user_version").fetchone()[0] == len(st.MIGRATIONS)
    assert con.execute("SELECT name FROM sqlite_master WHERE name='email_patterns'").fetchone()


def test_split_keeps_triggers_whole():
    parts = st._split_sql("""
    -- comment
    CREATE TABLE a (x INT);
    CREATE TRIGGER t AFTER INSERT ON a BEGIN UPDATE a SET x = 1; END;
    """)
    assert len(parts) == 2 and parts[1].endswith("END;")

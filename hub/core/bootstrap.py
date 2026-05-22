"""
NEXUS MasterDB Communication Hub — Bootstrap Script
Initializes all database tables, seeds canonical agents, and validates the hub.
"""
import sys
import os
import sqlite3
import json
from datetime import datetime, timezone
from pathlib import Path

# Allow running from repo root or hub/core/
REPO_ROOT = Path(__file__).parent.parent.parent
DB_PATH = REPO_ROOT / "hub" / "core" / "nexus_masterdb.db"

# Add NEXUS skill scripts to path if available
SKILLS_ROOT = Path.home() / "skills"
for skill in ["nexus-dk-orchestrator", "agent-subagent-db", "nexos-api-gateway"]:
    sys.path.insert(0, str(SKILLS_ROOT / skill / "scripts"))


def bootstrap_masterdb():
    """Full bootstrap: schema + seed data + validation."""
    print("=" * 60)
    print("  NEXUS MasterDB Communication Hub — Bootstrap")
    print("=" * 60)

    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")

    # ── Schema ──────────────────────────────────────────────────
    schema_sql = """
    CREATE TABLE IF NOT EXISTS agents (
        agent_id        TEXT PRIMARY KEY,
        name            TEXT NOT NULL,
        layer           TEXT NOT NULL,
        capabilities    TEXT DEFAULT '[]',
        models          TEXT DEFAULT '[]',
        platform        TEXT DEFAULT 'local',
        nexos_agent_id  TEXT,
        performance_score REAL DEFAULT 0.75,
        last_upskill    TEXT,
        created_at      TEXT DEFAULT (datetime('now','utc'))
    );
    CREATE TABLE IF NOT EXISTS subagents (
        subagent_id     TEXT PRIMARY KEY,
        name            TEXT NOT NULL,
        domain          TEXT NOT NULL,
        skills          TEXT DEFAULT '[]',
        tools           TEXT DEFAULT '[]',
        models          TEXT DEFAULT '[]',
        parent_agent    TEXT REFERENCES agents(agent_id),
        performance_score REAL DEFAULT 0.70,
        last_upskill    TEXT,
        created_at      TEXT DEFAULT (datetime('now','utc'))
    );
    CREATE TABLE IF NOT EXISTS comm_queue (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        sender          TEXT NOT NULL,
        recipient       TEXT NOT NULL,
        payload         TEXT NOT NULL,
        priority        TEXT DEFAULT 'NORMAL',
        status          TEXT DEFAULT 'PENDING',
        created_at      TEXT DEFAULT (datetime('now','utc')),
        processed_at    TEXT
    );
    CREATE TABLE IF NOT EXISTS upskill_log (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        agent_id        TEXT NOT NULL,
        skill_added     TEXT,
        tool_added      TEXT,
        model_updated   TEXT,
        source          TEXT DEFAULT 'omni-upskill',
        timestamp       TEXT DEFAULT (datetime('now','utc'))
    );
    CREATE TABLE IF NOT EXISTS evidence (
        ev_id           TEXT PRIMARY KEY,
        shortname       TEXT NOT NULL,
        ev_date         TEXT,
        status          TEXT DEFAULT 'TENTATIVE',
        source_file     TEXT,
        confidence      TEXT DEFAULT 'T3',
        gr_links        TEXT DEFAULT '[]',
        nexos_file_id   TEXT,
        notes           TEXT,
        created_at      TEXT DEFAULT (datetime('now','utc'))
    );
    CREATE TABLE IF NOT EXISTS gr_nodes (
        gr_id           TEXT PRIMARY KEY,
        title           TEXT NOT NULL,
        category        TEXT,
        health          REAL DEFAULT 0.5,
        status          TEXT DEFAULT 'ACTIVE',
        cascade_trigger REAL DEFAULT 0.3,
        updated_at      TEXT DEFAULT (datetime('now','utc'))
    );
    CREATE TABLE IF NOT EXISTS hub_state (
        key             TEXT PRIMARY KEY,
        value           TEXT,
        updated_at      TEXT DEFAULT (datetime('now','utc'))
    );
    """
    for stmt in schema_sql.strip().split(";"):
        stmt = stmt.strip()
        if stmt:
            conn.execute(stmt)
    conn.commit()
    print("[OK] Schema initialized (8 tables)")

    # ── Seed Canonical Agents ────────────────────────────────────
    agents = [
        ("FETTY-FM", "FETTY FM Orchestrator", "orchestration",
         ["scenario_selection", "task_routing", "state_management", "prisoners_dilemma"],
         ["claude-opus-4", "gpt-5"], "local", None, 0.85),
        ("TIGER-01", "TIGER Forensic Accounting", "forensic",
         ["ASC_810_VIE", "ASC_606_revenue", "ICFR_analysis", "shadow_ledger", "PCAOB_review"],
         ["gemini-2.5-pro", "claude-sonnet"], "local", None, 0.82),
        ("WOLF-01", "WOLF Legal Attack", "legal",
         ["michigan_unconscionability", "arbitration_clause_attack", "UDAP", "RICO", "FTC_act"],
         ["claude-opus-4"], "local", None, 0.81),
        ("SUITS-01", "SUITS ADR Synthesis", "adr",
         ["settlement_band_calc", "prisoners_dilemma", "FRE408_packaging", "72hr_timeline"],
         ["gpt-5", "claude-opus-4"], "local", None, 0.80),
        ("BRIDGER-01", "BRIDGER Cross-Domain Mapper", "mapping",
         ["cross_domain_linking", "evidence_bridging", "ontology_mapping", "graph_traversal"],
         ["gemini-2.5-flash"], "local", None, 0.78),
        ("CHESS-01", "CHESS Moat Calculator", "strategy",
         ["moat_score_calc", "rule_pressure", "settlement_range", "cascade_detection"],
         ["claude-opus-4"], "local", None, 0.77),
        ("MANUS-01", "Manus Nexos Agent", "utility",
         ["document_analysis", "multi_model_routing", "prompt_maximization", "143_dk_docs"],
         ["nexos-gateway"], "nexos", "be576fa2-bd3b-4a90-b3b9-2400f5a02faa", 0.75),
    ]
    for a in agents:
        conn.execute("""
            INSERT OR IGNORE INTO agents
            (agent_id, name, layer, capabilities, models, platform, nexos_agent_id, performance_score)
            VALUES (?,?,?,?,?,?,?,?)
        """, (a[0], a[1], a[2], json.dumps(a[3]), json.dumps(a[4]), a[5], a[6], a[7]))
    conn.commit()
    print(f"[OK] Seeded {len(agents)} canonical agents")

    # ── Seed Hub State ───────────────────────────────────────────
    conn.execute("""
        INSERT OR REPLACE INTO hub_state (key, value)
        VALUES ('bootstrap_timestamp', ?)
    """, (datetime.now(timezone.utc).isoformat(),))
    conn.execute("""
        INSERT OR REPLACE INTO hub_state (key, value)
        VALUES ('nexos_project_id', 'e372ef04-3d30-477e-a38c-f2ba25e29bd1')
    """)
    conn.execute("""
        INSERT OR REPLACE INTO hub_state (key, value)
        VALUES ('nexos_agent_id', 'be576fa2-bd3b-4a90-b3b9-2400f5a02faa')
    """)
    conn.commit()
    print("[OK] Hub state initialized")

    # ── Validation ───────────────────────────────────────────────
    print("\n=== Hub Status ===")
    for table in ["agents", "subagents", "comm_queue", "evidence", "gr_nodes"]:
        count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"  {table:20s}: {count} rows")

    conn.close()
    print(f"\n[OK] MasterDB bootstrapped at: {DB_PATH}")
    print("=" * 60)


if __name__ == "__main__":
    bootstrap_masterdb()

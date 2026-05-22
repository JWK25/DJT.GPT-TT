"""
NEXUS MasterDB Communication Hub — Queue Processor
Routes inter-agent messages and dispatches tasks to the appropriate agents.
"""
import sqlite3
import json
import time
import argparse
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "core" / "nexus_masterdb.db"


class HubProcessor:
    """Live/latent inter-agent message queue processor."""

    AGENT_HANDLERS = {
        "TIGER-01": "_handle_tiger",
        "WOLF-01": "_handle_wolf",
        "SUITS-01": "_handle_suits",
        "BRIDGER-01": "_handle_bridger",
        "CHESS-01": "_handle_chess",
        "MANUS-01": "_handle_manus",
        "FETTY-FM": "_handle_fetty",
    }

    def __init__(self):
        self.conn = sqlite3.connect(str(DB_PATH))
        self.conn.row_factory = sqlite3.Row
        self.running = False

    def process_batch(self, limit: int = 20) -> int:
        """Process up to `limit` pending messages. Returns count processed."""
        rows = self.conn.execute("""
            SELECT * FROM comm_queue
            WHERE status = 'PENDING'
            ORDER BY CASE priority WHEN 'HIGH' THEN 0 WHEN 'NORMAL' THEN 1 ELSE 2 END,
                     created_at ASC
            LIMIT ?
        """, (limit,)).fetchall()

        processed = 0
        for row in rows:
            msg = dict(row)
            try:
                payload = json.loads(msg["payload"])
                handler_name = self.AGENT_HANDLERS.get(msg["recipient"])
                if handler_name:
                    handler = getattr(self, handler_name, self._handle_default)
                    result = handler(msg["sender"], payload)
                else:
                    result = self._handle_default(msg["sender"], payload)

                self.conn.execute("""
                    UPDATE comm_queue SET status='COMPLETED', processed_at=?
                    WHERE id=?
                """, (datetime.now(timezone.utc).isoformat(), msg["id"]))
                processed += 1
                print(f"  [MSG-{msg['id']}] {msg['sender']} → {msg['recipient']}: "
                      f"{payload.get('action', 'unknown')} → {result}")
            except Exception as e:
                self.conn.execute("""
                    UPDATE comm_queue SET status='FAILED', processed_at=?
                    WHERE id=?
                """, (datetime.now(timezone.utc).isoformat(), msg["id"]))
                print(f"  [ERROR] MSG-{msg['id']}: {e}")

        self.conn.commit()
        return processed

    def _handle_tiger(self, sender: str, payload: dict) -> str:
        action = payload.get("action", "")
        if action == "analyze_gr_node":
            return f"TIGER queued analysis for {payload.get('gr_id')} (ev: {payload.get('ev_id')})"
        return f"TIGER received: {action}"

    def _handle_wolf(self, sender: str, payload: dict) -> str:
        action = payload.get("action", "")
        if action == "analyze_gr_node":
            return f"WOLF queued legal attack for {payload.get('gr_id')}"
        return f"WOLF received: {action}"

    def _handle_suits(self, sender: str, payload: dict) -> str:
        return f"SUITS received ADR synthesis request from {sender}"

    def _handle_bridger(self, sender: str, payload: dict) -> str:
        return f"BRIDGER mapping cross-domain links for {payload.get('gr_id', 'unknown')}"

    def _handle_chess(self, sender: str, payload: dict) -> str:
        return f"CHESS recalculating moat score"

    def _handle_manus(self, sender: str, payload: dict) -> str:
        return f"MANUS Nexos agent task queued: {payload.get('action', 'unknown')}"

    def _handle_fetty(self, sender: str, payload: dict) -> str:
        return f"FETTY FM orchestrator received: {payload.get('scenario', 'unknown')}"

    def _handle_default(self, sender: str, payload: dict) -> str:
        return f"Unhandled message from {sender}"

    def hub_status(self) -> dict:
        pending = self.conn.execute(
            "SELECT COUNT(*) FROM comm_queue WHERE status='PENDING'"
        ).fetchone()[0]
        completed = self.conn.execute(
            "SELECT COUNT(*) FROM comm_queue WHERE status='COMPLETED'"
        ).fetchone()[0]
        agents = self.conn.execute("SELECT COUNT(*) FROM agents").fetchone()[0]
        return {
            "pending": pending,
            "completed": completed,
            "active_agents": agents,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    def run_daemon(self, interval: int = 10):
        """Run as a daemon, processing messages every `interval` seconds."""
        self.running = True
        print(f"[HUB] Communication hub processor started (interval: {interval}s)")
        while self.running:
            count = self.process_batch()
            if count > 0:
                print(f"[HUB] Processed {count} messages")
            time.sleep(interval)

    def close(self):
        self.conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="NEXUS Hub Queue Processor")
    parser.add_argument("--daemon", action="store_true", help="Run as daemon")
    parser.add_argument("--status", action="store_true", help="Show hub status")
    parser.add_argument("--batch", type=int, default=20, help="Process N messages")
    args = parser.parse_args()

    proc = HubProcessor()
    if args.status:
        status = proc.hub_status()
        print(json.dumps(status, indent=2))
    elif args.daemon:
        proc.run_daemon()
    else:
        n = proc.process_batch(args.batch)
        print(f"Processed {n} messages")
    proc.close()

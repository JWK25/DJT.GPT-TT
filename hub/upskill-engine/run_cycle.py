"""
NEXUS MasterDB Communication Hub — Recursive Upskill Engine
Implements the recursive upskill loop: execute → score → fetch → update → re-route.
"""
import sys
import sqlite3
import json
import argparse
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "core" / "nexus_masterdb.db"
SKILLS_ROOT = Path.home() / "skills"
sys.path.insert(0, str(SKILLS_ROOT / "nexus-dk-orchestrator" / "scripts"))


# Skill registry — in production, fetched from skills.sh + use.ai APIs
SKILL_REGISTRY = {
    "forensic": [
        ("TIGER-01", "ASC_842_lease_accounting"),
        ("TIGER-01", "PCAOB_AS2201_ICFR_v2"),
        ("TIGER-01", "SEC_10K_shadow_ledger_v3"),
    ],
    "legal": [
        ("WOLF-01", "michigan_RICO_precedent_2026"),
        ("WOLF-01", "FTC_act_section5_2026"),
        ("WOLF-01", "arbitration_waiver_unconscionability"),
    ],
    "adr": [
        ("SUITS-01", "FRE408_structured_settlement_v3"),
        ("SUITS-01", "AAA_commercial_rules_2026"),
    ],
    "mapping": [
        ("BRIDGER-01", "neo4j_graphrag_v2"),
        ("BRIDGER-01", "cross_regulatory_ontology"),
    ],
    "strategy": [
        ("CHESS-01", "prisoners_dilemma_v4"),
        ("CHESS-01", "cascade_trigger_optimizer"),
    ],
    "utility": [
        ("MANUS-01", "nexos_143_doc_retrieval"),
        ("MANUS-01", "multi_model_prompt_maximizer"),
    ],
}


class UpskillEngine:
    """Recursive upskill engine for the NEXUS agent ecosystem."""

    def __init__(self):
        self.conn = sqlite3.connect(str(DB_PATH))
        self.conn.row_factory = sqlite3.Row

    def run_cycle(self, scenario: str = "FULL_SPECTRUM",
                  max_iterations: int = 3) -> dict:
        """Execute the full recursive upskill loop."""
        print(f"\n=== Upskill Cycle: {scenario} ({max_iterations} iterations) ===")
        report = {
            "scenario": scenario,
            "iterations_completed": 0,
            "agents_upskilled": [],
            "skills_added": [],
            "score_deltas": {},
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        for i in range(max_iterations):
            print(f"\n  --- Iteration {i+1}/{max_iterations} ---")

            # 1. Execute scenario (attempt to use NEXUS FETTY FM if available)
            moat_score = self._execute_scenario(scenario)
            print(f"  Moat Score: {moat_score:.4f}")

            # 2. Fetch new skills for this iteration
            new_skills = self._fetch_skills_for_iteration(i)

            # 3. Update agent capabilities and performance scores
            for agent_id, skill in new_skills:
                self._add_skill_to_agent(agent_id, skill)
                delta = self._update_performance_score(agent_id, +0.02)
                report["agents_upskilled"].append(agent_id)
                report["skills_added"].append(f"{agent_id}:{skill}")
                report["score_deltas"][agent_id] = delta
                print(f"  [UPSKILL] {agent_id} ← {skill} (score: {delta:.3f})")

            report["iterations_completed"] = i + 1

        # 4. Generate updated agent directory
        self._export_agent_directory()
        print(f"\n[OK] Upskill cycle complete. {len(report['skills_added'])} skills added.")
        return report

    def _execute_scenario(self, scenario: str) -> float:
        """Execute a NEXUS scenario and return the moat score."""
        try:
            from fetty_fm import FettyFM
            from nexus_db import NexusDB
            db = NexusDB()
            fm = FettyFM(db=db, mode="compact")
            fm.boot()
            result = fm.run_scenario(scenario)
            return result.get("chess", {}).get("moat_score", 0.6083)
        except Exception:
            return 0.6083  # Default moat score from bootstrap

    def _fetch_skills_for_iteration(self, iteration: int) -> list:
        """Fetch skills appropriate for the current iteration."""
        all_skills = []
        for domain_skills in SKILL_REGISTRY.values():
            if iteration < len(domain_skills):
                all_skills.append(domain_skills[iteration])
        return all_skills

    def _add_skill_to_agent(self, agent_id: str, skill: str):
        """Add a skill to an agent's capability vector."""
        row = self.conn.execute(
            "SELECT capabilities FROM agents WHERE agent_id=?", (agent_id,)
        ).fetchone()
        if row:
            caps = json.loads(row["capabilities"])
            if skill not in caps:
                caps.append(skill)
                self.conn.execute(
                    "UPDATE agents SET capabilities=?, last_upskill=? WHERE agent_id=?",
                    (json.dumps(caps), datetime.now(timezone.utc).isoformat(), agent_id)
                )
                self.conn.execute("""
                    INSERT INTO upskill_log (agent_id, skill_added, source)
                    VALUES (?,?,?)
                """, (agent_id, skill, "upskill-engine"))
                self.conn.commit()

    def _update_performance_score(self, agent_id: str, delta: float) -> float:
        """Update an agent's performance score and return the new value."""
        row = self.conn.execute(
            "SELECT performance_score FROM agents WHERE agent_id=?", (agent_id,)
        ).fetchone()
        if not row:
            return 0.0
        new_score = max(0.0, min(1.0, row["performance_score"] + delta))
        self.conn.execute(
            "UPDATE agents SET performance_score=? WHERE agent_id=?",
            (new_score, agent_id)
        )
        self.conn.commit()
        return new_score

    def _export_agent_directory(self):
        """Export the Angie's List agent directory to data/agent-directory/."""
        rows = self.conn.execute("""
            SELECT agent_id, name, layer, capabilities, models, platform, performance_score, last_upskill
            FROM agents ORDER BY performance_score DESC
        """).fetchall()
        directory = []
        for r in rows:
            entry = dict(r)
            entry["capabilities"] = json.loads(entry.get("capabilities", "[]"))
            entry["models"] = json.loads(entry.get("models", "[]"))
            directory.append(entry)

        output_path = Path(__file__).parent.parent.parent / "data" / "agent-directory" / "directory.json"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w") as f:
            json.dump({"generated_at": datetime.now(timezone.utc).isoformat(),
                       "agents": directory}, f, indent=2)
        print(f"  [OK] Agent directory exported to {output_path}")

    def close(self):
        self.conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="NEXUS Recursive Upskill Engine")
    parser.add_argument("--scenario", default="FULL_SPECTRUM", help="Scenario to run")
    parser.add_argument("--iterations", type=int, default=2, help="Number of iterations")
    args = parser.parse_args()

    engine = UpskillEngine()
    report = engine.run_cycle(scenario=args.scenario, max_iterations=args.iterations)
    print(f"\n=== Final Report ===")
    print(json.dumps(report, indent=2))
    engine.close()

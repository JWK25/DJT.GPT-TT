"""
NEXUS MasterDB — Angie's List Agent Directory Generator
Produces a ranked, human-readable directory of all agents by domain and performance.
"""
import sqlite3
import json
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).parent.parent.parent / "hub" / "core" / "nexus_masterdb.db"
OUTPUT_DIR = Path(__file__).parent


def generate_directory():
    """Generate the full Angie's List-style agent directory."""
    if not DB_PATH.exists():
        print(f"[ERROR] MasterDB not found at {DB_PATH}")
        print("Run: python hub/core/bootstrap.py first")
        return

    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row

    # Fetch all agents sorted by performance score
    agents = conn.execute("""
        SELECT agent_id, name, layer, capabilities, models, platform,
               nexos_agent_id, performance_score, last_upskill, created_at
        FROM agents
        ORDER BY performance_score DESC
    """).fetchall()

    # Fetch all subagents
    subagents = conn.execute("""
        SELECT subagent_id, name, domain, skills, tools, models,
               parent_agent, performance_score, last_upskill
        FROM subagents
        ORDER BY performance_score DESC
    """).fetchall()

    # Build directory
    directory = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "title": "NEXUS Agent Directory — Angie's List Style",
        "description": "Ranked directory of all AI agents by domain expertise and performance",
        "total_agents": len(agents),
        "total_subagents": len(subagents),
        "agents": [],
        "subagents": [],
    }

    for i, a in enumerate(agents):
        entry = dict(a)
        entry["rank"] = i + 1
        entry["capabilities"] = json.loads(entry.get("capabilities", "[]"))
        entry["models"] = json.loads(entry.get("models", "[]"))
        entry["top_skills"] = entry["capabilities"][:3]
        entry["rating_stars"] = "★" * round(entry["performance_score"] * 5)
        directory["agents"].append(entry)

    for a in subagents:
        entry = dict(a)
        entry["skills"] = json.loads(entry.get("skills", "[]"))
        entry["tools"] = json.loads(entry.get("tools", "[]"))
        entry["models"] = json.loads(entry.get("models", "[]"))
        directory["subagents"].append(entry)

    conn.close()

    # Save JSON
    json_path = OUTPUT_DIR / "directory.json"
    with open(json_path, "w") as f:
        json.dump(directory, f, indent=2)

    # Save Markdown
    md_path = OUTPUT_DIR / "DIRECTORY.md"
    with open(md_path, "w") as f:
        f.write(f"# NEXUS Agent Directory\n\n")
        f.write(f"> Generated: {directory['generated_at']}\n\n")
        f.write(f"## Master Agents ({directory['total_agents']})\n\n")
        f.write("| Rank | Agent | Domain | Score | Rating | Top Skills | Platform |\n")
        f.write("|---|---|---|---|---|---|---|\n")
        for a in directory["agents"]:
            skills_str = ", ".join(a["top_skills"][:2])
            f.write(f"| {a['rank']} | **{a['name']}** | {a['layer']} | "
                    f"{a['performance_score']:.3f} | {a['rating_stars']} | "
                    f"{skills_str} | {a['platform']} |\n")

        if directory["subagents"]:
            f.write(f"\n## SubAgents ({directory['total_subagents']})\n\n")
            f.write("| SubAgent | Domain | Parent | Score | Top Tools |\n")
            f.write("|---|---|---|---|---|\n")
            for s in directory["subagents"]:
                tools_str = ", ".join(s["tools"][:2]) if s["tools"] else "—"
                f.write(f"| {s['name']} | {s['domain']} | {s.get('parent_agent','—')} | "
                        f"{s['performance_score']:.3f} | {tools_str} |\n")

    print(f"[OK] Directory generated:")
    print(f"     JSON: {json_path}")
    print(f"     Markdown: {md_path}")
    print(f"\n  {directory['total_agents']} agents ranked by performance score")


if __name__ == "__main__":
    generate_directory()

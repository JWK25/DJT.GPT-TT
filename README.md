# NEXUS MasterDB Communication Hub

> **Classification:** Attorney Work Product | FRE 408 Protected | Internal Use Only
> **Inspired by:** Angie's List — a ranked, trusted directory of specialized service providers

## Overview

The **NEXUS MasterDB Communication Hub** is the central nervous system of the multi-platform Agent+SubAgent ecosystem. Like Angie's List, it maintains a **ranked, reviewed directory of AI agents** — each rated by domain expertise, performance score, and tool integrations — and routes incoming tasks to the most capable agent automatically.

This repository serves as both the **live operational hub** (real-time agent communication queue, evidence ingestion, upskill cycles) and the **latent knowledge store** (historical artifacts, agent evolution logs, GitHub Codex sync).

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│              ANGIE'S LIST AGENT DIRECTORY                   │
│  domain → ranked agents → performance scores → auto-route  │
├─────────────────────────────────────────────────────────────┤
│  LIVE LAYER          │  LATENT LAYER                        │
│  comm-queue/         │  data/evidence/                      │
│  hub/agents/         │  data/gr-nodes/                      │
│  hub/upskill-engine/ │  devtools/schemas/                   │
│  nexos-gateway/      │  devtools/copilot-prompts/           │
└─────────────────────────────────────────────────────────────┘
```

## Repository Structure

| Directory | Purpose |
|---|---|
| `hub/core/` | MasterDB engine (SQLite), bootstrap scripts |
| `hub/agents/` | One directory per master agent with config + prompts |
| `hub/subagents/` | SubAgent registry and capability vectors |
| `hub/comm-queue/` | Inter-agent message queue processor |
| `hub/upskill-engine/` | Recursive upskill loop scripts |
| `data/evidence/` | Canonical evidence register (JSON artifacts) |
| `data/gr-nodes/` | GR node registry and health logs |
| `data/bridges/` | Cross-domain bridge inventory |
| `data/chess-state/` | CHESS moat calculator state snapshots |
| `data/agent-directory/` | Angie's List agent directory exports |
| `devtools/schemas/` | JSON Schema files for all data contracts |
| `devtools/copilot-prompts/` | GitHub Copilot prompt templates per agent |
| `devtools/graph/` | Neo4j/graph exports for visualization |
| `devtools/llm-outputs/` | Raw LLM response artifacts |
| `nexos-gateway/` | Nexos.ai API integration scripts |
| `github-sync/` | GitHub Actions sync utilities |
| `.github/workflows/` | Automated CI/CD workflows |
| `docs/` | Architecture documentation |

## Quick Start

```bash
# 1. Bootstrap the MasterDB
python hub/core/bootstrap.py

# 2. Start the communication hub
python hub/comm-queue/processor.py --daemon

# 3. Run a recursive upskill cycle
python hub/upskill-engine/run_cycle.py --scenario SETTLEMENT_72HR --iterations 3

# 4. Generate the Angie's List agent directory
python data/agent-directory/generate_directory.py

# 5. Sync to GitHub
python github-sync/push_artifacts.py
```

## Agent Directory (Angie's List)

The agent directory ranks all agents by domain and performance score:

| Rank | Domain | Agent | Score | Top Skills | Platform |
|---|---|---|---|---|---|
| 1 | orchestration | FETTY FM | 0.850 | scenario_selection, task_routing | local |
| 2 | forensic | TIGER | 0.820 | ASC_810_VIE, ASC_606_revenue | local/Gemini |
| 3 | legal | WOLF | 0.810 | michigan_unconscionability, UDAP | local/Claude |
| 4 | adr | SUITS | 0.800 | settlement_band_calc, FRE408 | local/GPT-5 |
| 5 | mapping | BRIDGER | 0.780 | cross_domain_linking | local/Gemini |
| 6 | strategy | CHESS | 0.770 | moat_score_calc, rule_pressure | local/Claude |
| 7 | utility | MANUS | 0.750 | document_analysis, multi_model | Nexos.ai |

## GitHub Actions Workflows

| Workflow | Trigger | Purpose |
|---|---|---|
| `nightly_sync.yml` | Daily 02:00 UTC | Export all DB artifacts to `/data` |
| `evidence_ingestion.yml` | Push to `data/evidence/` | Validate and ingest new evidence |
| `upskill_cycle.yml` | Weekly Sunday | Run recursive upskill loop |
| `adr_package_generator.yml` | Manual dispatch | Generate full ADR package |
| `chess_moat_monitor.yml` | Daily 06:00 UTC | Update moat scores and alert on changes |
| `nexos_sync.yml` | Push to `hub/agents/` | Sync agent configs to Nexos.ai |

## Multi-Platform Integration

| Platform | Integration | Purpose |
|---|---|---|
| **Nexos.ai** | `nexos-gateway/nexos_client.py` | Cloud agent deployment, 143 DK docs |
| **GitHub Copilot** | `devtools/copilot-prompts/` | Context-aware coding assistance |
| **Anthropic Claude** | Direct API | WOLF, SUITS, CHESS, FETTY FM |
| **OpenAI GPT-5** | Direct API | SUITS, FETTY FM fallback |
| **Google Gemini** | Direct API | TIGER, BRIDGER |
| **CourtListener MCP** | MCP server | Legal precedent lookup |
| **Perplexity** | `perplexity-py` | Real-time regulatory news |

## Security

All outputs are protected under FRE 408 (settlement negotiations privilege) and constitute attorney work product. The `devtools/` directory is excluded from public access via `.gitignore` patterns and branch protection rules.

## License

Internal use only. All rights reserved.

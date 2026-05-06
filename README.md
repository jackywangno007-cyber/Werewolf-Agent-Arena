# Werewolf Agent Arena 🐺

**Multi-Agent Werewolf Game Engine** — A CLI-based framework for running AI-powered werewolf (狼人杀) games with information isolation.

## V0.1 Features

- ✅ 5-player simplified werewolf game: 1 Werewolf, 1 Seer, 3 Villagers
- ✅ Complete game loop: Night → Day Discussion → Voting → Exile → Win Check
- ✅ State machine with clear phase transitions
- ✅ **Information isolation**: agents only see what they should know
- ✅ Rule-based agents with role-specific strategies
- ✅ Reproducible games with seed support
- ✅ LLM client placeholder for future AI integration
- ✅ 35 passing tests across 3 test files

## Project Structure

```
werewolf_arena/
├── __init__.py              # Package metadata
├── cli.py                   # CLI entry point
├── game/
│   ├── __init__.py
│   ├── engine.py            # Game state machine & loop
│   ├── state.py             # GameState, PlayerState, Phase enums
│   ├── roles.py             # Role & Team enums
│   ├── rules.py             # Win conditions, validation
│   └── events.py            # Night/Day event records
├── agents/
│   ├── __init__.py
│   ├── base.py              # BaseAgent abstract class
│   ├── rule_based_agent.py  # Heuristic agents (no LLM needed)
│   └── prompts.py           # LLM prompt templates (placeholder)
├── memory/
│   ├── __init__.py
│   └── memory.py            # Agent memory storage
├── llm/
│   ├── __init__.py
│   └── model_client.py      # Dummy & OpenAI-compatible clients
└── utils/
    ├── __init__.py
    └── logger.py            # Logging utilities

tests/
├── test_rules.py
├── test_engine.py
└── test_information_visibility.py

docs/
└── v0.1_design.md
```

## Quick Start

### Prerequisites

- Python 3.10+
- (Optional) `pydantic` for data validation

### Setup

```bash
# Clone the repo
git clone https://github.com/jackywangno007-cyber/Werewolf-Agent-Arena.git
cd Werewolf-Agent-Arena

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# or
.venv\Scripts\activate     # Windows

# Install package
pip install -e .
```

### Run a Game

```bash
# Default 5-player game
python -m werewolf_arena.cli

# With custom seed and max rounds
python -m werewolf_arena.cli --seed 42 --max-rounds 5

# Custom player count
python -m werewolf_arena.cli --players 5 --seed 123
```

### Run Tests

```bash
pip install pytest
pytest tests/ -v
```

All 35 tests should pass.

## Game Flow

1. **INIT** — 5 players created, roles randomly assigned
2. **NIGHT** — Werewolf kills, Seer checks
3. **DAY DISCUSSION** — All alive players speak
4. **VOTING** — Each alive player votes
5. **EXILE** — Highest vote-getter is exiled
6. **CHECK_WIN** — Check win conditions, or go to next round

## Information Isolation

This is the **core design feature**. The Game Master holds the full game state, but each agent only receives:

| Player Role | Knows Self | Knows Others' Roles | Seer Results | Kill Target |
|-------------|-----------|---------------------|--------------|-------------|
| Werewolf    | ✅ Wolf   | ❌                   | ❌            | ✅ (own)    |
| Seer        | ✅ Seer   | ❌                   | ✅            | ❌           |
| Villager    | ✅ Vill.  | ❌                   | ❌            | ❌           |

All players see: public speeches, vote records, death announcements.

## Current Limitations (V0.1)

- No human player support
- No web UI
- No real LLM integration (rule-based agents only)
- Simplified roles (no Witch, Hunter, Guard)
- Single werewolf (no werewolf teammate coordination)
- No persistent game history / database

## Roadmap

| Version | Feature |
|---------|---------|
| **V0.2** | Human player joining via CLI input |
| **V0.3** | Web-based game rooms (FastAPI + WebSocket) |
| **V0.4** | DeepSeek / Qwen / OpenAI LLM agent integration |
| **V0.5** | Complex roles: Witch, Hunter, Guard |
| **V0.6** | Agent win-rate evaluation & post-game analysis |
| **V0.7** | Tournament mode & leaderboard |

## License

MIT

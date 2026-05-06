# Werewolf Agent Arena 🐺

**多智能体狼人杀实验场** — 让多个 AI Agent 扮演狼人、村民、预言家等角色，通过发言、推理、投票完成完整游戏流程的 CLI 竞技框架。

> A Multi-Agent Werewolf Game Arena where AI agents play as Werewolf, Villager, Seer, and more — engaging in discussion, reasoning, and voting to complete full game rounds.

## V0.1 已实现能力

- ✅ **5 人基础对局**：1 狼人 + 1 预言家 + 3 村民
- ✅ **完整游戏循环**：夜晚 → 白天发言 → 投票 → 放逐 → 胜负判定
- ✅ **状态机驱动**：7 阶段状态机 (INIT → NIGHT → DAY_DISCUSSION → VOTING → EXILE → CHECK_WIN → GAME_OVER)
- ✅ **信息隔离机制**：Agent 只能看到自己应知的信息，无法获取完整 GameState
- ✅ **规则化 Agent**：狼人伪装、预言家查验、村民推理等角色策略
- ✅ **Agent 接口雏形**：speak / vote / night_action 标准接口，为后续 LLM 接入预留
- ✅ **可复现对局**：支持 --seed 固定随机种子
- ✅ **LLM 客户端占位**：无 API Key 时默认使用规则化 Agent，保证零依赖可运行
- ✅ **35 个测试用例**：覆盖规则、引擎、信息隔离三大模块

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

## 后续 Roadmap

| 版本 | 目标 | 核心内容 |
|------|------|----------|
| **V0.2** | 更像真实对局的多智能体推理竞技场 | 完整夜晚行动链、Agent 记忆系统、讨论投票机制强化、游戏日志持久化、可插拔模型接口、基础评测指标 |
| **V0.3** | 人类玩家加入 | CLI 交互式人类玩家、人机混合对局 |
| **V0.4** | LLM Agent 接入 | DeepSeek / Qwen / OpenAI-compatible 模型驱动 Agent |
| **V0.5** | 复杂角色扩展 | 女巫、猎人、守卫等进阶角色及技能 |
| **V0.6** | Web 界面 | FastAPI + WebSocket 实时游戏房间 |
| **V0.7** | 评测与竞技 | Agent 胜率统计、赛后复盘报告、排行榜 |

## License

MIT

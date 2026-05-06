# Werewolf Agent Arena 🐺

**多智能体狼人杀实验场** — 让多个 AI Agent 扮演狼人、村民、预言家等角色，通过发言、推理、投票完成完整游戏流程的 CLI 竞技框架。

> A Multi-Agent Werewolf Game Arena where AI agents play as Werewolf, Villager, Seer, and more — engaging in discussion, reasoning, and voting to complete full game rounds.

## V0.2 新增能力

- ✅ **6 人标准对局**：2 狼人 + 1 预言家 + 1 女巫 + 1 猎人 + 1 村民
- ✅ **5 种角色**：狼人、村民、预言家、女巫（救药/毒药）、猎人（死亡开枪）
- ✅ **夜晚行动链**：狼人击杀 → 女巫救/毒 → 预言家查验 → 死亡结算
- ✅ **Agent 记忆系统**：怀疑度网络、信任度网络、推理日志
- ✅ **投票理由**：每个 Agent 投票时输出理由
- ✅ **结构化日志**：JSONL 事件日志 + Markdown 复盘文件
- ✅ **信息隔离增强**：狼人互知队友、女巫知药水状态、预言家知查验结果
- ✅ **72 个测试用例**：覆盖角色/夜晚/白天/记忆/日志五大模块

## V0.1 已有能力

- ✅ **5 人基础对局**：1 狼人 + 1 预言家 + 3 村民
- ✅ **完整游戏循环**：夜晚 → 白天发言 → 投票 → 放逐 → 胜负判定
- ✅ **状态机驱动**：10+ 阶段状态机（含子阶段）
- ✅ **信息隔离机制**：Agent 只能看到自己应知的信息
- ✅ **规则化 Agent**：狼人伪装、预言家查验、村民推理等角色策略
- ✅ **可复现对局**：支持 --seed 固定随机种子
- ✅ **LLM 客户端占位**：无 API Key 时默认使用规则化 Agent，零依赖可运行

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
│   └── memory.py            # Agent memory with suspicion/trust networks
├── llm/
│   ├── __init__.py
│   └── model_client.py      # Dummy & OpenAI-compatible clients
├── logging/                 # V0.2: game logging
│   ├── __init__.py
│   ├── jsonl_logger.py      # Structured JSONL event logger
│   └── replay_writer.py     # Markdown replay generator
└── utils/
    ├── __init__.py
    └── logger.py            # Logging utilities

tests/
├── test_rules.py
├── test_engine.py
├── test_information_visibility.py
├── test_night_actions.py      # V0.2
├── test_day_voting.py         # V0.2
├── test_memory.py             # V0.2
└── test_logging.py            # V0.2

docs/
├── v0.1_design.md
└── v0.2-design.md

runs/                          # V0.2: game output (gitignored)
└── .gitkeep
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
# 5-player game (V0.1 compatible)
python -m werewolf_arena.cli

# 6-player standard game (V0.2)
python -m werewolf_arena.cli --players 6 --seed 42

# With log export
python -m werewolf_arena.cli --players 6 --seed 42 --export-log

# Show all role assignments
python -m werewolf_arena.cli --players 6 --seed 42 --show-roles
```

### Run Tests

```bash
pip install pytest
pytest tests/ -v
```

All 72 tests should pass.

## Game Flow

1. **INIT** — Players created, roles randomly assigned
2. **NIGHT_WEREWOLF** — Werewolves choose kill target
3. **NIGHT_WITCH** — Witch may save or poison
4. **NIGHT_SEER** — Seer checks a player's alignment
5. **DEATH RESOLUTION** — Kill + poison + hunter revenge applied
6. **DAY_DISCUSSION** — All alive players speak
7. **VOTING** — Each alive player votes with reason
8. **EXILE** — Highest vote-getter exiled (hunter may revenge)
9. **CHECK_WIN** — Check conditions or go to next round

## Information Isolation

This is the **core design feature**. The Game Master holds the full game state, but each agent only receives:

| Player Role | Knows Self | Knows Others' Roles | Seer Results | Kill Target |
|-------------|-----------|---------------------|--------------|-------------|
| Werewolf    | ✅ Wolf   | ❌                   | ❌            | ✅ (own)    |
| Seer        | ✅ Seer   | ❌                   | ✅            | ❌           |
| Villager    | ✅ Vill.  | ❌                   | ❌            | ❌           |

All players see: public speeches, vote records, death announcements.

## Current Limitations (V0.2)

- Agent 仍是 rule-based，推理能力较简单
- 还没有接入真实 LLM（接口已预留）
- 前端可视化尚未实现
- 无守卫角色（V0.3 计划）
- 无人类玩家交互
- 评测指标仍处于初步阶段（需多局统计）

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

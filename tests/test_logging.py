"""Tests for V0.2 game logging and replay export."""

import os
import json
import tempfile
from werewolf_arena.logging.jsonl_logger import JSONLGameLogger
from werewolf_arena.logging.replay_writer import ReplayWriter
from werewolf_arena.game.engine import GameEngine
from werewolf_arena.game.roles import Role
from werewolf_arena.agents.rule_based_agent import RuleBasedAgent


class TestJSONLLogger:

    def test_start_game_creates_file(self):
        """JSONL logger creates a log file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            logger = JSONLGameLogger(log_dir=tmpdir)
            game_id = logger.start_game()
            logger.close()

            assert os.path.exists(logger.get_file_path())
            assert game_id.startswith("game_")

    def test_write_events(self):
        """Events are written to JSONL file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            logger = JSONLGameLogger(log_dir=tmpdir)
            logger.start_game()
            logger.write_event({"event_type": "test", "data": 123})
            logger.close()

            with open(logger.get_file_path(), "r", encoding="utf-8") as f:
                lines = f.readlines()
            assert len(lines) >= 2  # start + test event

    def test_jsonl_is_valid(self):
        """Each line is valid JSON."""
        with tempfile.TemporaryDirectory() as tmpdir:
            logger = JSONLGameLogger(log_dir=tmpdir)
            logger.start_game()
            logger.write_event({"event_type": "night_start", "round": 1})
            logger.close()

            with open(logger.get_file_path(), "r", encoding="utf-8") as f:
                for line in f:
                    data = json.loads(line)
                    assert isinstance(data, dict)


class TestReplayWriter:

    def test_generates_markdown(self):
        """Replay writer generates a Markdown file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = ReplayWriter(log_dir=tmpdir)
            path = writer.write_replay(
                game_id="test_game",
                player_order=["P1", "P2"],
                players={
                    "P1": type("P", (), {"role": Role.WEREWOLF})(),
                    "P2": type("P", (), {"role": Role.VILLAGER})(),
                },
                events=[
                    {"event_type": "game_start", "round": 0,
                        "detail": {"num_players": 2}},
                    {"event_type": "night_start", "round": 1},
                    {"event_type": "werewolf_kill", "round": 1, "target": "P2"},
                ],
                game_log=["Night 1", "P2 died."],
                winner="evil",
                win_reason="Werewolves outnumber good players.",
                round_number=1,
            )

            assert os.path.exists(path)
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            assert "Werewolf Agent Arena" in content
            assert "🐺" in content


class TestGameEventRecording:

    def test_engine_records_events(self):
        """Game engine records structured events."""
        engine = GameEngine(num_players=5, seed=42, max_rounds=5)
        engine.init_game()

        for i, name in enumerate(engine.state.player_order):
            agent = RuleBasedAgent(name=name, seed=42 + i)
            engine.register_agent(
                name=name,
                night_action_fn=agent.night_action,
                speak_fn=agent.speak,
                vote_fn=agent.vote,
                witch_action_fn=agent.witch_action,
            )

        engine.run_game_loop()
        assert len(engine.state.events) > 0

    def test_events_do_not_leak_roles(self):
        """Public events should not expose hidden roles."""
        engine = GameEngine(num_players=5, seed=42, max_rounds=5)
        engine.init_game()

        for i, name in enumerate(engine.state.player_order):
            agent = RuleBasedAgent(name=name, seed=42 + i)
            engine.register_agent(
                name=name,
                night_action_fn=agent.night_action,
                speak_fn=agent.speak,
                vote_fn=agent.vote,
                witch_action_fn=agent.witch_action,
            )

        engine.run_game_loop()

        # Events visible to agents (vote, exile, speech) should not contain role names.
        # game_start internally stores distribution — that's OK, it's not sent to agents.
        for event in engine.state.events:
            etype = event.get("event_type", "")
            if etype in ("vote", "exile"):
                event_str = json.dumps(event, ensure_ascii=False)
                assert "werewolf" not in event_str.lower()

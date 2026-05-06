"""Tests for V0.2 agent memory and reasoning."""

import pytest
from werewolf_arena.memory.memory import AgentMemory
from werewolf_arena.agents.rule_based_agent import RuleBasedAgent
from werewolf_arena.game.roles import Role


class TestAgentMemory:
    """Tests for the enhanced AgentMemory."""

    def test_suspicion_network(self):
        """Suspicion can be updated and queried."""
        mem = AgentMemory()
        mem.update_suspicion("Player_1", 0.3)
        mem.update_suspicion("Player_2", -0.2)

        assert mem.suspicion_network["Player_1"] == 0.8
        assert mem.suspicion_network["Player_2"] == 0.3

    def test_trust_network(self):
        """Trust can be updated and queried."""
        mem = AgentMemory()
        mem.update_trust("Player_1", 0.4)
        assert mem.trust_network["Player_1"] == 0.9

    def test_get_most_suspicious(self):
        """get_most_suspicious returns the highest suspicion player."""
        mem = AgentMemory()
        mem.update_suspicion("Player_A", 0.1)
        mem.update_suspicion("Player_B", 0.5)
        mem.update_suspicion("Player_C", 0.3)

        result = mem.get_most_suspicious(["Player_A", "Player_B", "Player_C"])
        assert result == "Player_B"

    def test_record_claim(self):
        """Claimed roles are tracked."""
        mem = AgentMemory()
        mem.record_claim("Player_1", "seer")
        assert mem.claimed_roles["Player_1"] == "seer"

    def test_reasoning_log(self):
        """Reasoning steps are recorded."""
        mem = AgentMemory()
        mem.record_reasoning("Player_1 voted strangely")
        assert len(mem.reasoning_log) == 1

    def test_clamping(self):
        """Suspicion is clamped to [0.0, 1.0]."""
        mem = AgentMemory()
        mem.update_suspicion("P1", 2.0)
        mem.update_suspicion("P2", -2.0)
        assert mem.suspicion_network["P1"] == 1.0
        assert mem.suspicion_network["P2"] == 0.0

    def test_vote_pattern_detection(self):
        """Vote patterns can be analyzed."""
        mem = AgentMemory()
        mem.record_votes({"P1": "P2", "P2": "P1"})
        mem.record_votes({"P1": "P2", "P3": "P1"})

        patterns = mem.detect_vote_patterns()
        assert "P1" in patterns
        assert patterns["P1"] == ["P2", "P2"]


class TestMemoryIsolation:
    """Tests that each agent has independent memory."""

    def test_agents_have_separate_memory(self):
        """Different agents have different memory instances."""
        a1 = RuleBasedAgent(name="Agent_1", seed=42)
        a2 = RuleBasedAgent(name="Agent_2", seed=99)

        a1.memory.update_suspicion("Player_X", 0.5)
        assert a2.memory.suspicion_network.get("Player_X", 0.5) == 0.5

    def test_observe_updates_suspicion(self):
        """Observing a seer check result updates suspicion."""
        agent = RuleBasedAgent(name="Seer_1", seed=42)
        obs = {
            "public_state": {"alive_players": ["P1", "P2", "P3"], "votes": {}},
            "private_info": {
                "my_role": "seer",
                "my_seer_check": {"target": "P1", "result": "evil"},
            },
        }
        agent.observe(obs)
        assert agent.memory.suspicion_network["P1"] > 0.8

    def test_public_info_recorded(self):
        """Public events are recorded in memory."""
        agent = RuleBasedAgent(name="Player_1", seed=42)
        obs = {
            "public_state": {
                "alive_players": ["P1", "P2", "P3"],
                "speeches": [("P2", "I'm suspicious of P3")],
                "votes": {"P2": "P3"},
            },
            "private_info": {"my_role": "villager"},
        }
        agent.observe(obs)
        assert len(agent.memory.observations) == 1
        assert len(agent.memory.speeches_heard) == 1

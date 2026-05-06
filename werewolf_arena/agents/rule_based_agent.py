"""Rule-based agent implementations for V0.1.

These agents use simple heuristics instead of LLM calls.
They serve as the default fallback when no API key is configured.
"""

import random
from typing import Optional

from werewolf_arena.agents.base import BaseAgent
from werewolf_arena.game.roles import Role


class RuleBasedAgent(BaseAgent):
    """A rule-based agent that uses simple heuristics for decisions.

    This agent does NOT use any LLM. It makes decisions based on
    hardcoded strategies per role.
    """

    def __init__(self, name: str, seed: int | None = None):
        super().__init__(name=name)
        self._rng = random.Random(seed)

    # ── Memory-driven observation (V0.2) ───────────────────

    def observe(self, observation: dict) -> None:
        """Record observation and update suspicion/trust networks."""
        super().observe(observation)

        pub = observation.get("public_state", {})
        private = observation.get("private_info", {})

        # Update suspicion based on known evil players (seer check)
        check = private.get("my_seer_check")
        if check and check.get("result") == "evil":
            target = check.get("target")
            self.memory.update_suspicion(target, 0.8)
            self.memory.record_reasoning(
                f"Seer check: {target} is evil → high suspicion")

        if check and check.get("result") == "good":
            target = check.get("target")
            self.memory.update_trust(target, 0.5)
            self.memory.record_reasoning(
                f"Seer check: {target} is good → increased trust")

        # Update suspicion based on voting patterns
        votes = pub.get("votes", {})
        for voter, target in votes.items():
            if voter != self.name:
                # Someone voting for me increases suspicion
                if target == self.name:
                    self.memory.update_suspicion(voter, 0.15)
                    self.memory.record_reasoning(
                        f"{voter} voted for me → slight suspicion")

    def _get_role(self, observation: dict) -> Role:
        """Extract my role from observation."""
        private = observation.get("private_info", {})
        role_str = private.get("my_role", "villager")
        return Role(role_str)

    def _get_alive(self, observation: dict) -> list[str]:
        pub = observation.get("public_state", {})
        return pub.get("alive_players", [])

    # ── Night Action ───────────────────────────────────────

    def night_action(
        self, observation: dict, candidates: list[str]
    ) -> str | None:
        role = self._get_role(observation)
        if role == Role.VILLAGER:
            return None
        if role == Role.WEREWOLF:
            return self._werewolf_night_action(observation, candidates)
        if role == Role.SEER:
            return self._seer_night_action(observation, candidates)
        if role == Role.WITCH:
            return None  # Witch uses witch_action() instead
        if role == Role.HUNTER:
            return self._hunter_revenge_action(observation, candidates)
        return None

    # ── Witch Action (V0.2) ────────────────────────────────

    def witch_action(self, observation: dict) -> dict:
        """Witch decides whether to save or poison.

        Returns: {"save": bool, "poison_target": str|None}

        Simple rule: use antidote on first kill; poison a random player later.
        """
        private = observation.get("private_info", {})
        if private.get("my_role") != "witch":
            return {"save": False, "poison_target": None}

        has_antidote = private.get("has_antidote", False)
        has_poison = private.get("has_poison", False)
        kill_target = private.get("tonight_kill_target")

        action = {"save": False, "poison_target": None}

        # Always save the first kill if antidote available
        if has_antidote and kill_target:
            action["save"] = True

        # Use poison randomly (50% chance) on a non-self player
        if has_poison and self._rng.random() < 0.3:
            alive = observation.get(
                "public_state", {}).get("alive_players", [])
            candidates = [
                p for p in alive
                if p != private.get("my_name") and p != kill_target
            ]
            if candidates:
                action["poison_target"] = self._rng.choice(candidates)

        return action

    def _werewolf_night_action(
        self, observation: dict, candidates: list[str]
    ) -> str:
        """Werewolf: pick a random non-werewolf alive player to kill."""
        # In V0.1, werewolf doesn't know teammates, so just pick randomly
        # from non-self candidates (engine already filters out werewolves).
        if candidates:
            return self._rng.choice(candidates)
        return candidates[0] if candidates else None

    def _seer_night_action(
        self, observation: dict, candidates: list[str]
    ) -> str:
        """Seer: pick a random alive player to check."""
        if candidates:
            return self._rng.choice(candidates)
        return candidates[0] if candidates else None

    def _hunter_revenge_action(
        self, observation: dict, candidates: list[str]
    ) -> str:
        """Hunter: when dying, shoot a random player."""
        if candidates:
            return self._rng.choice(candidates)
        return ""

    # ── Speak ──────────────────────────────────────────────

    def speak(self, observation: dict) -> str:
        role = self._get_role(observation)
        if role == Role.WEREWOLF:
            return self._werewolf_speak(observation)
        if role == Role.SEER:
            return self._seer_speak(observation)
        if role == Role.WITCH:
            return self._witch_speak(observation)
        if role == Role.HUNTER:
            return self._hunter_speak(observation)
        return self._villager_speak(observation)

    def _werewolf_speak(self, observation: dict) -> str:
        """Werewolf: pretend to be a villager, deflect suspicion."""
        pub = observation.get("public_state", {})
        alive = self._get_alive(observation)
        speeches = pub.get("speeches", [])
        death = pub.get("death_announcement", "")

        phrases = [
            f"I'm just a simple villager. Let's find the werewolf.",
            f"I didn't hear anything suspicious last night. We should be careful.",
            f"I think we should look at voting patterns. Someone might be hiding something.",
            f"Let's stay calm and analyze. The werewolf could be anyone.",
            f"I'm concerned about what happened last night. We need to work together.",
        ]
        return self._rng.choice(phrases)

    def _seer_speak(self, observation: dict) -> str:
        """Seer: share check results cautiously."""
        private = observation.get("private_info", {})
        check = private.get("my_seer_check")

        if check:
            target = check.get("target", "someone")
            result = check.get("result", "unknown")
            if result == "evil":
                return (
                    f"I have reason to believe {target} is suspicious. "
                    f"I checked them and they are on the evil side."
                )
            else:
                return (
                    f"I checked {target} and they appear to be innocent. "
                    f"I trust them for now."
                )
        return (
            "I'm the Seer. I used my ability last night but "
            "I'll share results when the time is right."
        )

    def _villager_speak(self, observation: dict) -> str:
        """Villager: speculate based on public info."""
        pub = observation.get("public_state", {})
        alive = self._get_alive(observation)
        exiled = pub.get("exiled_player")

        phrases = [
            f"I'm a villager. Let's discuss and find the werewolf together.",
            f"We need to pay attention to who's been quiet. Quiet players are suspicious.",
            f"I'm not sure who to trust yet. Let's hear what everyone has to say.",
            f"Let's think about the voting from last round. That might give us clues.",
            f"I'm watching everyone's behavior closely. The werewolf will slip up.",
        ]
        return self._rng.choice(phrases)

    def _witch_speak(self, observation: dict) -> str:
        """Witch: cautious speech, may hint at potion usage."""
        private = observation.get("private_info", {})
        has_antidote = private.get("has_antidote", False)
        has_poison = private.get("has_poison", False)

        phrases = [
            f"I have some information that might be useful later.",
            f"Let's be careful with our votes. We don't want to exile the wrong person.",
            f"I'm watching and listening. Some things don't add up.",
            f"We need to work together to find the werewolves.",
        ]
        return self._rng.choice(phrases)

    def _hunter_speak(self, observation: dict) -> str:
        """Hunter: confident speech."""
        phrases = [
            f"I'm confident we can find the werewolf if we work together.",
            f"Let's not waste time. Who do we suspect?",
            f"I'm ready to take action if needed. Let's vote wisely.",
            f"Someone here is lying. We need to figure out who.",
        ]
        return self._rng.choice(phrases)

    # ── Vote ───────────────────────────────────────────────

    def vote(self, observation: dict, candidates: list[str]) -> str:
        role = self._get_role(observation)
        if role == Role.WEREWOLF:
            return self._werewolf_vote(observation, candidates)
        if role == Role.SEER:
            return self._seer_vote(observation, candidates)
        if role == Role.WITCH:
            return self._witch_vote(observation, candidates)
        if role == Role.HUNTER:
            return self._hunter_vote(observation, candidates)
        return self._villager_vote(observation, candidates)

    def _werewolf_vote(self, observation: dict, candidates: list[str]) -> str:
        """Werewolf: vote to deflect suspicion. Prefer non-teammates."""
        private = observation.get("private_info", {})
        teammates = private.get("werewolf_teammates", [])
        non_teammates = [c for c in candidates if c not in teammates]
        if non_teammates:
            return self._rng.choice(non_teammates)
        return self._rng.choice(candidates) if candidates else ""

    def _seer_vote(self, observation: dict, candidates: list[str]) -> str:
        """Seer: vote for known evil, else use suspicion network."""
        private = observation.get("private_info", {})
        check = private.get("my_seer_check")
        if check and check.get("result") == "evil":
            target = check.get("target")
            if target in candidates:
                self.memory.record_reasoning(
                    f"Voting for {target}: known evil")
                return target
        return self._memory_suspicion_vote(candidates)

    def _villager_vote(self, observation: dict, candidates: list[str]) -> str:
        """Villager: use suspicion network if available, else random."""
        return self._memory_suspicion_vote(candidates)

    def _witch_vote(self, observation: dict, candidates: list[str]) -> str:
        """Witch: use suspicion network."""
        return self._memory_suspicion_vote(candidates)

    def _hunter_vote(self, observation: dict, candidates: list[str]) -> str:
        """Hunter: use suspicion network."""
        return self._memory_suspicion_vote(candidates)

    def _memory_suspicion_vote(self, candidates: list[str]) -> str:
        """Vote for the most suspicious candidate based on memory.

        If suspicion data is available, pick the most suspicious.
        Otherwise, fall back to random.
        """
        if not candidates:
            return ""

        # Check if we have any suspicion data
        has_data = any(
            self.memory.suspicion_network.get(c, 0.5) != 0.5
            for c in candidates
        )
        if has_data:
            return self.memory.get_most_suspicious(candidates)

        return self._rng.choice(candidates)

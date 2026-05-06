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
        return None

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

    # ── Speak ──────────────────────────────────────────────

    def speak(self, observation: dict) -> str:
        role = self._get_role(observation)
        if role == Role.WEREWOLF:
            return self._werewolf_speak(observation)
        if role == Role.SEER:
            return self._seer_speak(observation)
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

    # ── Vote ───────────────────────────────────────────────

    def vote(self, observation: dict, candidates: list[str]) -> str:
        role = self._get_role(observation)
        if role == Role.WEREWOLF:
            return self._werewolf_vote(observation, candidates)
        if role == Role.SEER:
            return self._seer_vote(observation, candidates)
        return self._villager_vote(observation, candidates)

    def _werewolf_vote(self, observation: dict, candidates: list[str]) -> str:
        """Werewolf: vote for a random good player if possible."""
        # In V0.1, werewolf doesn't know teammates, so vote randomly
        return self._rng.choice(candidates) if candidates else ""

    def _seer_vote(self, observation: dict, candidates: list[str]) -> str:
        """Seer: vote for a known evil player, else random."""
        private = observation.get("private_info", {})
        check = private.get("my_seer_check")
        if check and check.get("result") == "evil":
            target = check.get("target")
            if target in candidates:
                return target
        return self._rng.choice(candidates) if candidates else ""

    def _villager_vote(self, observation: dict, candidates: list[str]) -> str:
        """Villager: vote randomly when no information."""
        return self._rng.choice(candidates) if candidates else ""

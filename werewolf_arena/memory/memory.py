"""Agent memory with observation history and reasoning networks (V0.2)."""

from dataclasses import dataclass, field


@dataclass
class AgentMemory:
    """Stores an agent's history of observations, actions, and reasoning.

    V0.2 adds suspicion/trust networks and claimed role tracking.
    """

    observations: list[dict] = field(default_factory=list)
    speeches_heard: list[tuple[str, str]] = field(default_factory=list)
    vote_history: list[dict] = field(default_factory=list)
    night_action_history: list[dict] = field(default_factory=list)

    # V0.2: Reasoning networks
    suspicion_network: dict[str, float] = field(default_factory=dict)
    trust_network: dict[str, float] = field(default_factory=dict)
    claimed_roles: dict[str, str] = field(default_factory=dict)
    reasoning_log: list[str] = field(default_factory=list)

    # ── Recording ──────────────────────────────────────────

    def record_observation(self, observation: dict) -> None:
        """Store an observation snapshot."""
        self.observations.append(observation)

    def record_speeches(self, speeches: list[tuple[str, str]]) -> None:
        """Record speeches heard during the day."""
        self.speeches_heard.extend(speeches)

    def record_votes(self, votes: dict[str, str]) -> None:
        """Record voting results."""
        self.vote_history.append(dict(votes))

    def record_night_action(self, action: dict) -> None:
        """Record a night action."""
        self.night_action_history.append(action)

    def record_reasoning(self, thought: str) -> None:
        """Record a reasoning step."""
        self.reasoning_log.append(thought)

    # ── Suspicion / Trust ─────────────────────────────────

    def update_suspicion(self, player: str, delta: float) -> None:
        """Adjust suspicion level for a player."""
        current = self.suspicion_network.get(player, 0.5)
        self.suspicion_network[player] = max(0.0, min(1.0, current + delta))

    def update_trust(self, player: str, delta: float) -> None:
        """Adjust trust level for a player."""
        current = self.trust_network.get(player, 0.5)
        self.trust_network[player] = max(0.0, min(1.0, current + delta))

    def get_most_suspicious(self, candidates: list[str]) -> str:
        """Return the most suspicious player from a list of candidates."""
        if not candidates:
            return ""
        best = candidates[0]
        best_score = self.suspicion_network.get(best, 0.5)
        for c in candidates[1:]:
            score = self.suspicion_network.get(c, 0.5)
            if score > best_score:
                best = c
                best_score = score
        return best

    def record_claim(self, player: str, claimed_role: str) -> None:
        """Record a player's claimed role."""
        self.claimed_roles[player] = claimed_role

    # ── Analysis ──────────────────────────────────────────

    def detect_vote_patterns(self) -> dict[str, list[str]]:
        """Analyze who consistently votes for whom."""
        patterns: dict[str, list[str]] = {}
        for vote_round in self.vote_history:
            for voter, target in vote_round.items():
                if voter not in patterns:
                    patterns[voter] = []
                patterns[voter].append(target)
        return patterns

    def last_observation(self) -> dict | None:
        """Return the most recent observation, if any."""
        return self.observations[-1] if self.observations else None

    def clear(self) -> None:
        """Clear all memory."""
        self.observations.clear()
        self.speeches_heard.clear()
        self.vote_history.clear()
        self.night_action_history.clear()
        self.suspicion_network.clear()
        self.trust_network.clear()
        self.claimed_roles.clear()
        self.reasoning_log.clear()

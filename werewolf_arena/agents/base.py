"""Base agent interface for all werewolf agents."""

from abc import ABC, abstractmethod

from werewolf_arena.memory.memory import AgentMemory


class BaseAgent(ABC):
    """Abstract base class for all werewolf agents.

    Subclasses must implement speak(), vote(), and night_action().
    The engine calls these methods with the agent's observation
    (public state + private info), never the full game state.
    """

    def __init__(self, name: str):
        self.name = name
        self.memory = AgentMemory()

    @abstractmethod
    def speak(self, observation: dict) -> str:
        """Produce a speech based on the current observation.

        Args:
            observation: Dict with 'public_state' and 'private_info' keys.

        Returns:
            A string representing the agent's speech.
        """
        ...

    @abstractmethod
    def vote(self, observation: dict, candidates: list[str]) -> str:
        """Choose a vote target from the list of candidates.

        Args:
            observation: Dict with 'public_state' and 'private_info' keys.
            candidates: List of valid player names to vote for.

        Returns:
            The name of the player to vote for.
        """
        ...

    @abstractmethod
    def night_action(
        self, observation: dict, candidates: list[str]
    ) -> str | None:
        """Perform a night action (kill or check).

        For werewolves: choose a player to kill.
        For seers: choose a player to check.
        For villagers: return None (no night action).

        Args:
            observation: Dict with 'public_state' and 'private_info' keys.
            candidates: List of valid target names.

        Returns:
            Target name or None.
        """
        ...

    def observe(self, observation: dict) -> None:
        """Record an observation into the agent's memory."""
        self.memory.record_observation(observation)
        pub = observation.get("public_state", {})
        speeches = pub.get("speeches", [])
        if speeches:
            self.memory.record_speeches(speeches)
        votes = pub.get("votes", {})
        if votes:
            self.memory.record_votes(votes)

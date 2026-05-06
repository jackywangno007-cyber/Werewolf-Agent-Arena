"""JSONL logger for structured game event recording."""

import json
import os
from datetime import datetime


class JSONLGameLogger:
    """Writes structured game events to a JSONL file."""

    def __init__(self, log_dir: str = "runs"):
        self.log_dir = log_dir
        self.game_id = ""
        self.file_path = ""
        self._file = None

    def start_game(self, game_id: str | None = None) -> str:
        """Start a new game log.

        Args:
            game_id: Optional game identifier. Auto-generated if not provided.

        Returns:
            The game ID.
        """
        os.makedirs(self.log_dir, exist_ok=True)

        if game_id is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            game_id = f"game_{timestamp}"

        self.game_id = game_id
        game_dir = os.path.join(self.log_dir, game_id)
        os.makedirs(game_dir, exist_ok=True)

        self.file_path = os.path.join(game_dir, "game_log.jsonl")
        self._file = open(self.file_path, "w", encoding="utf-8")

        self.write_event({
            "event_type": "log_start",
            "game_id": game_id,
            "timestamp": datetime.now().isoformat(),
        })

        return game_id

    def write_event(self, event: dict) -> None:
        """Write a single event as a JSONL line."""
        if self._file:
            self._file.write(json.dumps(event, ensure_ascii=False) + "\n")
            self._file.flush()

    def write_events(self, events: list[dict]) -> None:
        """Write multiple events."""
        for event in events:
            self.write_event(event)

    def close(self) -> None:
        """Close the log file."""
        if self._file:
            self.write_event({"event_type": "log_end"})
            self._file.close()
            self._file = None

    def get_file_path(self) -> str:
        """Return the path to the log file."""
        return self.file_path

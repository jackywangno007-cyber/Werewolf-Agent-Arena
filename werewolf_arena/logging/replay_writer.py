"""Markdown replay writer for human-readable game recaps."""

import os
from datetime import datetime


class ReplayWriter:
    """Generates a Markdown replay file from game events and state."""

    def __init__(self, log_dir: str = "runs"):
        self.log_dir = log_dir

    def write_replay(
        self,
        game_id: str,
        player_order: list[str],
        players: dict,
        events: list[dict],
        game_log: list[str],
        winner: str | None,
        win_reason: str,
        round_number: int,
    ) -> str:
        """Generate a Markdown replay file.

        Returns:
            Path to the generated file.
        """
        game_dir = os.path.join(self.log_dir, game_id)
        os.makedirs(game_dir, exist_ok=True)
        file_path = os.path.join(game_dir, "replay.md")

        lines = []
        lines.append(f"# Werewolf Agent Arena — Replay")
        lines.append(f"")
        lines.append(f"**Game ID:** {game_id}")
        lines.append(
            f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"**Total Rounds:** {round_number}")
        lines.append(f"")

        # Game config
        lines.append(f"## Game Configuration")
        lines.append(f"")
        lines.append(f"| Player | Role |")
        lines.append(f"|--------|------|")
        for name in player_order:
            role = players[name].role.value
            lines.append(f"| {name} | {role} |")
        lines.append(f"")

        # Events by round
        lines.append(f"## Round-by-Round Events")
        lines.append(f"")

        current_round = 0
        for event in events:
            rnd = event.get("round", 0)
            if rnd != current_round and rnd > 0:
                current_round = rnd
                lines.append(f"")
                lines.append(f"### Round {rnd}")
                lines.append(f"")

            etype = event.get("event_type", "")
            actor = event.get("actor", "")
            target = event.get("target", "")
            detail = event.get("detail", {})

            if etype == "night_start":
                lines.append(f"**Night {rnd} begins** ")
            elif etype == "werewolf_kill":
                lines.append(
                    f"- 🐺 Werewolf targets **{target}** for elimination")
            elif etype == "witch_save":
                lines.append(
                    f"- 🧪 Witch uses **antidote** to save **{target}**")
            elif etype == "witch_poison":
                lines.append(f"- ☠️ Witch uses **poison** on **{target}**")
            elif etype == "seer_check":
                result = detail.get("result", "?")
                lines.append(f"- 🔍 Seer checks **{target}** → **{result}**")
            elif etype == "hunter_revenge":
                lines.append(f"- 🔫 Hunter **{actor}** shoots **{target}**!")
            elif etype == "vote":
                reason = detail.get("reason", "")
                lines.append(f"- 🗳️ **{actor}** → **{target}**  _{reason}_")
            elif etype == "exile":
                votes = detail.get("votes", 0)
                lines.append(f"- 🚫 **{target}** exiled with {votes} vote(s)")
            elif etype == "game_start":
                lines.append(
                    f"Game started with {detail.get('num_players', '?')} players")
            else:
                if etype not in ("log_start", "log_end", "night_start"):
                    lines.append(f"- `{etype}` actor={actor} target={target}")

        lines.append(f"")

        # Result
        lines.append(f"## Result")
        lines.append(f"")
        if winner == "good":
            lines.append(f"🏆 **Good side wins!** {win_reason}")
        elif winner == "evil":
            lines.append(f"🐺 **Werewolves win!** {win_reason}")
        else:
            lines.append(
                f"Game ended without a winner after {round_number} rounds.")

        lines.append(f"")

        # Game log
        lines.append(f"## Full Game Log")
        lines.append(f"")
        lines.append(f"```")
        for log_line in game_log:
            lines.append(log_line)
        lines.append(f"```")
        lines.append(f"")

        with open(file_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        return file_path

"""Core game engine: state machine, round management, and game loop."""

import random
from typing import Optional

from werewolf_arena.game.roles import Role
from werewolf_arena.game.state import GameState, Phase, PlayerState
from werewolf_arena.game.rules import (
    check_win_condition,
    init_players,
    validate_night_target,
    validate_vote_target,
)


class GameEngine:
    """Main game engine managing the werewolf game state machine.

    The engine orchestrates all phases: init, night, day discussion,
    voting, exile, and win checking. Agents interact with the engine
    through action methods that enforce information isolation.
    """

    def __init__(
        self,
        num_players: int = 5,
        num_werewolves: int = 1,
        num_seers: int = 1,
        seed: int | None = None,
        max_rounds: int = 10,
    ):
        self.num_players = num_players
        self.num_werewolves = num_werewolves
        self.num_seers = num_seers
        self.num_villagers = num_players - num_werewolves - num_seers
        self.max_rounds = max_rounds
        self.state = GameState(max_rounds=max_rounds)
        self._agent_night_actions: dict[str, callable] = {}
        self._agent_speak: dict[str, callable] = {}
        self._agent_vote: dict[str, callable] = {}

        if seed is not None:
            random.seed(seed)
        self._rng = random.Random(seed)

    # ── Phase: INIT ────────────────────────────────────────────

    def init_game(self) -> None:
        """Initialize the game: create players, assign roles, set phase."""
        self.state.phase = Phase.INIT
        self.state.round_number = 0

        # Create player states
        self.state.players = init_players(
            num_werewolves=self.num_werewolves,
            num_seers=self.num_seers,
            num_villagers=self.num_villagers,
        )
        self.state.player_order = list(self.state.players.keys())

        # Assign roles randomly
        roles = (
            [Role.WEREWOLF] * self.num_werewolves
            + [Role.SEER] * self.num_seers
            + [Role.VILLAGER] * self.num_villagers
        )
        self._rng.shuffle(roles)
        for name, role in zip(self.state.player_order, roles):
            self.state.players[name].role = role

        self.state.log("=== Werewolf Agent Arena V0.1 ===")
        self.state.log(f"Players: {', '.join(self.state.player_order)}")
        self.state.log("Roles have been assigned.")
        self.state.phase = Phase.NIGHT

    # ── Agent Registration ─────────────────────────────────────

    def register_agent(
        self,
        name: str,
        night_action_fn: callable,
        speak_fn: callable,
        vote_fn: callable,
    ) -> None:
        """Register an agent's action callbacks for each phase."""
        self._agent_night_actions[name] = night_action_fn
        self._agent_speak[name] = speak_fn
        self._agent_vote[name] = vote_fn

    # ── Observation Building ───────────────────────────────────

    def build_public_state(self) -> dict:
        """Build the public state visible to all alive players.

        Does NOT include hidden role information.
        """
        return {
            "phase": self.state.phase.value,
            "round_number": self.state.round_number,
            "alive_players": self.state.alive_players(),
            "dead_players": self.state.dead_players(),
            "death_announcement": self.state.death_announcement,
            "speeches": list(self.state.speeches),
            "votes": dict(self.state.votes),
            "exiled_player": self.state.exiled_player,
        }

    def build_private_info(self, player_name: str) -> dict:
        """Build the private information visible only to a specific player.

        This includes the player's own role and any role-specific info
        (e.g., seer check results), but NOT other players' roles.
        """
        player = self.state.players.get(player_name)
        if not player:
            return {}

        private = {
            "my_name": player_name,
            "my_role": player.role.value,
        }

        # Seer gets their check result
        if player.is_seer() and player.seer_check_result is not None:
            private["my_seer_check"] = {
                "target": self.state.night_seer_target,
                "result": player.seer_check_result,
            }

        # Werewolf knows other werewolves (but not necessarily in V0.1)
        if player.is_werewolf():
            # In V0.1, werewolf only knows self; teammates not revealed
            pass

        return private

    def build_observation(self, player_name: str) -> dict:
        """Build the full observation for a player.

        This is the ONLY data an agent should receive. It combines
        public state with the player's private information.
        """
        return {
            "public_state": self.build_public_state(),
            "private_info": self.build_private_info(player_name),
        }

    # ── Phase: NIGHT ───────────────────────────────────────────

    def resolve_night(self) -> None:
        """Execute the night phase: werewolf kill + seer check."""
        self.state.phase = Phase.NIGHT
        self.state.round_number += 1
        self.state.night_kill_target = None
        self.state.night_seer_target = None
        self.state.speeches.clear()
        self.state.votes.clear()
        self.state.exiled_player = None
        self.state.death_announcement = ""

        self.state.log(f"\n=== Night {self.state.round_number} ===")

        # ── Werewolf kill ──
        wolves = self.state.alive_werewolves()
        valid_targets = [
            p for p in self.state.alive_players() if p not in wolves
        ]

        if wolves and valid_targets:
            # Use the first alive werewolf's night action
            wolf_name = wolves[0]
            obs = self.build_observation(wolf_name)
            target = self._agent_night_actions[wolf_name](obs, valid_targets)
            if target and validate_night_target(self.state, wolf_name, target):
                self.state.night_kill_target = target
                self.state.log(f"Werewolf selected a target.")

        # ── Seer check ──
        seers = [
            p
            for p in self.state.alive_players()
            if self.state.players[p].is_seer()
        ]
        valid_check_targets = [
            p
            for p in self.state.alive_players()
            if p not in seers
        ]

        if seers and valid_check_targets:
            seer_name = seers[0]
            obs = self.build_observation(seer_name)
            target = self._agent_night_actions[seer_name](
                obs, valid_check_targets)
            if target and validate_night_target(self.state, seer_name, target):
                self.state.night_seer_target = target
                # Store check result on the seer's private state
                target_player = self.state.players[target]
                if target_player.is_werewolf():
                    self.state.players[seer_name].seer_check_result = "evil"
                else:
                    self.state.players[seer_name].seer_check_result = "good"
                self.state.log(f"Seer checked a player.")

        # Resolve deaths
        if self.state.night_kill_target:
            victim = self.state.players[self.state.night_kill_target]
            victim.mark_dead()
            self.state.death_announcement = (
                f"Last night, {self.state.night_kill_target} died."
            )

        self.state.phase = Phase.DAY_DISCUSSION

    # ── Phase: DAY_DISCUSSION ──────────────────────────────────

    def resolve_discussion(self) -> None:
        """Execute the day discussion phase: each alive player speaks."""
        self.state.phase = Phase.DAY_DISCUSSION
        self.state.speeches.clear()

        self.state.log(f"\n=== Day {self.state.round_number} ===")
        if self.state.death_announcement:
            self.state.log(self.state.death_announcement)
        else:
            self.state.log("No one died last night. (Peaceful night)")

        for name in self.state.player_order:
            player = self.state.players[name]
            if not player.alive:
                continue
            obs = self.build_observation(name)
            speech = self._agent_speak[name](obs)
            player.last_speech = speech
            self.state.speeches.append((name, speech))
            self.state.log(f"{name} says: {speech}")

        self.state.phase = Phase.VOTING

    # ── Phase: VOTING ──────────────────────────────────────────

    def resolve_voting(self) -> None:
        """Execute the voting phase: each alive player votes."""
        self.state.phase = Phase.VOTING
        self.state.votes.clear()

        self.state.log(f"\n=== Voting ===")
        alive = self.state.alive_players()

        for name in self.state.player_order:
            if not self.state.players[name].alive:
                continue
            candidates = [p for p in alive if p != name]
            if not candidates:
                continue
            obs = self.build_observation(name)
            target = self._agent_vote[name](obs, candidates)
            if target and validate_vote_target(self.state, name, target):
                self.state.votes[name] = target
                self.state.log(f"{name} -> {target}")

        self.state.phase = Phase.EXILE

    # ── Phase: EXILE ───────────────────────────────────────────

    def resolve_exile(self) -> None:
        """Tally votes and exile the player with the most votes."""
        self.state.phase = Phase.EXILE

        if not self.state.votes:
            self.state.log("No votes cast. No one is exiled.")
            self.state.phase = Phase.CHECK_WIN
            return

        # Count votes per target
        vote_counts: dict[str, int] = {}
        for target in self.state.votes.values():
            vote_counts[target] = vote_counts.get(target, 0) + 1

        # Find max vote
        max_votes = max(vote_counts.values())
        top_candidates = [
            name for name, count in vote_counts.items() if count == max_votes
        ]

        if len(top_candidates) == 1:
            exiled = top_candidates[0]
            self.state.exiled_player = exiled
            self.state.players[exiled].mark_dead()
            self.state.log(f"{exiled} was exiled.")
        else:
            # Tie — no exile
            self.state.log(
                f"Tie between {', '.join(top_candidates)}. No one is exiled."
            )
            self.state.exiled_player = None

        self.state.phase = Phase.CHECK_WIN

    # ── Phase: CHECK_WIN ───────────────────────────────────────

    def resolve_check_win(self) -> str | None:
        """Check win conditions. Returns winner or None."""
        self.state.phase = Phase.CHECK_WIN

        result = check_win_condition(self.state)
        if result:
            self.state.winner = result
            self.state.phase = Phase.GAME_OVER
        else:
            self.state.phase = Phase.NIGHT

        return result

    # ── Full Game Loop ─────────────────────────────────────────

    def run_game_loop(self) -> GameState:
        """Run the game loop until a win condition or max rounds.

        Requires init_game() to have been called and agents registered first.
        """
        while (
            self.state.phase != Phase.GAME_OVER
            and self.state.round_number < self.state.max_rounds
        ):
            self.resolve_night()

            if check_win_condition(self.state):
                self.state.phase = Phase.GAME_OVER
                self.state.winner = check_win_condition(self.state)
                break

            self.resolve_discussion()
            self.resolve_voting()
            self.resolve_exile()

            winner = self.resolve_check_win()
            if winner:
                break

        # Finalize
        self.state.phase = Phase.GAME_OVER
        self.state.log(f"\n=== Game Over ===")
        if self.state.winner == "good":
            self.state.log("Good side wins! 🎉")
        elif self.state.winner == "evil":
            self.state.log("Werewolves win! 🐺")
        else:
            self.state.log(
                f"Game ended after {self.state.round_number} rounds with no winner."
            )

        return self.state

    def run_game(self) -> GameState:
        """Convenience: init + loop. For simple cases where agents
        are registered externally before calling.
        """
        self.init_game()
        return self.run_game_loop()

    # ── Utility ────────────────────────────────────────────────

    def print_log(self) -> None:
        """Print the full game log."""
        for line in self.state.game_log:
            print(line)

    def get_log(self) -> list[str]:
        """Return the game log as a list of strings."""
        return list(self.state.game_log)

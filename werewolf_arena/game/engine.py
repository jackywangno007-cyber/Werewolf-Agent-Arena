"""Core game engine: state machine, round management, and game loop."""

import random
from collections.abc import Callable
from typing import Optional

from werewolf_arena.game.roles import Role
from werewolf_arena.game.state import GameState, Phase, PlayerState
from werewolf_arena.game.rules import (
    check_win_condition,
    get_role_distribution,
    init_players,
    validate_night_target,
    validate_vote_target,
    validate_witch_poison_target,
)


class GameEngine:
    """Main game engine managing the werewolf game state machine.

    The engine orchestrates all phases: init, night (with sub-phases),
    day discussion, voting, exile, hunter revenge, and win checking.
    Agents interact with the engine through action methods that
    enforce information isolation.
    """

    def __init__(
        self,
        num_players: int = 5,
        seed: int | None = None,
        max_rounds: int = 10,
    ):
        self.num_players = num_players
        self.max_rounds = max_rounds
        self.state = GameState(max_rounds=max_rounds)

        # Agent callback registries
        self._agent_night_actions: dict[str, Callable] = {}
        self._agent_witch_actions: dict[str, Callable] = {}
        self._agent_speak: dict[str, Callable] = {}
        self._agent_vote: dict[str, Callable] = {}

        if seed is not None:
            random.seed(seed)
        self._rng = random.Random(seed)

    # ── Phase: INIT ────────────────────────────────────────────

    def init_game(self) -> None:
        """Initialize the game: create players, assign roles, set phase."""
        self.state.phase = Phase.INIT
        self.state.round_number = 0

        # Get role distribution based on player count
        dist = get_role_distribution(self.num_players)

        # Create player states
        self.state.players = init_players(
            num_werewolves=dist["werewolf"],
            num_seers=dist["seer"],
            num_villagers=dist["villager"],
            num_witches=dist["witch"],
            num_hunters=dist["hunter"],
        )
        self.state.player_order = list(self.state.players.keys())

        # Assign roles randomly
        roles = (
            [Role.WEREWOLF] * dist["werewolf"]
            + [Role.SEER] * dist["seer"]
            + [Role.VILLAGER] * dist["villager"]
            + [Role.WITCH] * dist["witch"]
            + [Role.HUNTER] * dist["hunter"]
        )
        self._rng.shuffle(roles)
        for name, role in zip(self.state.player_order, roles):
            self.state.players[name].role = role

        self.state.log("=== Werewolf Agent Arena V0.2 ===")
        self.state.log(f"Players: {', '.join(self.state.player_order)}")
        self.state.log("Roles have been assigned.")
        self.state.record_event("game_start", detail={
            "num_players": self.num_players,
            "distribution": dist,
        })
        self.state.phase = Phase.NIGHT

    # ── Agent Registration ─────────────────────────────────────

    def register_agent(
        self,
        name: str,
        night_action_fn: Callable,
        speak_fn: Callable,
        vote_fn: Callable,
        witch_action_fn: Callable | None = None,
    ) -> None:
        """Register an agent's action callbacks for each phase."""
        self._agent_night_actions[name] = night_action_fn
        self._agent_speak[name] = speak_fn
        self._agent_vote[name] = vote_fn
        if witch_action_fn is not None:
            self._agent_witch_actions[name] = witch_action_fn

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
        (e.g., seer check results, witch potion status), but NOT
        other players' roles.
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

        # Werewolf knows other werewolves (V0.2)
        if player.is_werewolf():
            teammates = [
                p for p in self.state.alive_werewolves()
                if p != player_name
            ]
            if teammates:
                private["werewolf_teammates"] = teammates

        # Witch knows their potion status (V0.2)
        if player.is_witch():
            private["has_antidote"] = player.has_antidote
            private["has_poison"] = player.has_poison
            # Witch knows who was killed tonight (to decide save)
            if self.state.night_kill_target:
                private["tonight_kill_target"] = self.state.night_kill_target

        # Hunter knows they can revenge (V0.2)
        if player.is_hunter():
            private["can_revenge"] = player.can_revenge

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

    # ── Phase: NIGHT (full chain with sub-phases) ─────────────

    def resolve_night(self) -> None:
        """Execute the full night phase chain:

        NIGHT_WEREWOLF → NIGHT_WITCH → NIGHT_SEER → death resolution.
        """
        self.state.round_number += 1
        self.state.night_kill_target = None
        self.state.night_seer_target = None
        self.state.night_witch_save = False
        self.state.night_witch_poison_target = None
        self.state.night_protected_player = None
        self.state.night_deaths.clear()
        self.state.speeches.clear()
        self.state.votes.clear()
        self.state.vote_reasons.clear()
        self.state.exiled_player = None
        self.state.hunter_revenge_target = None
        self.state.death_announcement = ""

        self.state.log(f"\n=== Night {self.state.round_number} ===")
        self.state.record_event("night_start")

        # ── Sub-phase 1: Werewolf Kill ──
        self._resolve_werewolf_kill()

        # ── Sub-phase 2: Witch Action ──
        self._resolve_witch_action()

        # ── Sub-phase 3: Seer Check ──
        self._resolve_seer_check()

        # ── Death Resolution ──
        self._resolve_night_deaths()

        # ── Hunter Revenge (if hunter died at night) ──
        self._resolve_hunter_revenge()

        self.state.phase = Phase.DAY_DISCUSSION

    def _resolve_werewolf_kill(self) -> None:
        """Sub-phase: Werewolves choose a kill target."""
        self.state.phase = Phase.NIGHT_WEREWOLF
        wolves = self.state.alive_werewolves()
        valid_targets = [
            p for p in self.state.alive_players() if p not in wolves
        ]

        if wolves and valid_targets:
            wolf_name = wolves[0]
            if wolf_name in self._agent_night_actions:
                obs = self.build_observation(wolf_name)
                target = self._agent_night_actions[wolf_name](
                    obs, valid_targets)
                if target and validate_night_target(self.state, wolf_name, target):
                    self.state.night_kill_target = target
                    self.state.log("Werewolf selected a target.")
                    self.state.record_event(
                        "werewolf_kill", actor=wolf_name, target=target)

    def _resolve_witch_action(self) -> None:
        """Sub-phase: Witch decides to save or poison."""
        self.state.phase = Phase.NIGHT_WITCH
        witches = [
            p for p in self.state.alive_players()
            if self.state.players[p].is_witch()
        ]

        for witch_name in witches:
            player = self.state.players[witch_name]
            if not player.has_antidote and not player.has_poison:
                continue

            if witch_name in self._agent_witch_actions:
                obs = self.build_observation(witch_name)
                action = self._agent_witch_actions[witch_name](obs)
                if not isinstance(action, dict):
                    continue

                # Handle save
                if action.get("save") and player.has_antidote:
                    if self.state.night_kill_target:
                        player.has_antidote = False
                        self.state.night_witch_save = True
                        self.state.night_protected_player = self.state.night_kill_target
                        self.state.log("Witch used antidote to save a player.")
                        self.state.record_event(
                            "witch_save", actor=witch_name,
                            target=self.state.night_kill_target)

                # Handle poison
                poison_target = action.get("poison_target")
                if poison_target and player.has_poison:
                    if validate_witch_poison_target(
                            self.state, witch_name, poison_target):
                        player.has_poison = False
                        self.state.night_witch_poison_target = poison_target
                        self.state.log("Witch used poison.")
                        self.state.record_event(
                            "witch_poison", actor=witch_name,
                            target=poison_target)

    def _resolve_seer_check(self) -> None:
        """Sub-phase: Seer checks a player's alignment."""
        self.state.phase = Phase.NIGHT_SEER
        seers = [
            p for p in self.state.alive_players()
            if self.state.players[p].is_seer()
        ]
        valid_check_targets = [
            p for p in self.state.alive_players()
            if p not in seers
        ]

        for seer_name in seers:
            if seer_name not in self._agent_night_actions:
                continue
            obs = self.build_observation(seer_name)
            target = self._agent_night_actions[seer_name](
                obs, valid_check_targets)
            if target and validate_night_target(self.state, seer_name, target):
                self.state.night_seer_target = target
                target_player = self.state.players[target]
                result = "evil" if target_player.is_werewolf() else "good"
                self.state.players[seer_name].seer_check_result = result
                self.state.log("Seer checked a player.")
                self.state.record_event(
                    "seer_check", actor=seer_name, target=target,
                    detail={"result": result})

    def _resolve_night_deaths(self) -> None:
        """Apply night deaths: kill (unless saved) + poison."""
        deaths = []

        # Werewolf kill (unless saved by witch)
        if self.state.night_kill_target and not self.state.night_witch_save:
            victim = self.state.players[self.state.night_kill_target]
            victim.mark_dead(reason="werewolf_kill")
            deaths.append(self.state.night_kill_target)

        # Witch poison
        if self.state.night_witch_poison_target:
            target = self.state.players[self.state.night_witch_poison_target]
            if target.alive:
                target.mark_dead(reason="witch_poison")
                deaths.append(self.state.night_witch_poison_target)

        self.state.night_deaths = deaths

        if deaths:
            names = ", ".join(deaths)
            self.state.death_announcement = f"Last night, {names} died."
        else:
            self.state.death_announcement = ""

    def _resolve_hunter_revenge(self) -> None:
        """If a hunter died during the night, they can shoot someone."""
        self.state.phase = Phase.HUNTER_REVENGE

        for name in self.state.night_deaths:
            player = self.state.players[name]
            if not player.is_hunter() or not player.can_revenge:
                continue

            alive = self.state.alive_players()
            if not alive:
                continue

            if name in self._agent_night_actions:
                obs = self.build_observation(name)
                target = self._agent_night_actions[name](obs, alive)
                if target and target in alive:
                    self.state.hunter_revenge_target = target
                    self.state.players[target].mark_dead(reason="hunter_shot")
                    player.can_revenge = False
                    if target not in self.state.night_deaths:
                        self.state.night_deaths.append(target)
                    self.state.log(f"Hunter {name} took revenge on {target}!")
                    self.state.record_event(
                        "hunter_revenge", actor=name, target=target)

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
        self.state.vote_reasons.clear()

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
                # Generate a vote reason (V0.2)
                reason = self._generate_vote_reason(name, target, obs)
                self.state.vote_reasons[name] = reason
                self.state.log(f"{name} -> {target}  [{reason}]")
                self.state.record_event(
                    "vote", actor=name, target=target,
                    detail={"reason": reason})

        self.state.phase = Phase.EXILE

    def _generate_vote_reason(
        self, voter: str, target: str, observation: dict
    ) -> str:
        """Generate a basic vote reason based on agent observation (V0.2)."""
        private = observation.get("private_info", {})
        role = private.get("my_role", "villager")

        if role == "seer":
            check = private.get("my_seer_check", {})
            if check.get("target") == target:
                return f"I checked {target} and they are {check.get('result', 'unknown')}"
        if role == "werewolf":
            return f"I find {target}'s behavior suspicious"
        return f"{target} seems suspicious to me"

    # ── Phase: EXILE ───────────────────────────────────────────

    def resolve_exile(self) -> None:
        """Tally votes and exile the player with the most votes.

        Tie-break rule (V0.2): If tied, no one is exiled.
        """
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
            self.state.players[exiled].mark_dead(reason="vote")
            self.state.log(
                f"{exiled} was exiled with {max_votes} vote(s).")
            self.state.record_event(
                "exile", target=exiled,
                detail={"votes": max_votes, "total_votes": dict(vote_counts)})

            # Check for hunter revenge after exile
            self._resolve_exile_hunter_revenge(exiled)
        else:
            # Tie — no exile
            self.state.log(
                f"Tie between {', '.join(top_candidates)} "
                f"({max_votes} votes each). No one is exiled."
            )
            self.state.exiled_player = None

        self.state.phase = Phase.CHECK_WIN

    def _resolve_exile_hunter_revenge(self, exiled_name: str) -> None:
        """If the exiled player is a hunter, they can shoot someone."""
        player = self.state.players[exiled_name]
        if not player.is_hunter() or not player.can_revenge:
            return

        alive = [
            p for p in self.state.alive_players() if p != exiled_name
        ]
        if not alive:
            return

        self.state.phase = Phase.HUNTER_REVENGE

        if exiled_name in self._agent_night_actions:
            obs = self.build_observation(exiled_name)
            target = self._agent_night_actions[exiled_name](obs, alive)
            if target and target in alive:
                self.state.hunter_revenge_target = target
                self.state.players[target].mark_dead(reason="hunter_shot")
                player.can_revenge = False
                self.state.log(
                    f"Hunter {exiled_name} took revenge on {target}!")
                self.state.record_event(
                    "hunter_revenge", actor=exiled_name, target=target)

    # ── Phase: CHECK_WIN ───────────────────────────────────────

    def resolve_check_win(self) -> str | None:
        """Check win conditions. Returns winner or None."""
        self.state.phase = Phase.CHECK_WIN

        result = check_win_condition(self.state)
        if result:
            self.state.winner = result
            self.state.win_reason = (
                "All werewolves eliminated." if result == "good"
                else "Werewolves outnumber good players."
            )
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

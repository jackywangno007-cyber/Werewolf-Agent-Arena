"""Game rules: initialization, win conditions, and validation."""

from werewolf_arena.game.roles import Role
from werewolf_arena.game.state import GameState, PlayerState


def init_players(
    num_werewolves: int = 1,
    num_seers: int = 1,
    num_villagers: int = 3,
    num_witches: int = 0,
    num_hunters: int = 0,
) -> dict[str, PlayerState]:
    """Create the initial set of players with given role distribution.

    Returns a dict mapping player name -> PlayerState (roles not yet assigned).
    """
    total = num_werewolves + num_seers + num_villagers + num_witches + num_hunters
    players: dict[str, PlayerState] = {}
    for i in range(1, total + 1):
        name = f"Player_{i}"
        players[name] = PlayerState(name=name, role=Role.VILLAGER, player_id=i)
    return players


def get_role_distribution(num_players: int) -> dict[str, int]:
    """Get role distribution for a given player count.

    V0.2 distributions:
        5 players: 1 werewolf, 1 seer, 3 villagers (V0.1 compat)
        6 players: 2 werewolves, 1 seer, 1 witch, 1 hunter, 1 villager
        8 players: 2 werewolves, 1 seer, 1 witch, 1 hunter, 3 villagers
    """
    if num_players == 5:
        return {"werewolf": 1, "seer": 1, "villager": 3, "witch": 0, "hunter": 0}
    elif num_players == 6:
        return {"werewolf": 2, "seer": 1, "villager": 1, "witch": 1, "hunter": 1}
    elif num_players == 8:
        return {"werewolf": 2, "seer": 1, "villager": 3, "witch": 1, "hunter": 1}
    else:
        # Fallback: simple distribution
        werewolves = max(1, num_players // 3)
        villagers = num_players - werewolves - 1
        return {"werewolf": werewolves, "seer": 1, "villager": villagers, "witch": 0, "hunter": 0}


def check_win_condition(state: GameState) -> str | None:
    """Check if the game has ended.

    Returns:
        "good" if good side wins.
        "evil" if werewolves win.
        None if the game continues.
    """
    werewolves = state.alive_werewolves()
    good_players = state.alive_good_players()

    num_wolves = len(werewolves)
    num_good = len(good_players)

    # Werewolf eliminated
    if num_wolves == 0:
        return "good"

    # Werewolves outnumber or equal good players
    if num_wolves >= num_good:
        return "evil"

    return None


def validate_night_target(
    state: GameState, agent_name: str, target_name: str
) -> bool:
    """Validate a night action target.

    - Target must be alive.
    - Target must be a different player.
    - Werewolf cannot target another werewolf.
    """
    agent = state.players.get(agent_name)
    target = state.players.get(target_name)
    if not agent or not target:
        return False
    if not agent.alive or not target.alive:
        return False
    if agent_name == target_name:
        return False
    if agent.is_werewolf() and target.is_werewolf():
        return False
    return True


def validate_witch_poison_target(
    state: GameState, witch_name: str, target_name: str
) -> bool:
    """Validate witch's poison target.

    - Target must be alive.
    - Cannot poison self.
    - Witch must have poison available.
    """
    witch = state.players.get(witch_name)
    target = state.players.get(target_name)
    if not witch or not target:
        return False
    if not witch.alive or not target.alive:
        return False
    if witch_name == target_name:
        return False
    if not witch.has_poison:
        return False
    return True


def validate_vote_target(
    state: GameState, voter_name: str, target_name: str
) -> bool:
    """Validate a vote target.

    - Target must be alive.
    - Cannot vote for self.
    - Voter must be alive.
    """
    voter = state.players.get(voter_name)
    target = state.players.get(target_name)
    if not voter or not target:
        return False
    if not voter.alive or not target.alive:
        return False
    if voter_name == target_name:
        return False
    return True

"""Role definitions for the werewolf game."""

from enum import Enum


class Role(str, Enum):
    """All possible roles in the werewolf game."""

    WEREWOLF = "werewolf"
    SEER = "seer"
    VILLAGER = "villager"


class Team(str, Enum):
    """Team alignment for win-condition checks."""

    GOOD = "good"
    EVIL = "evil"


def role_team(role: Role) -> Team:
    """Return the team of a given role."""
    if role == Role.WEREWOLF:
        return Team.EVIL
    return Team.GOOD


def role_description(role: Role) -> str:
    """Return a human-readable description of the role."""
    descriptions = {
        Role.WEREWOLF: "狼人 — 每晚可击杀一名存活玩家。胜利条件：存活狼人数 >= 存活好人数。",
        Role.SEER: "预言家 — 每晚可查验一名存活玩家的阵营。胜利条件：消灭所有狼人。",
        Role.VILLAGER: "村民 — 通过讨论和投票找出狼人。胜利条件：消灭所有狼人。",
    }
    return descriptions.get(role, "未知角色")

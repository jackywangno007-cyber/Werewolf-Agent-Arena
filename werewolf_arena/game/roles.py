"""Role definitions for the werewolf game."""

from enum import Enum


class Role(str, Enum):
    """All possible roles in the werewolf game."""

    WEREWOLF = "werewolf"
    SEER = "seer"
    VILLAGER = "villager"
    WITCH = "witch"        # V0.2: 女巫 — 救药+毒药各一次
    HUNTER = "hunter"      # V0.2: 猎人 — 死亡时开枪带走一人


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
        Role.WITCH: "女巫 — 拥有一瓶救药和一瓶毒药，各限用一次。胜利条件：消灭所有狼人。",
        Role.HUNTER: "猎人 — 被放逐或夜晚死亡时可开枪带走一名玩家。胜利条件：消灭所有狼人。",
    }
    return descriptions.get(role, "未知角色")


def role_has_night_action(role: Role) -> bool:
    """Whether this role has a night action."""
    return role in (Role.WEREWOLF, Role.SEER, Role.WITCH)

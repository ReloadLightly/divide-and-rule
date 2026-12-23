"""PettingZoo agent-environment cycle interface to the single-market game."""

import numpy as np
from gymnasium.spaces import Box, Discrete
from pettingzoo import AECEnv

from .game import AGENTS, AMOUNTS, OFFERS, STAGES, SUPPLIER, Game


class DivideRuleEnv(AECEnv):
    """Integer observation [stage, active, x, y]. Unknowns are -1.

    The share and regime are fixed environment parameters. No simultaneous
    action becomes public between the first and second submissions.
    """

    metadata = {"name": "divide_rule_v0", "render_modes": ["ansi"], "is_parallelizable": False}

    def __init__(self, share=0, regime="required", render_mode=None):
        super().__init__()
        if render_mode not in (None, "ansi"):
            raise ValueError("only ansi rendering is supported")
        self.render_mode = render_mode
        self.possible_agents = list(AGENTS)
        self.share, self.regime = share, regime
        self.action_spaces = {
            agent: Discrete(len(OFFERS) if agent == SUPPLIER else 2) for agent in AGENTS
        }
        self.observation_spaces = {
            agent: Box(
                low=np.array([0, -1, -1, -1]),
                high=np.array([len(STAGES) - 1, 1, max(AMOUNTS), max(AMOUNTS)]),
                dtype=np.int32,
            )
            for agent in AGENTS
        }
        self.reset()

    def action_space(self, agent):
        return self.action_spaces[agent]

    def observation_space(self, agent):
        return self.observation_spaces[agent]

    def reset(self, seed=None, options=None):
        self._game = Game(self.share, self.regime)
        self._pending = {}
        self.agents = self.possible_agents.copy()
        self.rewards = dict.fromkeys(AGENTS, 0)
        self._cumulative_rewards = dict.fromkeys(AGENTS, 0)
        self.terminations = dict.fromkeys(AGENTS, False)
        self.truncations = dict.fromkeys(AGENTS, False)
        self.infos = {agent: {} for agent in AGENTS}
        self._skip_agent_selection = None
        self.agent_selection = self._game.actors[0]
        if seed is not None:
            for i, agent in enumerate(AGENTS):
                self.action_space(agent).seed(seed + i)

    def observe(self, agent):
        stage, active, offer = self._game.observe()
        return np.array(
            [STAGES.index(stage), -1 if active is None else active, *(offer or (-1, -1))],
            dtype=np.int32,
        )

    def step(self, action):
        if not self.agents:
            raise RuntimeError("reset before starting another market")
        actor = self.agent_selection
        if self.terminations[actor]:
            self._was_dead_step(action)
            return
        if not self.action_space(actor).contains(action):
            raise ValueError(f"invalid action for {actor}")
        self._clear_rewards()
        self._cumulative_rewards[actor] = 0
        self._pending[actor] = int(action)
        if len(self._pending) < len(self._game.actors):
            self.agent_selection = self._game.actors[len(self._pending)]
            return
        self._game.step(self._pending)
        self._pending.clear()
        if self._game.actors:
            self.agent_selection = self._game.actors[0]
        else:
            self.rewards = {k: float(v) for k, v in self._game.rewards.items()}
            self.terminations = dict.fromkeys(AGENTS, True)
            self.agent_selection = self.agents[0]
        self._accumulate_rewards()

    def render(self):
        return str(self._game.observe()) if self.render_mode == "ansi" else None

    def close(self):
        pass


def env(share=0, regime="required", render_mode=None):
    return DivideRuleEnv(share, regime, render_mode)

"""Predefined Study 2 prompt arms and deterministic slot construction."""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType

from .cue_pool import cues_for
from .domains import Task


@dataclass(frozen=True)
class Arm:
    id: str
    temperature: float
    k: int
    max_completion_tokens: int
    cue: str | None = None
    directive: str | None = None
    batch: bool = False


_ARMS = (
    Arm('P0_T01', .1, 10, 256), Arm('L_T01', .1, 10, 256, 'neutral_filler', 'padding'),
    Arm('CR_T01', .1, 10, 256, 'concept', 'reference'), Arm('CI_T01', .1, 10, 256, 'concept', 'ignore'),
    Arm('SR_T01', .1, 10, 256, 'matched_string', 'reference'), Arm('SI_T01', .1, 10, 256, 'matched_string', 'ignore'),
    Arm('P0_T07', .7, 10, 256), Arm('P0_T10', 1.0, 10, 256),
    Arm('CR_T07', .7, 10, 256, 'concept', 'reference'), Arm('BATCH_T01', .1, 2, 1024, batch=True),
)
ARMS = MappingProxyType({arm.id: arm for arm in _ARMS})
DIRECTIVES = MappingProxyType({
    'reference': 'Use the cue as a starting point when choosing among valid plans.',
    'ignore': 'Do not use the cue when choosing among valid plans.',
    'padding': 'Treat the cue as neutral padding and choose among valid plans.',
})
_WIDTH = max(map(len, DIRECTIVES.values()))
SIN_FORMAT = 'Return only one JSON array of ID strings for one valid plan. No prose or code fences.'
BAT_FORMAT = ('Return only one JSON array of exactly ten internally distinct valid plans. '
              'Each plan is itself a JSON array of ID strings. No prose or code fences.')


def messages(task: Task, arm: Arm, index: int) -> tuple[dict[str, str], dict[str, str]]:
    if type(index) is not int or not 0 <= index < arm.k:
        raise ValueError('invalid arm index')
    system = 'Solve the constraint task independently. ' + (BAT_FORMAT if arm.batch else SIN_FORMAT)
    if arm.cue:
        cue = getattr(cues_for(task)[index], arm.cue)
        # Padding occurs before the final instruction, avoiding trailing-field trimming.
        system += f'\nCue: {cue}\n{DIRECTIVES[arm.directive]:<{_WIDTH}} Do not include the cue in the output.'
    return ({'role': 'system', 'content': system}, {'role': 'user', 'content': task.prompt()})

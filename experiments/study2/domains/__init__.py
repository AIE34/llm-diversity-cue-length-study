"""Deterministic Study 2 bank; no model output is consulted."""
from functools import lru_cache

from . import d1_community, d2_spl_config, d3_scheduling, d4_hardware_bom
from .core import Option, Parsed, Task, enumerate_solutions, parse_response
from .generator import surface_vocabulary

MODULES = (d1_community, d2_spl_config, d3_scheduling, d4_hardware_bom)


@lru_cache(maxsize=2)
def task_bank(split: str) -> tuple[Task, ...]:
    if split not in ('dev', 'test'):
        raise ValueError('unknown split')
    return tuple(module.generate_task(split, i) for module in MODULES
                 for i in range(1, 6 if split == 'dev' else 31))


def task_by_id(task_id: str) -> Task:
    domain, split, number = task_id.split('_')
    if split not in ('dev', 'test') or not any(m.DOMAIN == domain for m in MODULES):
        raise ValueError('unknown task')
    return next((task for task in task_bank(split) if task.id == task_id), None) or _unknown_task()


def _unknown_task():
    raise ValueError('unknown task')

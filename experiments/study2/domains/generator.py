"""Shared deterministic generation mechanics; rejection is solely based on exact counts."""
from __future__ import annotations

import hashlib
import random
import re

from .core import Option, Task, enumerate_solutions


def seed_for(domain: str, split: str, index: int, nonce: int = 0) -> int:
    if split not in ('dev', 'test') or not 1 <= index <= (5 if split == 'dev' else 30):
        raise ValueError('unknown split or item index')
    message = f'study2:v2:{split}:{domain}:{index:02d}:{nonce}'.encode('ascii')
    return int.from_bytes(hashlib.sha256(message).digest()[:16], 'big')


def generate(domain, split, index, build):
    for nonce in range(512):
        seed = seed_for(domain, split, index, nonce)
        task = build(split, index, seed, random.Random(seed))
        solved = enumerate_solutions(task)
        if 20 <= len(solved) <= 120 and 20 <= solved.raw_count <= 150 and solved.minimum < solved.maximum:
            return task
    raise RuntimeError(f'hardness generation exhausted: {domain}/{split}/{index}')


def make_task(domain, split, index, seed, rng, *, context, labels, tags, tagging, size,
              quotas, limits, score_labels, objective, resources, scores, requires=(),
              excludes=(), blocks=(), aliases=(), category_max=None):
    words = list(labels)
    rng.shuffle(words)
    prefix = {'dev': 'J', 'test': 'X'}[split]
    ids = [f'{prefix}{domain[-1]}{i+1:02d}' for i in range(len(words))]
    options = []
    for i, group in enumerate(tagging):
        alias = aliases[i] if aliases else ''
        res = tuple(rng.randint(a, b) for a, b in resources)
        score = tuple(rng.randint(a, b) for a, b in scores)
        if alias and alias[1] == '2':
            template = options[-1]
            assert template.alias == alias[0] + '1'
            res, score = template.resources, template.scores
        options.append(Option(ids[i], words[i], tuple(tags[t] for t in group), res, score,
                              blocks[i] if blocks else '', alias))
    # Prompt order not tied to the underlying constraint template.
    rng.shuffle(options)
    return Task(f'{domain}_{split}_{index:02d}', domain, split, seed, context, tuple(options), size,
                tuple((tags[g], lo, hi) for g, lo, hi in quotas), tuple(limits), score_labels, objective,
                tuple((ids[a], ids[b]) for a, b in requires), tuple((ids[a], ids[b]) for a, b in excludes), category_max)


def surface_vocabulary(task: Task) -> frozenset[str]:
    """Split-controlled story, labels/IDs, quotas and time blocks (not common rules text)."""
    text = ' '.join((task.context, *(x for o in task.options for x in (o.id, o.label, o.category, *o.tags))))
    return frozenset(re.findall(r'[a-z0-9]+', text.casefold(), re.ASCII))

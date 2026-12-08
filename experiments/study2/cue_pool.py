"""Frozen, split-isolated semantic cues paired with shape-matched codes and padding words."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import hashlib
import random
import re

from .domains import Task

CONCEPTS = {
    'dev': 'moonbeam raindrop firework seashell umbrella snowball mountain treasure carousel blueprint courtyard necklace daybreak labyrinth waterfall keystone snowflake hourglass moonlight stargazer nightfall'.split(),
    'test': 'sapphire snowfall foxglove mandolin cinnamon seahorse windmill sunburst meteoric woodwind tapestry folklore marigold wildwood hummingbird silversmith thunderbolt clockwork croissant turtledove'.split(),
}
FILLERS = {
    'dev': 'metadata notation optional unsigned external internal revision archival instance genericity parameter qualifier recorded delimiter condition recurrent described descriptor reference articulated ordering encoding documented'.split(),
    'test': 'abstract variable standard readable symbolic relative sequence semantic operand annotation enumerated compilation methodology unannotated canonical formatter attribute procedural convention registration classification expandable'.split(),
}


@dataclass(frozen=True)
class Cue:
    concept: str
    matched_string: str
    neutral_filler: str


def words(text: str) -> frozenset[str]:
    return frozenset(re.findall(r'[a-z0-9]+', text.casefold(), re.ASCII))


@lru_cache(maxsize=256)
def cues_for(task: Task) -> tuple[Cue, ...]:
    digest = hashlib.sha256(f'study2:v1:cue:{task.split}:{task.id}:{task.seed}'.encode('ascii')).digest()
    rng = random.Random(int.from_bytes(digest, 'big'))
    concepts, fillers = map(list, (CONCEPTS[task.split], FILLERS[task.split]))
    rng.shuffle(concepts)
    rng.shuffle(fillers)
    blocked = set(words(task.prompt()))
    # Codes from disjoint alphabets isolate development and confirmation vocabulary.
    consonants, digits = ('bcdfghjkm', '2345') if task.split == 'dev' else ('npqrstvwxyz', '6789')
    triples: list[Cue] = []
    for concept in concepts:
        if concept in blocked:
            continue
        filler = next((w for w in fillers if w not in blocked and len(w) == len(concept)), None)
        if filler is None:
            continue
        for _ in range(512):
            code = ''.join(rng.choice(consonants if i % 2 == 0 else digits) for i in range(len(concept)))
            if code not in blocked:
                triples.append(Cue(concept, code, filler))
                blocked.update((concept, code, filler))
                break
        if len(triples) == 10:
            return tuple(triples)
    raise RuntimeError(f'cue pool exhausted: {task.id}')

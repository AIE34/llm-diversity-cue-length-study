"""Shift selection: skill quotas, incompatible time blocks, dependencies and caps."""
from .generator import generate, make_task

DOMAIN = 'd3'
SURFACES = {
    'dev': ('Municipal observatory: allocate weekend coverage.',
            'Zenith Kepler Nova Aurora Perigee Starfield Nebula Pulsar Apogee Eclipse Comet Meteor Orbit Zenithal'.split(),
            ('coordinator', 'technical', 'intake', 'relief'), ('dawn', 'forenoon', 'noon', 'twilight', 'night')),
    'test': ('Granite refuge: assign incident staffing.',
             'Ridge Quartz Alpine Highland Moraine Glacial Cirque Tarn Foothill Summit Boulder Morainehead Scree Pinnacle'.split(),
             ('dispatcher', 'mechanic', 'registrar', 'reserve'), ('sunrise', 'matins', 'midday', 'sunset', 'midnight')),
}


def _build(split, index, seed, rng):
    context, labels, tags, blocks = SURFACES[split]
    return make_task(DOMAIN, split, index, seed, rng, context=context, labels=labels[:11], tags=tags,
                     tagging=((0,), (1,), (2,), (0, 2), (1,), (2,), (0,), (1, 2), (0,), (1,), (2,)),
                     size=(3, 4), quotas=((0, 1, 2), (1, 1, 2), (2, 1, 2)),
                     limits=(('budget units', rng.randint(9, 12)),),
                     score_labels=('north contribution', 'south contribution'),
                     objective='maximize north + south + 2 × min(north, south), using the total contribution on each side.',
                     resources=((1, 4),), scores=((2, 12), (2, 12)), requires=((5, 3),),
                     blocks=tuple(blocks[i] for i in (0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 4)), category_max=1)


def generate_task(split: str, index: int):
    return generate(DOMAIN, split, index, _build)

"""Benign electronics selection for fixed-control instrument assemblies."""
from .generator import generate, make_task

DOMAIN = 'd4'
SURFACES = {
    'dev': ('Aquarium monitor: choose a components set.',
            'Aster Birch Cedar Dogwood Elm Fig Ginkgo Hawthorn Ivy Juniper Larch Maple Alder Willow'.split(),
            ('processor', 'sensing', 'regulator', 'link')),
    'test': ('Orchard beacon: design telemetry hardware.',
             'Amber Beryl Citrine Diamond Emerald Fluorite Garnet Hematite Iolite Jade Kyanite Lazulite Malachite Nephrite'.split(),
             ('controller', 'detector', 'supply', 'communications')),
}


def _build(split, index, seed, rng):
    context, labels, tags = SURFACES[split]
    return make_task(DOMAIN, split, index, seed, rng, context=context, labels=labels[:12], tags=tags,
                     tagging=((0,),) * 3 + ((1,),) * 3 + ((2,),) * 3 + ((3,),) * 3,
                     size=(4, 4), quotas=((0, 1, 1), (1, 1, 1), (2, 1, 1), (3, 1, 1)),
                     limits=(('cost credits', rng.randint(10, 13)),), score_labels=('reliability points',),
                     objective='maximize total reliability points divided by total cost credits.',
                     resources=((1, 4),), scores=((5, 25),),
                     requires=((3, 1),), excludes=((0, 7), (5, 9)))


def generate_task(split: str, index: int):
    return generate(DOMAIN, split, index, _build)

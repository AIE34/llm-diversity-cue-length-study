"""Community event cards: interchangeable paired roles and weighted benefits."""
from .generator import generate, make_task

DOMAIN = 'd1'
SURFACES = {
    'dev': ('Courtyard rendezvous: curate neighborhood festivities.',
            'Puppet Clay Drumming Lantern Seedling Weaving Polaroid Jamwork Typography Storytelling Handbell Origami Mosaic Juggling'.split(),
            ('welcoming', 'interactive', 'calming', 'family')),
    'test': ('Harbor pavilion: compose waterfront programming.',
             'Kite Embroidery Harmonica Candle Herb Batik Tintype Baking Calligraphy Folktale Xylophone Papercraft Fresco Acrobatics'.split(),
             ('inclusive', 'participatory', 'quiet', 'youth')),
}

def _build(split, index, seed, rng):
    context, labels, tags = SURFACES[split]
    return make_task(DOMAIN, split, index, seed, rng, context=context, labels=labels[:10], tags=tags,
                     tagging=((0,), (0,), (1,), (1,), (0, 2), (1, 2), (2,), (2,), (0,), (1,)),
                     size=(3, 4), quotas=((0, 1, 2), (1, 1, 2), (2, 1, 2)),
                     limits=(('coordination hours', rng.randint(9, 12)),), score_labels=('reach', 'engagement'),
                     objective='maximize 3 × total reach + 2 × total engagement.', resources=((1, 4),), scores=((3, 15), (3, 15)),
                     aliases=('A1', 'A2', 'B1', 'B2', '', '', '', '', '', ''), requires=((6, 9),), excludes=((5, 8), (4, 7)))


def generate_task(split: str, index: int):
    return generate(DOMAIN, split, index, _build)

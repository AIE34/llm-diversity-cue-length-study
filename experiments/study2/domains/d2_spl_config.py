"""Software product line: mandatory groups, cardinalities, requires and excludes."""
from .generator import generate, make_task

DOMAIN = 'd2'
SURFACES = {
    'dev': ('Desktop surveyor: assemble a cartographic toolkit.',
            'Locator Seeder Renderer Logger Curator Mapper Relayer Indexer Verifier Printer Compressor Broker Inspector'.split(),
            ('ingestion', 'navigation', 'persistence', 'preview')),
    'test': ('Laboratory kiosk: configure an assay console.',
             'Acquirer Primer Visualizer Auditor Organizer Plotter Forwarder Cataloger Validator Exporter Packer Mediator Profiler'.split(),
             ('capture', 'interaction', 'storage', 'display')),
}


def _build(split, index, seed, rng):
    context, labels, tags = SURFACES[split]
    return make_task(DOMAIN, split, index, seed, rng, context=context, labels=labels[:10], tags=tags,
                     tagging=((0,), (0,), (0,), (1,), (1,), (1, 2), (2,), (2,), (0, 2), (1, 2)),
                     size=(3, 4), quotas=((0, 1, 2), (1, 1, 2), (2, 1, 2)),
                     limits=(('compute credits', rng.randint(9, 12)),), score_labels=('capability',),
                     objective='maximize total capability divided by total compute credits.', resources=((1, 4),), scores=((4, 20),),
                     requires=((2, 6), (9, 3)), excludes=((1, 5), (0, 7)))


def generate_task(split: str, index: int):
    return generate(DOMAIN, split, index, _build)

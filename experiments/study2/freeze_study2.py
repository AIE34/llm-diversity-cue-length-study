"""Build or byte-check the local Study 2 v2.2 freeze manifest; never dispatches."""
from __future__ import annotations

import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path

from .analyze_study2 import ANALYSIS_DIR, POWER_ALPHA, POWER_N, TIER_ROLES
from .arms import ARMS
from .domains import enumerate_solutions, task_bank
from .models import ENDPOINTS, MODELS, TOP_API
from .providers import INPUT_TOKEN_BOUND
from .run_study2 import EFFORT, MAX_SWEEP_DEFERRAL, P2_DASH_CAP, P2_TOP_CAP, SCHEDULE_SEED, WORKERS
from .runner import MAX_ATTEMPTS, TRUNCATION_REASONS
from .stats_engine import ALPHA, BOOTSTRAP_SEED, CANDIDATES, CONTRASTS, COST_LIMIT, PERMUTATION_SEED, RESAMPLES, SESOI

ROOT = Path(__file__).resolve().parent
MANIFEST = 'freeze_v2_2.json'
ARTIFACTS = ('summary.json', 'report.md', 'items_tier_a.csv', 'items_tier_b.csv')
P2_PATH = Path('runs/p2_dev_pilot')
_PUBLIC_CHANGES = frozenset(('freeze_study2.py', 'providers.py', 'tests/test_study2.py'))


def _sha(path):
    with path.open('rb') as fh:
        return hashlib.file_digest(fh, 'sha256').hexdigest()


def manifest(root=ROOT, *, archived_ledger_sha=None):
    code_paths = sorted(p for base in (root, root / 'domains', root / 'tests') for p in base.glob('*.py'))
    source = {p.relative_to(root).as_posix(): _sha(p) for p in code_paths}
    protocol_docs = {p: _sha(root / p) for p in ('README.md', 'osf_prereg_v2_2.md')}
    ledger_sha = (archived_ledger_sha if archived_ledger_sha is not None
                  else _sha(root / P2_PATH / 'ledger.jsonl'))
    output = P2_PATH / ANALYSIS_DIR
    summary = json.loads((root / output / 'summary.json').read_bytes())
    if (summary.get('ledger_sha256'), summary.get('protocol_version'), summary.get('split')) != (ledger_sha, '2.2', 'dev'):
        raise ValueError('versioned P2 summary does not reference the frozen ledger and protocol')
    bank = []
    for split in ('dev', 'test'):
        for task in task_bank(split):
            solutions = enumerate_solutions(task)
            bank.append([task.id, len(solutions), solutions.raw_count])
    model_config = [{**asdict(m), 'tier': m.tier, 'base_url': ENDPOINTS[m.provider],
                     'input_rate': str(m.input_rate) if m.input_rate is not None else None,
                     'output_rate': str(m.output_rate) if m.output_rate is not None else None,
                     'stream': False, **({'reasoning_effort': EFFORT} if m.provider == TOP_API
                                         else {'enable_thinking': False})} for m in MODELS.values()]
    p2_files = [P2_PATH / 'ledger.jsonl', *(output / name for name in ARTIFACTS)]
    return {
        'schema_version': 1, 'study': 2, 'protocol_version': '2.2', 'p3_authorized': False,
        'sources_sha256': source, 'protocol_documents_sha256': protocol_docs,
        'task_bank': {'items': len(bank), 'development_per_domain': 5, 'confirmatory_per_domain': 30,
                      'canonical_count_range': [20, 120], 'raw_count_range': [20, 150],
                      'generator_seed_namespace': 'study2:v2:', 'cue_seed_namespace': 'study2:v1:cue:',
                      'columns': ['task_id', 'cardinality_S', 'raw_count'],
                      'serialization': 'UTF-8 Python json.dumps(rows) default formatting; dev then test task_bank order',
                      'sha256': hashlib.sha256(json.dumps(bank).encode()).hexdigest(), 'rows': bank},
        'models': model_config, 'tariff_units': 'CNY per million tokens; null means no known tariff',
        'protocol': {
            'panel_roles': TIER_ROLES, 'pool_tiers': False, 'arms': [asdict(arm) for arm in ARMS.values()],
            'schedule': {'seed': SCHEDULE_SEED, 'waves': 'provider-specific; each wave covers every item once',
                         'workers': WORKERS, 'confirmatory_slots': {'dashscope': 77280, 'topapi': 11040},
                         'p2_caps': {'dashscope_cny': str(P2_DASH_CAP), 'topapi_posts': P2_TOP_CAP},
                         'p3_caps_require_separate_authorization': True},
            'inference': {'contrasts': dict(CONTRASTS), 'alpha': ALPHA, 'sesoi': SESOI, 'test_items': POWER_N,
                          'resamples': RESAMPLES, 'bootstrap_seed': BOOTSTRAP_SEED, 'permutation_seed': PERMUTATION_SEED,
                          'correction': 'Holm across H1-H3 per tier', 'bootstrap': 'domain-stratified item percentile',
                          'permutation': 'paired sign flip; H1/H2 greater, H3 two-sided',
                          'h1': 'Holm significant and 95% CI strictly positive',
                          'h2': 'Holm significant and one-sided 95% lower bound strictly above -0.5; report V difference',
                          'h3': 'retains replicated and practically_equivalent booleans; replication uses Holm significance and a 95% CI excluding zero; equivalence uses a 90% CI strictly within (-0.5,+0.5)',
                          'h3_verdict_priority': ['replicated', 'practically_equivalent', 'inconclusive']},
            'engineering': {'controls_fixed_order': CANDIDATES, 'cue_arm': 'CR_T01', 'max_U_loss': SESOI,
                            'max_CNY_ratio': str(COST_LIMIT), 'min_V_delta': 0,
                            'control_ranking': 'U descending, V descending, resource ascending if available for all tied arms, then fixed control order',
                            'tier_A_resource_and_gate': 'raw comparison-unit CNY',
                            'tier_B_resource': 'comparison-unit prompt + completion tokens; no CNY or token +5% gate',
                            'missing_policy': 'no zero imputation, partial means or partially observed resource front',
                            'comparison_units': 'sum of 10 calls for single output; mean of 2 calls for Batch; elapsed sum/mean of per-call model latency, not concurrent wall clock'},
            'ledger_and_recovery': {'max_attempts': MAX_ATTEMPTS, 'max_sweep_deferral_s': MAX_SWEEP_DEFERRAL,
                                    'input_token_bound': INPUT_TOKEN_BOUND, 'output_reservation_slack_tokens': 64,
                                    'terminal_truncation_reasons': sorted(TRUNCATION_REASONS),
                                    'order': ['fsync reserve', 'dispatch', 'fsync complete raw response', 'parse and fsync settle'],
                                    'already_durable_complete_return': 'never rerun, including a durable raw response awaiting settlement',
                                    'pending_without_durable_response': 'interrupted_unknown; retain full hold, eligible only for bounded retry; possible between HTTP return and fsync',
                                    'physically_zero_duplicate_sends_guaranteed': False},
        },
        'p2_offline': {'exploratory_only': True, 'completed_slots': summary['completeness']['states']['complete'],
                       'files_sha256': {p.as_posix(): ledger_sha if p.name == 'ledger.jsonl' else _sha(root / p) for p in p2_files},
                       'power_assumptions': {**summary['power_assumptions'], 'alpha': POWER_ALPHA},
                       'tier_sd_and_power': {tier: {hyp: {key: value[key] for key in ('sd', 'n_observed_items', 'normal_approx_power')}
                                                    for hyp, value in table['power'].items()}
                                             for tier, table in summary['tiers'].items()}}
    }


def _check_public(target):
    """Verify the public distribution and compare its protocol to the archived freeze."""
    publication = json.loads((ROOT / 'public_replica_sha256.json').read_bytes())
    published_sources = publication['sanitized_sources']
    if published_sources.keys() != _PUBLIC_CHANGES or publication['frozen_manifest_sha256'] != _sha(target):
        raise ValueError('public provenance does not match the original manifest')
    original = json.loads(target.read_bytes())
    ledger_rel = (P2_PATH / 'ledger.jsonl').as_posix()
    archive_available = (ROOT / ledger_rel).exists()
    recorded_ledger_sha = original['p2_offline']['files_sha256'][ledger_rel]
    rebuilt = manifest(archived_ledger_sha=None if archive_available else recorded_ledger_sha)
    for path, sha in published_sources.items():
        if rebuilt['sources_sha256'].get(path) != sha:
            raise ValueError(f'public source differs from its release digest: {path}')
        rebuilt['sources_sha256'][path] = original['sources_sha256'][path]
    if json.loads(json.dumps(rebuilt, allow_nan=False)) != original:
        raise ValueError('public protocol or available frozen files differ from the archival manifest')
    return archive_available


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--write', action='store_true', help='create manifest only; refuses to overwrite')
    args = parser.parse_args(argv)
    target = ROOT / MANIFEST
    try:
        if (ROOT / 'public_replica_sha256.json').exists():
            if not args.check:
                raise ValueError('public replicas do not write registration manifests')
            ledger_ok = _check_public(target)
            ledger_status = 'archived P2 ledger hash verified' if ledger_ok else 'raw P2 ledger not included or verified'
            print(f'Checked public v2.2 replica: 140 tasks, 8 models, frozen P2 summaries; {ledger_status}.')
            return 0
        text = (json.dumps(manifest(), ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8')
        if args.check:
            if target.read_bytes() != text:
                raise ValueError('frozen manifest differs from repository files, task bank or P2 artifacts')
        else:
            with target.open('xb') as fp:
                fp.write(text)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f'Study 2 freeze stopped: {exc}\n')
    print(f'{"Checked" if args.check else "Wrote"} {MANIFEST}: 140 tasks, 8 models, versioned P2 artifacts.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

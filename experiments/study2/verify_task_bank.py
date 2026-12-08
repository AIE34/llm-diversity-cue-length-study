"""Check the deterministic task bank in the partial public snapshot, without any external dependencies."""
from __future__ import annotations

import hashlib
import json

from .domains import enumerate_solutions, task_bank

EXPECTED = 'a5e3af0297a4f52b349a4f22d79da40c8cb1823837dc61b07aa2f4a01b40e489'


def main():
    rows = []
    for split, expected_count in (('dev', 20), ('test', 120)):
        tasks = task_bank(split)
        if len(tasks) != expected_count:
            raise SystemExit(f'Unexpected {split} task count: {len(tasks)}')
        for task in tasks:
            solutions = enumerate_solutions(task)
            rows.append([task.id, len(solutions), solutions.raw_count])
    digest = hashlib.sha256(json.dumps(rows).encode('utf-8')).hexdigest()
    if digest != EXPECTED:
        raise SystemExit(f'Task bank differs from the frozen v2.2 hash: {digest}')
    print('Verified frozen v2.2 task bank: 20 development and 120 confirmatory tasks.')


if __name__ == '__main__':
    main()

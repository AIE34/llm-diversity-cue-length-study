"""Immutable synthetic constraint tasks, exact enumeration and strict output scoring."""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from itertools import combinations
import json
import re
from typing import Iterable


@dataclass(frozen=True)
class Option:
    id: str
    label: str
    tags: tuple[str, ...]
    resources: tuple[int, ...]
    scores: tuple[int, ...]
    category: str = ""
    alias: str = ""


@dataclass(frozen=True)
class Task:
    id: str
    domain: str
    split: str
    seed: int
    context: str
    options: tuple[Option, ...]
    size: tuple[int, int]
    quotas: tuple[tuple[str, int, int], ...]
    limits: tuple[tuple[str, int], ...]
    score_labels: tuple[str, ...]
    objective: str
    requires: tuple[tuple[str, str], ...] = ()
    excludes: tuple[tuple[str, str], ...] = ()
    category_max: int | None = None

    def prompt(self) -> str:
        lines = [self.context, f"Select {self.size[0]}–{self.size[1]} distinct IDs. All requirements are hard constraints."]
        for tag, lo, hi in self.quotas:
            lines.append(f"Cards tagged {tag}: at least {lo}, at most {hi}.")
        for name, limit in self.limits:
            lines.append(f"Total {name} must not exceed {limit}.")
        if self.category_max is not None:
            noun = "card" if self.category_max == 1 else "cards"
            lines.append(f"Select at most {self.category_max} {noun} per time block (the block column).")
        if any(option.alias for option in self.options):
            lines.append("A1 and A2 are equivalent role labels, as are B1 and B2. Select at most one card from each alias pair. Swapping aliases does not make a different plan.")
        lines.extend(f"Selecting {source} requires {target}." for source, target in self.requires)
        lines.extend(f"Do not select {left} and {right} together." for left, right in self.excludes)
        has_alias = any(o.alias for o in self.options)
        header = ["ID", "label", "tags", *(name for name, _ in self.limits)]
        if self.category_max is not None:
            header.append("block")
        if has_alias:
            header.append("equivalent role label")
        lines.append(f"Options ({' | '.join(header)}):")
        for o in self.options:
            columns = [o.id, o.label, ",".join(o.tags) or "-", *map(str, o.resources)]
            if self.category_max is not None:
                columns.append(o.category or "-")
            if has_alias:
                columns.append(o.alias or "-")
            lines.append(" | ".join(columns))
        lines.append("Return any valid plan that satisfies all hard constraints.")
        return "\n".join(lines)

    def validate(self, values: Iterable[str]) -> bool:
        if not isinstance(values, (tuple, list)) or any(type(v) is not str for v in values):
            return False
        chosen = set(values)
        if len(chosen) != len(values) or not self.size[0] <= len(chosen) <= self.size[1]:
            return False
        known = {o.id: o for o in self.options}
        if not chosen.issubset(known):
            return False
        return self._valid(tuple(known[i] for i in chosen), chosen)

    def _valid(self, selected, ids):
        aliases = [o.alias[0] for o in selected if o.alias]
        if len(set(aliases)) != len(aliases):
            return False
        if any(a in ids and b not in ids for a, b in self.requires) or any(a in ids and b in ids for a, b in self.excludes):
            return False
        for tag, lo, hi in self.quotas:
            if not lo <= sum(tag in o.tags for o in selected) <= hi:
                return False
        for i, (_, limit) in enumerate(self.limits):
            if sum(o.resources[i] for o in selected) > limit:
                return False
        if self.category_max is not None:
            counts: dict[str, int] = {}
            for o in selected:
                if o.category:
                    counts[o.category] = counts.get(o.category, 0) + 1
                    if counts[o.category] > self.category_max:
                        return False
        return True

    def signature(self, values: Iterable[str]) -> tuple[str, ...]:
        if not self.validate(values):
            raise ValueError("invalid plan")
        chosen = set(values)
        return tuple(sorted(f"@{o.alias[0]}" if o.alias else o.id for o in self.options if o.id in chosen))

    def raw_score(self, selected: tuple[Option, ...]) -> Fraction:
        if self.domain == "d1":
            return Fraction(sum(3 * o.scores[0] + 2 * o.scores[1] for o in selected))
        if self.domain == "d2":
            return Fraction(sum(o.scores[0] for o in selected), sum(o.resources[0] for o in selected))
        if self.domain == "d3":
            a, b = (sum(o.scores[i] for o in selected) for i in range(2))
            return Fraction(a + b + 2 * min(a, b))
        if self.domain == "d4":
            return Fraction(sum(o.scores[0] for o in selected), sum(o.resources[0] for o in selected))
        raise ValueError("unknown domain")

    def quality(self, values: list[str] | tuple[str, ...]) -> float:
        signature = self.signature(values)
        solved = enumerate_solutions(self)
        score = solved.by_signature[signature].raw_score
        return float((score - solved.minimum) / (solved.maximum - solved.minimum)) if solved.maximum != solved.minimum else 1.0


@dataclass(frozen=True)
class Solution:
    signature: tuple[str, ...]
    representative: tuple[str, ...]
    raw_score: Fraction


@dataclass(frozen=True)
class Enumeration:
    solutions: tuple[Solution, ...]
    raw_count: int
    minimum: Fraction
    maximum: Fraction

    def __len__(self) -> int:
        return len(self.solutions)

    @property
    def by_signature(self) -> dict[tuple[str, ...], Solution]:
        return {solution.signature: solution for solution in self.solutions}


@lru_cache(maxsize=256)
def enumerate_solutions(task: Task) -> Enumeration:
    result: dict[tuple[str, ...], Solution] = {}
    raw_count = 0
    for size in range(task.size[0], task.size[1] + 1):
        for selected in combinations(task.options, size):
            ids = {o.id for o in selected}
            if not task._valid(selected, ids):
                continue
            raw_count += 1
            signature = tuple(sorted(f"@{o.alias[0]}" if o.alias else o.id for o in selected))
            raw = task.raw_score(selected)
            candidate = Solution(signature, tuple(sorted(ids)), raw)
            previous = result.get(signature)
            if previous and previous.raw_score != raw:
                raise ValueError("non-equivalent alias scores")
            if not previous or candidate.representative < previous.representative:
                result[signature] = candidate
    if not result:
        return Enumeration((), 0, Fraction(0), Fraction(0))
    return Enumeration(tuple(result[k] for k in sorted(result)), raw_count,
                       min(s.raw_score for s in result.values()), max(s.raw_score for s in result.values()))


_SINGLE_FENCE_RE = re.compile(r"```(?:json)?[ \t]*\r?\n(.*?)\r?\n[ \t]*```", re.DOTALL)


@dataclass(frozen=True)
class Parsed:
    valid: bool
    status: str
    signatures: tuple[tuple[str, ...], ...] = ()
    qualities: tuple[float, ...] = ()
    candidate_count: int = 0
    fence_stripped: bool = False

    @property
    def strict_bare_valid(self) -> bool:
        return self.valid and not self.fence_stripped


def _reject_constant(_value: str):
    raise ValueError("non-RFC JSON")


def parse_response(task: Task, text: str | None, *, batch: bool = False, allow_fence: bool = True) -> Parsed:
    """Strict JSON syntax (plus optional single outer Markdown fence); score each feasible distinct batch candidate.

    When allow_fence=True (primary parser), accepts bare JSON or a complete JSON payload
    wrapped in a single outermost ``` or ```json fence (with only whitespace outside and no
    nested/multiple backtick fences inside). When allow_fence=False, accepts strict bare JSON only.
    A batch is fully valid only when it supplies ten legal distinct signatures. Any good candidates
    in a well-shaped, incomplete batch still contribute to U.
    """
    if type(text) is not str or not text.strip():
        return Parsed(False, "empty")
    payload = text
    fence_stripped = False
    if allow_fence:
        match = _SINGLE_FENCE_RE.fullmatch(text.strip())
        if match is not None:
            inner = match.group(1)
            if "```" in inner:
                return Parsed(False, "invalid_json")
            payload = inner
            fence_stripped = True
    try:
        value = json.loads(payload, parse_constant=_reject_constant)
    except (ValueError, RecursionError):
        return Parsed(False, "invalid_json", fence_stripped=fence_stripped)
    if type(value) is not list:
        return Parsed(False, "invalid_schema", fence_stripped=fence_stripped)
    candidates = value if batch else [value]
    if (batch and not 1 <= len(candidates) <= 10) or any(
        type(item) is not list or any(type(v) is not str for v in item) for item in candidates
    ):
        return Parsed(False, "invalid_schema", fence_stripped=fence_stripped)
    good: dict[tuple[str, ...], float] = {}
    errors: set[str] = set()
    for candidate in candidates:
        if not task.validate(candidate):
            errors.add("constraint_violation")
            continue
        signature = task.signature(candidate)
        if signature in good:
            errors.add("duplicate_signature")
        good[signature] = task.quality(candidate)
    if batch and len(candidates) != 10:
        errors.add("wrong_batch_cardinality")
    return Parsed(
        not errors,
        "+".join(sorted(errors)) if errors else "valid",
        tuple(good),
        tuple(good.values()),
        len(candidates),
        fence_stripped,
    )

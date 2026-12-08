"""Frozen model IDs, rate-estimation assumptions and size metadata."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from types import MappingProxyType

DASH_SCOPE = 'dashscope'
TOP_API = 'topapi'
ENDPOINTS = MappingProxyType({
    DASH_SCOPE: 'https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions',
    TOP_API: 'https://vip.topapi.io/v1/chat/completions',
})
DASH_PROBE_CAP = Decimal('3')
TOP_PROBE_POST_CAP = 10
BASELINE_MODEL = 'qwen3.8-flash'
EFFORTS = ('none', 'minimal', 'low', 'medium', 'high', 'xhigh')


@dataclass(frozen=True)
class Model:
    id: str
    provider: str
    input_rate: Decimal | None = None
    output_rate: Decimal | None = None
    total_b: int | None = None
    active_b: int | None = None
    active_out_b: int | None = None
    size_note: str | None = None

    @property
    def tier(self) -> str:
        return 'A' if self.provider == DASH_SCOPE else 'B'

    def estimated_cost(self, prompt_tokens: int, completion_tokens: int) -> Decimal | None:
        if self.input_rate is None or self.output_rate is None:
            return None
        return (self.input_rate * prompt_tokens + self.output_rate * completion_tokens) / Decimal(1_000_000)


def a(model, pin, pout, total=None, active=None, active_out=None, note=None):
    return Model(model, DASH_SCOPE, Decimal(pin), Decimal(pout), total, active, active_out, note)


_MODELS = (
    a('qwen3.5-27b', '.6', '4.8', 27, 27, note='dense'),
    a('qwen3.5-122b-a10b', '.8', '6.4', 122, 10, note='MoE'),
    a('qwen3.5-397b-a17b', '1.2', '7.2', 397, 17, note='MoE'),
    a('qwen3.8-flash', '.8', '2.7', 125, 6, note='MoE; size not verified in official documentation'),
    a('qwen3.7-plus-2026-05-26', '2', '8', note='closed'),
    a('deepseek-v4.1-flash-1017', '2', '8', 552, 8, 16, 'MoE; busy tariff used'),
    a('kimi-k2.6', '6.5', '27', None, None, note='MoE; official parameter count not verified'),
    Model('gpt-6.2-sol', TOP_API, size_note='closed; usage only'),
)
MODELS = MappingProxyType({m.id: m for m in _MODELS})

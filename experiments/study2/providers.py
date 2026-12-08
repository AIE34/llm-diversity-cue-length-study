"""Pinned direct TLS transport. Secrets exist only in the sending Python process."""
from __future__ import annotations

from dataclasses import dataclass
import http.client
import json
import os
from pathlib import Path
import re
import ssl
import time
from urllib.parse import urlsplit

from .models import DASH_SCOPE, TOP_API, ENDPOINTS, EFFORTS, Model


@dataclass(frozen=True)
class Reply:
    state: str  # complete | retryable | rejected
    http_status: int | None = None
    elapsed_s: float = 0.0
    code: str | None = None
    retry_after_s: float | None = None
    response_model: str | None = None
    content: str | None = None
    finish_reason: str | None = None
    reasoning_present: bool | None = None
    refused: bool = False
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    reasoning_tokens: int | None = None


_CREDENTIAL_FILES = {DASH_SCOPE: 'STUDY2_DASHSCOPE_CREDENTIAL_FILE',
                     TOP_API: 'STUDY2_TOPAPI_CREDENTIAL_FILE'}
_SAFE_ID = re.compile(r'[a-zA-Z0-9_.:/-]{1,160}\Z', re.ASCII)
_MAX_BODY = 1024 * 1024
INPUT_TOKEN_BOUND = 32768


def payload_for(model: Model, messages, temperature, max_completion_tokens, reasoning_effort=None):
    if temperature not in (0.1, 0.7, 1.0) or type(max_completion_tokens) is not int or not 1 <= max_completion_tokens <= 1024:
        raise ValueError('unsupported sampling configuration')
    request = {'model': model.id, 'messages': messages, 'temperature': temperature,
               'max_completion_tokens': max_completion_tokens, 'stream': False}
    if model.provider == DASH_SCOPE:
        if reasoning_effort is not None:
            raise ValueError('DashScope reasoning_effort unsupported')
        request['enable_thinking'] = False
    elif model.provider == TOP_API:
        if reasoning_effort is not None:
            if reasoning_effort not in EFFORTS:
                raise ValueError('unsupported effort')
            request['reasoning_effort'] = reasoning_effort
    else:
        raise ValueError('unknown provider')
    return request


def _endpoint_credential(provider: str) -> str | None:
    # Exceptions originating in or around this function are never rendered.
    try:
        configured = os.environ.get(_CREDENTIAL_FILES[provider])
        if not configured:
            return None
        with Path(configured).expanduser().open('rb') as stream:
            data = stream.read(2049)
        if len(data) > 2048:
            return None
        key = data.decode('utf-8-sig').strip()
        if not key or not re.fullmatch(r'[!-~]{8,1024}', key, re.ASCII):
            return None
        return key
    except (KeyError, OSError, ValueError):
        return None


def _count(value):
    return value if type(value) is int and value >= 0 else None


def _safe_id(value):
    return value if type(value) is str and _SAFE_ID.fullmatch(value) else None


def _reject_code(raw, status):
    # Never store arbitrary provider error text (it can echo authentication data).
    try:
        event = json.loads(raw)
        error = event.get('error', event)
        msg = ' '.join(str(error.get(k, '')) for k in ('code', 'message', 'param', 'type')).casefold()
    except (AttributeError, ValueError, RecursionError):
        msg = ''
    if any(x in msg for x in ('reasoning_effort', 'reasoning effort')):
        return 'reasoning_effort_rejected'
    if 'temperature' in msg:
        return 'temperature_rejected'
    if 'max_completion_tokens' in msg or 'max_tokens' in msg or 'max tokens' in msg:
        return 'output_token_limit_rejected'
    if 'system role' in msg or 'system message' in msg or 'messages[0]' in msg:
        return 'message_schema_rejected'
    if 'enable_thinking' in msg or ('thinking' in msg and 'stream' in msg):
        return 'thinking_parameter_rejected'
    if status in (401, 403):
        return 'authentication_or_access_rejected'
    if status in (402, 429) or any(x in msg for x in ('insufficient_quota', 'balance not enough')):
        return 'quota_or_rate_limit'
    if status == 404 or 'model_not_found' in msg:
        return 'endpoint_or_model_not_found'
    if status == 400:
        return 'bad_request'
    return 'http_error'


def _completion(raw, status, elapsed, credential):
    try:
        data = json.loads(raw)
        choice = data['choices'][0]
        message = choice['message']
        if not isinstance(message, dict) or not isinstance(choice, dict):
            raise ValueError('malformed choice')
    except (AttributeError, ValueError, TypeError, KeyError, IndexError, RecursionError):
        return Reply('rejected', status, elapsed, 'http_200_no_model_completion')
    usage = data.get('usage')
    usage = usage if isinstance(usage, dict) else {}
    details = usage.get('completion_tokens_details')
    details = details if isinstance(details, dict) else {}
    reasoning_tokens = _count(details.get('reasoning_tokens', usage.get('reasoning_tokens')))
    content = message.get('content')
    finish = _safe_id(choice.get('finish_reason'))
    response_model = _safe_id(data.get('model'))
    if credential:
        if type(content) is str:
            content = content.replace(credential, '[redacted]')
        if response_model and credential in response_model:
            response_model = None
        if finish and credential in finish:
            finish = None
    reasoning = bool(reasoning_tokens) or any(bool(source.get(field)) for source in (message, choice, data)
                    for field in ('reasoning_content', 'reasoning', 'reasoning_details'))
    if type(content) is str:
        reasoning = reasoning or bool(re.search(r'<(?:think|reasoning)(?:\s[^>]*)?>', content, re.I))
    return Reply('complete', status, elapsed, 'ok', response_model=response_model,
                 content=content if type(content) is str else None, finish_reason=finish,
                 reasoning_present=reasoning, refused=bool(message.get('refusal')) or finish in ('refusal', 'content_filter'),
                 prompt_tokens=_count(usage.get('prompt_tokens')), completion_tokens=_count(usage.get('completion_tokens')),
                 reasoning_tokens=reasoning_tokens)


class HTTPSClient:
    def __init__(self, timeout_s=40.0):
        self.timeout_s = timeout_s
        # No requests library/proxy/redirect/debug hooks. Disallow SSLKEYLOGFILE too.
        for name in ('DASHSCOPE_API_KEY', 'OPENAI_API_KEY', 'SSLKEYLOGFILE'):
            os.environ.pop(name, None)
        self.context = ssl.create_default_context()
        self.context.minimum_version = ssl.TLSVersion.TLSv1_2

    def __call__(self, model: Model, payload: dict) -> Reply:
        started = time.monotonic()
        key = _endpoint_credential(model.provider)
        if key is None:
            return Reply('rejected', code='credential_unavailable')
        url = urlsplit(ENDPOINTS[model.provider])
        connection = None
        try:
            connection = http.client.HTTPSConnection(url.hostname, timeout=self.timeout_s, context=self.context)
            data = json.dumps(payload, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode('utf-8')
            connection.request('POST', url.path, data, {'Content-Type': 'application/json', 'Accept': 'application/json',
                                                         'Accept-Encoding': 'identity', 'Authorization': 'Bearer ' + key})
            response = connection.getresponse()
            status = response.status
            raw = response.read(_MAX_BODY + 1)
            # Bounded reads can return fewer bytes than Content-Length without
            # raising. Explicitly distinguish a short transmission from JSON errors.
            if response.length is not None and response.length > 0 and len(raw) <= _MAX_BODY:
                return Reply('retryable', status, time.monotonic() - started, 'incomplete_http_body')
            elapsed = time.monotonic() - started
            if len(raw) > _MAX_BODY:
                return Reply('rejected', status, elapsed, 'response_body_too_large')
            if status == 200:
                return _completion(raw, status, elapsed, key)
            code = _reject_code(raw, status)
            if status in (408, 425, 429, 500, 502, 503, 504):
                header = response.getheader('Retry-After', '')
                retry = float(header) if re.fullmatch(r'\d{1,7}(?:\.\d{1,5})?', header) else None
                if status == 429 and retry is None and b'insufficient_quota' in raw.lower():
                    return Reply('rejected', status, elapsed, code)
                return Reply('retryable', status, elapsed, code, retry)
            return Reply('rejected', status, elapsed, code)
        except ssl.SSLCertVerificationError:
            return Reply('rejected', elapsed_s=time.monotonic() - started, code='tls_verification_failed')
        except (OSError, http.client.HTTPException):
            return Reply('retryable', elapsed_s=time.monotonic() - started, code='transport_incomplete')
        except Exception:
            return Reply('rejected', elapsed_s=time.monotonic() - started, code='client_failure')
        finally:
            if connection is not None:
                connection.close()

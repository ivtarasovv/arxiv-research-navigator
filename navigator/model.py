"""Thin provider adapters. Tools use a portable JSON protocol, not SDK-specific calls."""
import json
import os
import time
import uuid
from dataclasses import dataclass
import httpx
from .settings import LLMConfig, dump

class ModelError(Exception):
    pass

@dataclass
class Reply:
    text: str
    input_tokens: int | None
    output_tokens: int | None

class HTTPModel:
    # Real providers use a separate extraction step; legacy scripted test models may use the tool protocol.
    structured_analysis = True

    def __init__(self, config: LLMConfig):
        self.config = config
        self.token = None
        self.expires = 0.0

    def _gigatoken(self, client, deadline):
        if self.token and time.monotonic() < self.expires:
            return self.token
        key = os.getenv('GIGACHAT_CREDENTIALS', '').strip()
        if not key:
            raise ModelError('Укажи GIGACHAT_CREDENTIALS в .env')
        if key.startswith('Basic '):
            key = key[6:]
        res = client.post('https://ngw.devices.sberbank.ru:9443/api/v2/oauth',
                          headers={'Authorization': 'Basic ' + key, 'RqUID': str(uuid.uuid4()), 'Accept': 'application/json'},
                          data={'scope': os.getenv('GIGACHAT_SCOPE', 'GIGACHAT_API_PERS')},
                          timeout=max(.1, deadline-time.monotonic()))
        res.raise_for_status()
        self.token = res.json()['access_token']
        self.expires = time.monotonic() + 25 * 60
        return self.token

    def complete(self, messages, max_output, timeout) -> Reply:
        deadline = time.monotonic() + timeout
        try:
            with httpx.Client(timeout=timeout) as client:
                if self.config.provider == 'gigachat':
                    token = self._gigatoken(client, deadline)
                    url = 'https://api.giga.chat/v1/chat/completions'
                elif self.config.provider == 'openai':
                    token = os.getenv('OPENAI_API_KEY')
                    if not token:
                        raise ModelError('Укажи OPENAI_API_KEY в .env')
                    url = 'https://api.openai.com/v1/chat/completions'
                else:
                    raise ModelError('Неизвестный провайдер')
                body = {'model': self.config.model, 'messages': messages,
                        'temperature': self.config.temperature, 'max_tokens': max_output, 'stream': False}
                if self.config.provider == 'openai':
                    body['response_format'] = {'type': 'json_object'}
                remaining = deadline-time.monotonic()
                if remaining <= 0:
                    raise ModelError('Лимит времени LLM исчерпан')
                res = client.post(url, json=body, headers={'Authorization': 'Bearer '+token}, timeout=remaining)
                if res.status_code == 401 and self.config.provider == 'gigachat':
                    self.token = None
                res.raise_for_status()
                data = res.json()
                usage = data.get('usage') or {}
                return Reply(data['choices'][0]['message']['content'] or '', usage.get('prompt_tokens'), usage.get('completion_tokens'))
        except httpx.HTTPStatusError as e:
            raise ModelError(f'LLM HTTP {e.response.status_code}') from None
        except (httpx.RequestError, OSError) as e:
            raise ModelError(f'Ошибка связи с LLM: {type(e).__name__}') from None
        except (ValueError, KeyError, TypeError, IndexError):
            raise ModelError('Некорректный ответ LLM') from None


def parse_json(text):
    text = text.strip()
    if text.startswith('```') and text.endswith('```'):
        text = text.split('\n', 1)[-1][:-3].strip()
    obj = json.loads(text)
    if not isinstance(obj, dict):
        raise ValueError('Expected JSON object')
    return obj


def estimate_tokens(messages):
    # Conservative UTF-8 byte upper-bound proxy + message framing overhead.
    return len(dump(messages).encode('utf-8')) + 64


def make_model(cfg):
    if cfg.provider not in ('gigachat', 'openai'):
        raise ValueError('llm.provider must be gigachat or openai')
    return HTTPModel(cfg)

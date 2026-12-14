import json
from pathlib import Path
from dotenv import load_dotenv
from pydantic import BaseModel, Field, model_validator

ROOT = Path(__file__).resolve().parents[1]

class LLMConfig(BaseModel):
    provider: str = 'openai'
    model: str = 'gpt-4o-mini'
    temperature: float = Field(0.1, ge=0, le=1)
    max_output_tokens: int = Field(1800, ge=128, le=4096)
    input_price_per_1000: float | None = Field(None, ge=0)
    output_price_per_1000: float | None = Field(None, ge=0)
    currency: str = 'USD'

class AgentConfig(BaseModel):
    max_steps: int = Field(28, ge=1, le=100)
    max_tokens: int = Field(100000, ge=256)
    max_context_chars: int = Field(42000, ge=8000, le=100000)
    max_seconds: int = Field(300, ge=1, le=1800)
    history_turns: int = Field(4, ge=1, le=10)

class ToolConfig(BaseModel):
    timeout: float = Field(20, gt=0, le=120)
    max_papers: int = Field(5, ge=1, le=10)
    max_pdf_mb: int = Field(15, ge=1, le=50)
    max_page_chars: int = Field(10000, ge=1000, le=10000)

class StorageConfig(BaseModel):
    database: Path = Path('data/agent.sqlite3')
    traces: Path = Path('data/traces')

class ServerConfig(BaseModel):
    host: str = '127.0.0.1'
    port: int = Field(8000, ge=1, le=65535)

class Config(BaseModel):
    llm: LLMConfig = Field(default_factory=LLMConfig)
    agent: AgentConfig = Field(default_factory=AgentConfig)
    tools: ToolConfig = Field(default_factory=ToolConfig)
    storage: StorageConfig = Field(default_factory=StorageConfig)
    server: ServerConfig = Field(default_factory=ServerConfig)

    @model_validator(mode='after')
    def prices(self):
        if (self.llm.input_price_per_1000 is None) != (self.llm.output_price_per_1000 is None):
            raise ValueError('Specify both token prices or neither')
        return self

def load_config(path: str | Path = ROOT / 'config.json') -> Config:
    load_dotenv(ROOT / '.env')
    p = Path(path).resolve()
    cfg = Config.model_validate_json(p.read_text(encoding='utf-8'))
    for key in ('database', 'traces'):
        val = getattr(cfg.storage, key)
        if not val.is_absolute():
            setattr(cfg.storage, key, p.parent / val)
    return cfg

def dump(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'))

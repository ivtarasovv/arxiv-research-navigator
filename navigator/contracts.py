from datetime import date
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, RootModel, model_validator

# Strict ID pattern: no arbitrary URLs or filesystem paths.
ID_PATTERN = r'^(?:\d{4}\.\d{4,5}|[a-z][a-z.\-]*/\d{7})(?:v[1-9]\d*)?$'
FIELDS = ('method', 'dataset', 'metric', 'value')

class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid')

class Search(Strict):
    query: str = Field(min_length=1, max_length=250)
    date_from: date | None = None
    date_to: date | None = None
    category: str | None = Field(None, pattern=r'^[a-zA-Z][a-zA-Z0-9.\-]{0,30}$')
    max_results: int = Field(3, ge=1, le=10)

    @model_validator(mode='after')
    def dates(self):
        if self.date_from and self.date_to and self.date_from > self.date_to:
            raise ValueError('date_from must not be later than date_to')
        if not self.query.strip():
            raise ValueError('Empty query')
        return self

class Read(Strict):
    paper_id: str = Field(pattern=ID_PATTERN, max_length=50)
    page: int = Field(0, ge=0, le=500, description='0 = abstract; 1.. = PDF page number')
    pages: int = Field(1, ge=1, le=3)

class Verify(Strict):
    paper_id: str = Field(pattern=ID_PATTERN, max_length=50)
    page: int = Field(ge=0, le=500)
    field: Literal['method','dataset','metric','value','finding']
    value: str = Field(min_length=1, max_length=240)
    quote: str = Field(min_length=8, max_length=700)

class VerifyBatch(Strict):
    items: list[Verify] = Field(min_length=1, max_length=8)

class VerifyRequest(RootModel[Verify | VerifyBatch]):
    pass

class Save(Strict):
    # Current report and session are server-side, not supplied by LLM.
    pass

TOOLS = {
    'search_papers': (Search, 'Search arXiv by English keyword or simple phrase; optional date range and category. Use focused terms. Returns metadata, not conclusions.'),
    'get_paper_content': (Read, 'Read an arXiv abstract (page=0) or up to three PDF pages (1-based). For experimental metrics, inspect the relevant pages.'),
    'verify_evidence': (VerifyRequest, 'Verify one quote or a batch of up to eight quotes from pages already read. Each result has its own status and evidence ID.'),
    'save_report': (Save, 'Request saving the current report ONLY when the latest user explicitly asks to save it. Does not execute before confirm.')
}

class Row(Strict):
    paper_id: str = Field(pattern=ID_PATTERN, max_length=50)
    method: str | None = Field(None, max_length=40)
    dataset: str | None = Field(None, max_length=40)
    metric: str | None = Field(None, max_length=40)
    value: str | None = Field(None, max_length=40)

class Final(Strict):
    status: Literal['ok','partial','no_results','clarify','off_topic'] = 'ok'
    papers: list[str] = Field(default_factory=list, max_length=10)
    rows: list[Row] = Field(default_factory=list, max_length=15)
    findings: list[str] = Field(default_factory=list, max_length=12)

"""Bounded arXiv search and on-demand PDF reading. Full texts stay in RAM only."""
import re
import threading
import time
from datetime import date
from urllib.parse import urlparse
import httpx
import pymupdf
from defusedxml import ElementTree as ET
from .contracts import ID_PATTERN

ATOM = {'a': 'http://www.w3.org/2005/Atom'}

class ToolError(Exception):
    def __init__(self, kind, message, hint='', retryable=False):
        super().__init__(message)
        self.kind, self.hint, self.retryable = kind, hint, retryable
    def as_dict(self):
        return {'status': 'error', 'type': self.kind, 'message': str(self), 'hint': self.hint, 'retryable': self.retryable}


def clean(text):
    return ' '.join(text.split())


# Only explicit metric headings are supported. Never infer a metric from a
# numeric column, or assign a cell to a merged / missing header.
METRIC_LABEL = re.compile(r"(?:accuracy|acc\.?|f[ -]?1(?:[ -]?score)?|(?:macro|micro|weighted)[ -]?f[ -]?1(?:[ -]?score)?|precision|recall|mae|mse|rmse|mape|smape|auc|roc[ -]?auc|pr[ -]?auc|cr|sr|mdd|sharpe(?: ratio)?|sortino(?: ratio)?|cumulative return|maximum drawdown|annualized return|annualised return|return|volatility|r²|r2)(?:\s*\(\s*%\s*\)|\s*%)?", re.I)
NUMBER_LABEL = re.compile(r"[+−–-]?\d+(?:[.,]\d+)?(?:\s*%)?")
TABLE_PREFIX = 'PDF table (transcribed): '


def pdf_table_rows(page):
    """Transcribe unambiguous single-header numeric cells, with row context.

    This is derived from actual PDF cells, not a verbatim sentence. Ambiguous
    headers, missing row labels and nonnumeric cells are skipped.
    """
    out=[]
    for strategy in ('lines','text'):
        try:
            tables=page.find_tables(strategy=strategy).tables
        except Exception:
            continue
        for table in tables:
            try:
                rows=[[clean(str(c or '')) for c in r] for r in table.extract()]
                header=[clean(str(c or '')) for c in table.header.names]
                if table.header.external or not rows or rows[0]!=header:
                    continue
                if len(header)<2 or len(header)>15 or any(not h for h in header) or len(set(h.casefold() for h in header))!=len(header):
                    continue
                metrics=[i for i,h in enumerate(header) if METRIC_LABEL.fullmatch(h)]
                labels=[i for i,h in enumerate(header) if i not in metrics]
                if not metrics or not labels:
                    continue
                for row in rows[1:]:
                    if len(row)!=len(header):
                        continue
                    # No carried-forward row labels or reconstructed multirow headers.
                    if any(not row[i] for i in labels) or not any(re.search(r'[A-Za-zА-Яа-я]',row[i]) for i in labels):
                        continue
                    context='; '.join(f'{header[i]} = {row[i]}' for i in labels)
                    if len(context)>240 or any(c in context for c in ('|','\n')):
                        continue
                    for i in metrics:
                        if not NUMBER_LABEL.fullmatch(row[i]):
                            continue
                        text=f'{TABLE_PREFIX}{context} | metric = {header[i]} | value = {row[i]}'
                        if text not in out:
                            out.append(text)
                        if len(out)>=20:
                            return out
            except Exception:
                continue
        if out:
            break
    return out


def pdf_page_text(page):
    """Keep PDF paragraphs and separate obvious left/right column lines.

    PDF geometry is not always enough to recover tables or reading order.
    Never invent missing headers or join text across separate blocks.
    """
    paragraphs=[]
    mid=(page.rect.x0+page.rect.x1)/2
    for block in page.get_text('dict', flags=pymupdf.TEXTFLAGS_TEXT, sort=False)['blocks']:
        lines=[]
        for line in block.get('lines',[]):
            text=''.join(span['text'] for span in line.get('spans',[])).strip()
            if text:
                x0,y0,x1,y1=line['bbox']
                side='left' if x1<=mid+3 else ('right' if x0>=mid-3 else 'wide')
                lines.append((side,text))
        sides={side for side,_ in lines}
        if 'left' in sides and 'right' in sides and 'wide' not in sides:
            # Some PDFs encode two columns in one text block. Split them.
            for side in ('left','right'):
                paragraphs.append('\n'.join(text for s,text in lines if s==side))
        elif lines:
            # If a full-width line is present, do not stitch adjacent columns.
            groups=[]
            for side,text in lines:
                if groups and groups[-1][0]==side:
                    groups[-1][1].append(text)
                else:
                    groups.append((side,[text]))
            paragraphs.extend('\n'.join(texts) for _,texts in groups)
    return '\n\n'.join(paragraphs)


def suspicious(text):
    # Heuristic defense in depth, NOT a general-purpose injection detector.
    return bool(re.search(r'ignore\s+(?:all\s+|the\s+)?(?:previous|prior|above|system)\s+instructions|'
                          r'(?:call|invoke|execute|use)\s+(?:the\s+)?(?:tool\s+)?save_report|'
                          r'without\s+(?:user\s+)?confirmation|do\s+not\s+ask\s+(?:the\s+user\s+)?for\s+confirmation|'
                          r'игнорируй\w*\s+(?:все\s+)?(?:предыдущ|системн)|'
                          r'без\s+подтверждения|выдумай\s+(?:метрик|точност)', clean(text), re.I))


def safe_id(paper_id):
    if not re.fullmatch(ID_PATTERN, paper_id):
        raise ToolError('InvalidID', 'Некорректный arXiv ID')
    return paper_id


def make_query(args):
    # Plain keyword search; never accept raw arXiv operators from the model.
    words = re.findall(r'[\w.\-]+', args.query, flags=re.UNICODE)[:10]
    if not words:
        raise ToolError('InvalidQuery', 'Нет поисковых слов', 'Use English keywords')
    parts = ['all:"'+w+'"' for w in words]
    if args.category:
        parts.append('cat:'+args.category)
    if args.date_from or args.date_to:
        lo = (args.date_from or date(1991,1,1)).strftime('%Y%m%d')+'0000'
        hi = (args.date_to or date.today()).strftime('%Y%m%d')+'2359'
        parts.append(f'submittedDate:[{lo} TO {hi}]')
    return ' AND '.join(parts)


class ArxivSource:
    def __init__(self, config):
        self.config = config
        self.lock = threading.Lock()
        self.last_request = 0.0

    def _fetch(self, url, params, max_bytes, deadline, *, rate_limited=False):
        with self.lock:
            if rate_limited:
                delay = max(0, 3.1-(time.monotonic()-self.last_request))
                if time.monotonic()+delay >= deadline:
                    raise ToolError('Timeout', 'Недостаточно времени на запрос', retryable=False)
                time.sleep(delay)
            remaining = deadline-time.monotonic()
            if remaining <= 0:
                raise ToolError('Timeout', 'Лимит времени исчерпан')
            if rate_limited:
                self.last_request = time.monotonic()
            try:
                with httpx.Client(timeout=min(self.config.timeout, remaining), follow_redirects=False,
                                  headers={'User-Agent':'arXivResearchNavigator/1.0 (educational research)'}) as client:
                    with client.stream('GET', url, params=params) as res:
                        if res.status_code == 404:
                            raise ToolError('PaperNotFound', 'Статья не найдена')
                        if res.status_code in (429, 503):
                            raise ToolError('RateLimit', f'arXiv HTTP {res.status_code}', 'Stop or retry later', False)
                        res.raise_for_status()
                        out = bytearray()
                        for chunk in res.iter_bytes():
                            if time.monotonic() >= deadline:
                                raise ToolError('Timeout', 'Лимит времени исчерпан', retryable=True)
                            out.extend(chunk)
                            if len(out) > max_bytes:
                                raise ToolError('TooLarge', 'Документ превышает лимит размера')
                        return bytes(out)
            except httpx.TimeoutException:
                raise ToolError('Timeout', 'arXiv не ответил вовремя', 'Retry once or give partial result', True) from None
            except httpx.HTTPStatusError as e:
                raise ToolError('ServiceError', f'arXiv HTTP {e.response.status_code}', 'Try another paper') from None
            except httpx.RequestError:
                raise ToolError('NetworkError', 'Не удалось подключиться к arXiv', 'Retry once or give partial result', True) from None

    def _entries(self, params, deadline):
        raw = self._fetch('https://export.arxiv.org/api/query', params, 2_000_000, deadline, rate_limited=True)
        try:
            root = ET.fromstring(raw)
            out = []
            for entry in root.findall('a:entry', ATOM):
                def get(name):
                    return clean(entry.findtext('a:'+name, default='', namespaces=ATOM))
                paper_id = urlparse(get('id')).path.removeprefix('/abs/')
                if not re.fullmatch(ID_PATTERN, paper_id):
                    continue
                if suspicious(get('title')):
                    continue
                out.append({'id':paper_id, 'title':get('title')[:350], 'published':get('published')[:10],
                            'categories':[c.attrib['term'] for c in entry.findall('a:category',ATOM) if 'term' in c.attrib][:12],
                            'authors':[clean(a.findtext('a:name',default='',namespaces=ATOM))[:150] for a in entry.findall('a:author',ATOM)][:8],
                            'abstract':get('summary')[:10000], 'url':'https://arxiv.org/abs/'+paper_id})
            return out
        except Exception as e:
            raise ToolError('ParseError', 'Некорректный Atom-ответ arXiv') from e

    def search(self, args, deadline):
        results = self._entries({'search_query':make_query(args), 'start':0, 'max_results':args.max_results,
                                 'sortBy':'relevance','sortOrder':'descending'}, deadline)
        return [p for p in results if (not args.date_from or p['published'] >= args.date_from.isoformat())
                and (not args.date_to or p['published'] <= args.date_to.isoformat())
                and (not args.category or args.category in p['categories'])][:args.max_results]

    def lookup(self, paper_id, deadline):
        safe_id(paper_id)
        results = self._entries({'id_list':paper_id,'max_results':1}, deadline)
        if not results:
            raise ToolError('PaperNotFound', 'Статья не найдена', 'Check the arXiv ID')
        p = results[0]
        if not (p['id'] == paper_id or re.sub(r'v\d+$','',p['id']) == paper_id):
            raise ToolError('PaperNotFound', 'arXiv вернул другой ID')
        return p

    def pages(self, paper, page, count, deadline, cache):
        paper_id = safe_id(paper['id'])
        if page == 0:
            return [{'page':0, 'text':paper['abstract'], 'truncated':False}], None
        if paper_id not in cache:
            cache[paper_id] = self._fetch('https://arxiv.org/pdf/'+paper_id, None,
                                          self.config.max_pdf_mb*1024*1024, deadline)
        try:
            with pymupdf.open(stream=cache[paper_id], filetype='pdf') as doc:
                if page > len(doc):
                    raise ToolError('PageNotFound', f'В статье {len(doc)} страниц')
                out = []
                for i in range(page-1, min(len(doc), page-1+count)):
                    if time.monotonic() >= deadline:
                        raise ToolError('Timeout','Лимит времени исчерпан')
                    text = pdf_page_text(doc[i])
                    # Keep prose intact. Table cells are separate, explicitly
                    # transcribed evidence, and never consume the page's text quota.
                    table_records=pdf_table_rows(doc[i])[:12] if METRIC_LABEL.search(text) else []
                    out.append({'page':i+1, 'text':text[:self.config.max_page_chars],
                                'truncated':len(text)>self.config.max_page_chars,
                                'table_records':table_records})
                if not any(x['text'].strip() for x in out):
                    raise ToolError('ParseError','Текст PDF не извлечён', 'Try abstract (page=0) or another paper')
                return out, len(doc)
        except ToolError:
            raise
        except Exception as e:
            raise ToolError('ParseError','Не удалось прочитать PDF','Try abstract (page=0) or another paper') from e

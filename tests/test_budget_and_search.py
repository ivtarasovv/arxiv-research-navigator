"""Regression tests: a fresh search cannot loop through old session results."""
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import pymupdf
from navigator.agent import Agent
from navigator.model import Reply
from navigator.settings import Config, dump
from navigator.sources import ArxivSource, TABLE_PREFIX
from navigator.storage import Storage
from evals.fixtures import A, B, FixtureSource, PAPERS
from test_structured_analysis import ExtractingModel, tool


class RegressionTests(unittest.TestCase):
    def test_new_search_in_existing_session_ignores_stale_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg=Config()
            cfg.storage.database=Path(tmp)/'db.sqlite3'
            cfg.storage.traces=Path(tmp)/'traces'
            storage=Storage(cfg.storage.database)
            sid=storage.new_session()['session_id']
            previous=ExtractingModel([tool('get_paper_content',paper_id=A,page=1)])
            Agent(cfg,storage,FixtureSource(),previous).run(sid,f'Сравни метод, датасет и метрики статьи {A} со страницы 1.')
            self.assertTrue(storage.load(sid)['history'])
            # Simulate the planner selecting its old report once; it must retry search.
            model=ExtractingModel([{'type':'final','status':'partial','papers':[A]},tool('search_papers',query='financial forecasting',max_results=2)])
            result=Agent(cfg,storage,FixtureSource(),model).run(sid,'Найди две статьи по прогнозированию и сравни их методы, датасеты и метрики.')
            self.assertNotIn('history',model.contexts[0])
            self.assertNotIn('evidence_index',model.contexts[0])
            self.assertEqual([r['paper_id'] for r in result['report']['rows']],[A,B])
            self.assertEqual(result['report']['status'],'ok')
            self.assertEqual(result['usage']['steps'],4)

    def test_invalid_extraction_does_not_starve_other_papers(self):
        class BadFirstPaper(ExtractingModel):
            def complete(self,messages,max_output,timeout):
                ctx=json.loads(messages[-1]['content'])
                if ctx.get('paper_title')==PAPERS[A]['title']:
                    return Reply('{"type":"final"}',100,20)
                return super().complete(messages,max_output,timeout)
        with tempfile.TemporaryDirectory() as tmp:
            cfg=Config();cfg.storage.database=Path(tmp)/'db.sqlite3';cfg.storage.traces=Path(tmp)/'traces'
            storage=Storage(cfg.storage.database);sid=storage.new_session()['session_id']
            model=BadFirstPaper([tool('search_papers',query='financial forecasting',max_results=2)])
            r=Agent(cfg,storage,FixtureSource(),model).run(sid,'Найди две статьи по прогнозированию и сравни методы, датасеты и метрики.')
            self.assertEqual(r['report']['rows'][1]['value']['value'],'0.18')
            self.assertEqual(r['report']['status'],'partial')
            self.assertEqual(r['usage']['steps'],4)
            self.assertNotIn('max_steps',r['answer'])

    def test_table_records_do_not_replace_page_prose(self):
        cfg=Config();cfg.tools.max_page_chars=1000
        with pymupdf.open() as doc:
            p=doc.new_page(); p.insert_text((50,80),'Method: Transformer. Dataset: FiQA. Accuracy: 87.2%.')
            pdf=doc.tobytes()
        rows=[f'{TABLE_PREFIX}Model = model{i} | metric = Accuracy | value = 87.2%' for i in range(20)]
        source=ArxivSource(cfg.tools)
        with patch('navigator.sources.pdf_table_rows',return_value=rows):
            pages,total=source.pages({'id':A},1,1,time.monotonic()+10,{A:pdf})
        self.assertIn('Method: Transformer. Dataset: FiQA.',pages[0]['text'])
        self.assertNotIn(TABLE_PREFIX,pages[0]['text'])
        self.assertEqual(len(pages[0]['table_records']),12)
        self.assertFalse(pages[0]['truncated'])


if __name__=='__main__': unittest.main()

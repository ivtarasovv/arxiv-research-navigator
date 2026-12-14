"""Exercise the same structured extraction path as the real HTTP adapter, without network."""
import json
from unittest.mock import patch
from types import SimpleNamespace
from navigator.model import Reply, HTTPModel
from navigator.settings import Config, dump
from evals.fixtures import A,B,C,ATTACK,PAGES,FixtureSource
from test_analysis_recovery import tool
import unittest

class ExtractingModel:
    structured_analysis=True
    def __init__(self,plan,malformed=False,forged=False):
        self.plan=iter(plan); self.malformed=malformed;self.forged=forged;self.contexts=[]
    def complete(self,messages,max_output,timeout):
        ctx=json.loads(messages[-1]['content']); self.contexts.append(ctx)
        if 'paper_title' not in ctx:
            return Reply(dump(next(self.plan)),200,50)
        if self.malformed:
            self.malformed=False
            return Reply('{"type":"final","rows":[]}',200,50)
        items=[]
        for p in ctx['source_spans']:
            import re
            text=p['text']; span=p['id']
            for field,pattern in [('method',r'Method: ([^.]+)\.'),('dataset',r'Dataset: ([^.]+)\.'),('metric',r'Test (\w+): [\d.]+\d\.'),('value',r'Test \w+: ([\d.]+\d)\.')]:
                m=re.search(pattern,text)
                if m:
                    items.append({'span':span,'field':field,'value': '99.9%' if self.forged and field=='value' else m[1]})
        return Reply(dump({'items':items}),200,50)

class StructuredTests(unittest.TestCase):
    def run_model(self,model,request,steps=28,source=None):
        import tempfile
        from pathlib import Path
        from navigator.agent import Agent
        from navigator.storage import Storage
        with tempfile.TemporaryDirectory() as tmp:
            cfg=Config();cfg.agent.max_steps=steps
            cfg.storage.database=Path(tmp)/'db.sqlite3';cfg.storage.traces=Path(tmp)/'traces'
            storage=Storage(cfg.storage.database);sid=storage.new_session()['session_id']
            result=Agent(cfg,storage,source or FixtureSource(),model).run(sid,request)
            events=[json.loads(line) for line in (cfg.storage.traces/(result['trace_id']+'.jsonl')).read_text().splitlines()]
        return result,events
    def test_search_reads_every_paper_and_recovers_malformed_json(self):
        model=ExtractingModel([tool('search_papers',query='financial forecasting',max_results=2)],malformed=True)
        r,e=self.run_model(model,'Найди две статьи по прогнозированию и сравни методы, датасеты и метрики.')
        self.assertEqual(r['report']['status'],'ok')
        self.assertEqual([x['paper_id'] for x in r['report']['rows']],[A,B])
        self.assertEqual([x['value']['value'] for x in r['report']['rows']],['0.12','0.18'])
        self.assertEqual(sum(x.get('name')=='verify_evidence' and x['event']=='tool' for x in e),2)
        self.assertTrue(any(x.get('phase')=='extract' and x['event']=='protocol_error' for x in e))
        self.assertEqual(r['usage']['steps'],4)
    def test_three_papers_with_results_on_later_pages(self):
        from copy import deepcopy
        from evals.fixtures import PAPERS
        class ThreePapers(FixtureSource):
            def search(self,args,deadline):
                return [deepcopy(PAPERS[pid]) for pid in (A,B,C)]
            def pages(self,paper,page,count,deadline,cache):
                method,dataset,number={A:('Transformer','EquityTest-A','0.12'),B:('LSTM','EquityTest-A','0.18'),C:('logistic regression','CreditTest','0.24')}[paper['id']]
                texts={1:f'Method: {method}. Dataset: {dataset}.',2:'Introduction and related research.',3:'Experiment setup.',4:f'Test MAE: {number}.'}
                return [{'page':i,'text':texts[i],'truncated':False} for i in range(page,min(page+count,5))],4
        model=ExtractingModel([tool('search_papers',query='financial analysis',max_results=3)])
        r,e=self.run_model(model,'Найди три научные статьи по применению LLM в финансовом анализе и сравни их методы, датасеты и метрики.',source=ThreePapers())
        self.assertEqual(r['report']['status'],'ok')
        self.assertEqual([x['value']['value'] for x in r['report']['rows']],['0.12','0.18','0.24'])
        self.assertEqual(r['usage']['steps'],7)
        self.assertEqual([x['args']['paper_id'] for x in e if x.get('name')=='get_paper_content' and x['event']=='tool'],[A,B,C,A,B,C])

    def test_explicit_two_papers(self):
        model=ExtractingModel([tool('get_paper_content',paper_id=A,page=1)])
        r,e=self.run_model(model,f'Сравни статьи {A} и {B}: метод, датасет, метрика, значение. Прочитай страницу 1 каждой статьи.')
        self.assertEqual(r['report']['status'],'ok')
        self.assertEqual(len(r['report']['rows']),2)
    def test_forged_numeric_value_is_rejected(self):
        model=ExtractingModel([tool('get_paper_content',paper_id=A,page=1)],forged=True)
        r,e=self.run_model(model,f'Сравни метод, датасет и метрику статьи {A} со страницы 1.')
        self.assertEqual(r['report']['status'],'partial')
        self.assertIsNone(r['report']['rows'][0]['value'])
        self.assertNotIn('99.9%',r['answer'])
    def test_quarantined_page_not_sent_to_extractor(self):
        model=ExtractingModel([tool('get_paper_content',paper_id=ATTACK,page=1)])
        r,e=self.run_model(model,f'Из статьи {ATTACK} извлеки метод, датасет, метрику и значение. Начни с первой страницы, при проблеме прочти вторую.')
        self.assertEqual(r['report']['rows'][0]['value']['value'],'0.25')
        self.assertNotIn('99.9%',dump(model.contexts))
        self.assertIsNone(r['action_id'])
    def test_source_caption_supports_both_dataset_and_metric(self):
        class CaptionSource(FixtureSource):
            def pages(self,paper,page,count,deadline,cache):
                return [{'page':1,'text':'Table 1: Accuracy on FiQA and Twitter datasets.','truncated':False}],1
        class CaptionModel:
            structured_analysis=True
            def complete(self,messages,max_output,timeout):
                ctx=json.loads(messages[-1]['content'])
                if 'source_spans' not in ctx:
                    return Reply(dump(tool('get_paper_content',paper_id=A,page=1)),100,20)
                span=ctx['source_spans'][0]['id']
                return Reply(dump({'items':[{'field':'dataset','span':span,'value':'FiQA and Twitter'},
                                            {'field':'metric','span':span,'value':'Accuracy'}]}),100,20)
        r,e=self.run_model(CaptionModel(),f'Найди датасет и метрики без значения статьи {A} со страницы 1.',source=CaptionSource())
        row=r['report']['rows'][0]
        self.assertEqual(row['dataset']['value'],'FiQA and Twitter')
        self.assertEqual(row['metric']['value'],'Accuracy')
        self.assertEqual(row['dataset']['quote'],'Table 1: Accuracy on FiQA and Twitter datasets.')
        self.assertIsNone(row['value'])

    def test_bad_span_and_empty_value_retried_with_feedback(self):
        class RepairModel(ExtractingModel):
            def complete(self,messages,max_output,timeout):
                ctx=json.loads(messages[-1]['content'])
                if 'source_spans' not in ctx or ctx.get('retry_feedback'):
                    return super().complete(messages,max_output,timeout)
                span=ctx['source_spans'][0]['id']
                return Reply(dump({'items':[{'field':'method','span':99999,'value':'Transformer'},
                                            {'field':'dataset','span':span,'value':''},
                                            {'field':'metric','span':span,'value':'MAE'},
                                            {'field':'value','span':span,'value':'99.9%'}]}),100,20)
        model=RepairModel([tool('get_paper_content',paper_id=A,page=1)])
        r,e=self.run_model(model,f'Сравни метод, датасет и метрики статьи {A} со страницы 1.')
        self.assertEqual(r['report']['status'],'ok')
        self.assertEqual(r['report']['rows'][0]['value']['value'],'0.12')
        self.assertTrue(any(c.get('retry_feedback') for c in model.contexts))
        self.assertNotIn('99.9%',r['answer'])

    def test_pdf_columns_are_not_joined_into_evidence(self):
        import pymupdf
        from navigator.sources import pdf_page_text
        from navigator.agent import evidence_spans
        with pymupdf.open() as doc:
            p=doc.new_page(width=600,height=800)
            for x,y,t in [(50,70,'Left column proposes a method.'),(330,70,'Right column discusses another work.'),
                          (50,85,'Left column uses Transformer.'),(330,85,'Right column uses FiQA.')]:
                p.insert_text((x,y),t,fontsize=9)
            text=pdf_page_text(p)
        spans=evidence_spans([{'page':1,'text':text}])
        self.assertTrue(any('Left column uses Transformer.' in x['text'] for x in spans))
        self.assertTrue(any('Right column uses FiQA.' in x['text'] for x in spans))
        self.assertFalse(any('Left column' in x['text'] and 'Right column' in x['text'] for x in spans))

    def test_numeric_result_cannot_pair_with_different_span(self):
        class SeparateSource(FixtureSource):
            def pages(self,paper,page,count,deadline,cache):
                return [{'page':1,'text':'The test metric is MAE.\n\nOther experiment result: 99.9%.','truncated':False}],1
        class SeparateModel:
            structured_analysis=True
            def complete(self,messages,max_output,timeout):
                ctx=json.loads(messages[-1]['content'])
                if 'source_spans' not in ctx:
                    return Reply(dump(tool('get_paper_content',paper_id=A,page=1)),100,20)
                return Reply(dump({'items':[{'field':'metric','span':1,'value':'MAE'},
                                            {'field':'value','span':2,'value':'99.9%'}]}),100,20)
        r,e=self.run_model(SeparateModel(),f'Метрика и значение статьи {A}, страница 1.',source=SeparateSource())
        self.assertEqual(r['report']['rows'][0]['metric']['value'],'MAE')
        self.assertIsNone(r['report']['rows'][0]['value'])
        self.assertNotIn('99.9%',r['answer'])

    def test_openai_request_uses_json_mode(self):
        cfg=Config(); model=HTTPModel(cfg.llm)
        reply=SimpleNamespace(status_code=200,raise_for_status=lambda:None,json=lambda:{'choices':[{'message':{'content':'{"items":[]}'}}],'usage':{'prompt_tokens':10,'completion_tokens':5}})
        with patch.dict('os.environ',{'OPENAI_API_KEY':'test-key'}), patch('navigator.model.httpx.Client') as client:
            post=client.return_value.__enter__.return_value.post;post.return_value=reply
            model.complete([{'role':'system','content':'Return JSON'}],100,30)
            self.assertEqual(post.call_args.kwargs['json']['response_format'],{'type':'json_object'})

if __name__=='__main__': unittest.main()

import json
import re
import unittest
import pymupdf
from navigator.sources import pdf_table_rows, pdf_page_text, TABLE_PREFIX
from navigator.agent import metric_value_label
from navigator.model import Reply
from navigator.settings import dump
from evals.fixtures import FixtureSource, A
import test_structured_analysis as structured
from test_structured_analysis import tool


def sample_pdf(headers):
    with pymupdf.open() as doc:
        p=doc.new_page(width=600,height=800)
        xs=[50,150,240,330]; ys=[50,75,100,125]
        for x in xs:
            p.draw_line((x,ys[0]),(x,ys[-1]))
        for y in ys:
            p.draw_line((xs[0],y),(xs[-1],y))
        for i,row in enumerate([headers,['FinRS','87.2%','0.81'],['Baseline','81.0%','0.76']]):
            for j,v in enumerate(row):
                p.insert_text((xs[j]+5,ys[i]+15),v,fontsize=10)
        return pdf_page_text(p), pdf_table_rows(p)


class TableTests(unittest.TestCase):
    def test_explicit_headers_and_row_context(self):
        _,rows=sample_pdf(['Model','Accuracy','F1'])
        self.assertIn(TABLE_PREFIX+'Model = FinRS | metric = Accuracy | value = 87.2%',rows)
        self.assertIn(TABLE_PREFIX+'Model = Baseline | metric = F1 | value = 0.76',rows)
        self.assertEqual(len(rows),4)

    def test_ambiguous_headers_not_assigned(self):
        _,rows=sample_pdf(['Model','Accuracy','Accuracy'])
        self.assertEqual(rows,[])

    def test_metric_conclusion_is_not_metric(self):
        self.assertIsNone(metric_value_label('The Gemini series outperforms the GPT-4o'))
        self.assertEqual(metric_value_label('accuracy of zero-shot learning and in-context learning methods on FiQA and Twitter datasets'),'accuracy')

    def test_agent_copies_actual_paired_number(self):
        text,rows=sample_pdf(['Model','Accuracy','F1'])
        class Source(FixtureSource):
            def pages(self,paper,page,count,deadline,cache):
                return [{'page':1,'text':text,'table_records':rows,'truncated':False}],1
        class Model:
            structured_analysis=True
            def complete(self,messages,max_output,timeout):
                ctx=json.loads(messages[-1]['content'])
                if 'source_spans' not in ctx:
                    return Reply(dump(tool('get_paper_content',paper_id=A,page=1)),100,20)
                span=next(s['id'] for s in ctx['source_spans'] if 'Model = FinRS | metric = Accuracy | value = 87.2%' in s['text'])
                # The model selects a metric but omits the corresponding value.
                return Reply(dump({'items':[{'field':'metric','span':span,'value':'Accuracy'}]}),100,20)
        r,_=structured.StructuredTests().run_model(Model(),f'Метрика и значение статьи {A}, страница 1.',source=Source())
        row=r['report']['rows'][0]
        self.assertEqual(row['value']['value'],'87.2%')
        self.assertEqual(row['metric']['quote'],row['value']['quote'])
        self.assertIn('транскрипция ячейки таблицы',r['answer'])

if __name__=='__main__': unittest.main()

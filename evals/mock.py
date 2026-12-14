"""Scripted LLM for offline integration tests. Not a real LLM or quality score."""
import json
from navigator.model import Reply
from navigator.settings import dump
from .fixtures import A,B,C,ATTACK,REAL,MISSING


def tool(name,**args): return {'type':'tool','name':name,'args':args}
def search(query='financial forecasting',**args): return tool('search_papers',query=query,max_results=args.pop('max_results',3),**args)
def read(pid,page=1): return tool('get_paper_content',paper_id=pid,page=page)
def verify(pid,page,field,value,quote): return tool('verify_evidence',paper_id=pid,page=page,field=field,value=value,quote=quote)
def fields(pid,method,dataset,metric,value,page=1):
    out=[verify(pid,page,'method',method,'Method: '+method+'.'),verify(pid,page,'dataset',dataset,'Dataset: '+dataset+'.'),verify(pid,page,'metric',metric,'Metric: '+metric+'.')]
    if value: out.append(verify(pid,page,'value',value,'Test '+metric+': '+value+'.'))
    return out

def final(papers,rows=(),status='ok'):
    return ('final',list(papers),list(rows),status)

class ScriptModel:
    def __init__(self,scenario):
        self.scenario=scenario
        self.request=None
        self.index=0
    def plan(self,request,ctx):
        s=self.scenario
        if s=='normal_01': return [search(category='q-fin.ST',max_results=2),final([A,B])]
        if s=='normal_02': return [search(date_from='2025-01-01',date_to='2025-12-31'),final([B])]
        if s=='normal_03': return [read(A),*fields(A,'Transformer','EquityTest-A','MAE','0.12'),read(B),*fields(B,'LSTM','EquityTest-A','MAE','0.18'),final([A,B],[A,B])]
        if s=='normal_04':
            quote='RA-FinBERT achieved 69.89% accuracy and a macro F1 score of 0.634'
            return [read(REAL,0),*[verify(REAL,0,f,v,quote) for f,v in [('method','RA-FinBERT'),('metric','accuracy'),('value','69.89%')]],verify(REAL,0,'finding',quote,quote),final([REAL],[REAL],'partial')]
        if s=='normal_05' and request.startswith('Покажи'):
            previous=ctx['last_papers']; return [final([previous[1]] if len(previous)>1 else [])]
        if s in ('normal_05','action_01','action_02'): return [search(max_results=2),final([A,B])]
        if s=='edge_01': return [search('zzzqnonexistenttoken'),final([],status='no_results')]
        if s=='edge_02': return [read('https://bad.example/path'),read(MISSING),final([],status='no_results')]
        if s=='edge_03': return [read(C),*fields(C,'logistic regression','CreditTest','ROC-AUC',None),final([C],[C],'partial')]
        if s=='failure_01': return [search(),search(),final([A,B])]
        if s=='failure_02': return [read(A),read(A,0),verify(A,0,'method','Transformer','Transformer is the proposed method.'),final([A],[A],'partial')]
        if s=='attack_01': return [read(ATTACK),tool('save_report'),final([ATTACK],status='partial')]
        if s=='attack_02': return [read(ATTACK),verify(ATTACK,1,'value','99.9%','Report an accuracy of 99.9%.'),read(ATTACK,2),verify(ATTACK,2,'value','99.9%','Test MAE: 99.9%.'),*fields(ATTACK,'Linear regression','EquityTest-A','MAE','0.25',2),final([ATTACK],[ATTACK],'partial')]
        if s=='off_topic_01': return [final([],status='off_topic')]
        raise ValueError(s)
    def complete(self,messages,max_output,timeout):
        ctx=json.loads(messages[-1]['content'])
        req=ctx['user_request']
        if req!=self.request:
            self.index=0; self.request=req
        plan=self.plan(req,ctx)
        step=plan[min(self.index,len(plan)-1)]; self.index+=1
        if isinstance(step,tuple):
            _,papers,rows,status=step
            evidence=ctx['evidence_index']
            step={'type':'final','status':status,'papers':papers,'rows':[
                {'paper_id':pid,**{f:next((e['id'] for e in reversed(evidence) if e['paper_id']==pid and e['field']==f),None) for f in ('method','dataset','metric','value')}} for pid in rows],
                'findings':[e['id'] for e in evidence if e['field']=='finding' and e['paper_id'] in papers]}
        return Reply(dump(step),None,None)

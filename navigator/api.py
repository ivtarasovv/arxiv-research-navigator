import threading
from typing import Annotated
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field, StrictBool
from .agent import Agent, Trace
from .model import make_model
from .sources import ArxivSource
from .storage import Storage

class Message(BaseModel):
    session_id: str = Field(min_length=1,max_length=64)
    message: str = Field(min_length=1,max_length=4000)

class Confirm(BaseModel):
    session_id: str = Field(min_length=1,max_length=64)
    action_id: str = Field(min_length=1,max_length=64)
    approve: StrictBool

Token = Annotated[str, Header(alias='X-Session-Token', max_length=128)]


def create_app(cfg, *, source=None, model=None):
    app=FastAPI(title='arXiv Research Navigator')
    storage=Storage(cfg.storage.database)
    agent=Agent(cfg,storage,source if source is not None else ArxivSource(cfg.tools),model if model is not None else make_model(cfg.llm))
    # Single local worker: serial requests prevent concurrent updates to the same state.
    lock=threading.RLock()
    def auth(sid,token):
        if not storage.authorized(sid,token):
            raise HTTPException(403,'Invalid session or token')

    @app.get('/health')
    def health():
        return {'status':'ok'}

    @app.post('/sessions',status_code=201)
    def new_session():
        return storage.new_session()

    @app.post('/message')
    def message(body:Message, token:Token):
        with lock:
            auth(body.session_id,token)
            if not body.message.strip():
                raise HTTPException(422,'Empty message')
            return agent.run(body.session_id,body.message.strip())

    @app.post('/confirm')
    def confirm(body:Confirm, token:Token):
        with lock:
            auth(body.session_id,token)
            trace=Trace(cfg.storage.traces)
            result=storage.confirm(body.session_id,body.action_id,body.approve)
            if result is None:
                trace.add('confirm',decision='deny',action_id=body.action_id)
                raise HTTPException(404,'Action not found in this session')
            trace.add('confirm',decision=result['status'],action_id=body.action_id)
            return {**result,'trace_id':trace.id}

    @app.get('/state/{session_id}')
    def state(session_id:str,token:Token):
        with lock:
            auth(session_id,token)
            return {**storage.load(session_id),'actions':storage.actions(session_id)}

    @app.get('/reports/{report_id}')
    def report(report_id:str,session_id:str,token:Token):
        with lock:
            auth(session_id,token)
            result=storage.report(session_id,report_id)
            if result is None:
                raise HTTPException(404,'Report not found in this session')
            return result
    return app

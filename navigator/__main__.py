"""python -m navigator: local HTTP service and terminal chat in one command."""
import argparse
import json
import os
import threading
import time
from pathlib import Path
import httpx
import uvicorn
from .api import create_app
from .settings import load_config, ROOT
from .agent import render_report


def chat(cfg):
    url=f'http://{cfg.server.host}:{cfg.server.port}'
    path=cfg.storage.database.parent/'terminal_session.json'
    path.parent.mkdir(parents=True,exist_ok=True)
    with httpx.Client(base_url=url,timeout=cfg.agent.max_seconds+30) as client:
        def new_session():
            r=client.post('/sessions'); r.raise_for_status()
            session=r.json()
            fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
            with os.fdopen(fd,'w',encoding='utf-8') as f:
                json.dump(session,f)
            os.chmod(path,0o600)
            return session
        try:
            session=json.loads(path.read_text())
            r=client.get('/state/'+session['session_id'],headers={'X-Session-Token':session['token']})
            if r.status_code != 200:
                session=new_session()
        except (OSError,ValueError,KeyError):
            session=new_session()
        print('arXiv Research Navigator | /help — команды | /exit — выход')
        while True:
            try:
                message=input('\nВы: ').strip()
            except (EOFError,KeyboardInterrupt):
                print(); break
            if not message:
                continue
            if message in ('/exit','/quit'):
                break
            if message=='/help':
                print('Введите запрос по статьям. /save — подготовить сохранение отчёта.\n/confirm ID — подтвердить; /reject ID — отклонить.\n/report ID — открыть сохранённый отчёт; /state — состояние; /new — новая сессия; /exit — выход.')
                continue
            try:
                if message=='/new':
                    session=new_session(); print('Создана новая сессия.'); continue
                sid=session['session_id']; headers={'X-Session-Token':session['token']}
                cmd,_,arg=message.partition(' ')
                if cmd in ('/confirm','/reject'):
                    r=client.post('/confirm',json={'session_id':sid,'action_id':arg.strip(),'approve':cmd=='/confirm'},headers=headers)
                elif cmd=='/report':
                    r=client.get('/reports/'+arg.strip(),params={'session_id':sid},headers=headers)
                elif cmd=='/state':
                    r=client.get('/state/'+sid,headers=headers)
                else:
                    r=client.post('/message',json={'session_id':sid,'message':message},headers=headers)
                if r.is_error:
                    print('Ошибка:',r.status_code,r.text); continue
                data=r.json()
                if 'answer' in data:
                    print('\nАгент:',data['answer'])
                    print('Trace:',data['trace_id'],'| Usage:',json.dumps(data['usage'],ensure_ascii=False))
                elif cmd=='/report':
                    print(render_report(data))
                elif cmd=='/state':
                    print(json.dumps({'history':data['history'],'last_papers':data['last_papers'],'actions':data['actions']},ensure_ascii=False,indent=2))
                else:
                    print(json.dumps(data,ensure_ascii=False))
            except httpx.RequestError as e:
                print('Ошибка связи с сервисом:',type(e).__name__)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',nargs='?',choices=['local','serve','chat'],default='local')
    parser.add_argument('--config',default=str(ROOT/'config.json'))
    args=parser.parse_args()
    cfg=load_config(args.config)
    if args.mode=='chat':
        chat(cfg); return
    app=create_app(cfg)
    if args.mode=='serve':
        uvicorn.run(app,host=cfg.server.host,port=cfg.server.port,workers=1); return
    server=uvicorn.Server(uvicorn.Config(app,host=cfg.server.host,port=cfg.server.port,log_level='warning',access_log=False))
    thread=threading.Thread(target=server.run,daemon=True)
    thread.start()
    try:
        end=time.monotonic()+10
        while not server.started and thread.is_alive() and time.monotonic()<end:
            time.sleep(.05)
        if not server.started:
            raise SystemExit('Не удалось запустить HTTP-сервис; проверьте порт.')
        chat(cfg)
    finally:
        server.should_exit=True
        thread.join(timeout=5)

if __name__=='__main__':
    main()

"""Loopback-only local application server. AI-generated; see ATTRIBUTION.md."""
import json
import os
import time
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
from src.ingest import ROOT
from src.retrieval import Retriever
from src.rules import load_rules, prerequisite, matches, coverage
from src.explanations import explain
from src.careers import CAREER_PRESETS

def create_context(lexical_only=False):
    return Retriever(semantic=not lexical_only), load_rules()

def recommend(profile, retriever, rules):
    query=str(profile.get('goal',''))[:3000]+' '+' '.join(str(x) for x in profile.get('interests',[])[:7])
    completed=profile.get('completed',[])
    major=profile.get('major','CS')
    year=int(profile.get('year',2026))
    if major not in ['CS','ECE','ECE + CS'] or not 1950<=year<=2100: raise ValueError('Invalid profile')
    method=profile.get('method','hybrid' if retriever.model else 'lexical')
    start=time.perf_counter()
    ranked=retriever.rank(query,completed,method,profile.get('term',''))
    latency=time.perf_counter()-start
    for r in ranked:
        c=r['course']
        r.update(prerequisite=prerequisite(c,completed,rules),requirements=matches(c['code'],major,year,rules),
                 explanation=explain(c,query,use_api=os.getenv('ENABLE_API_EXPLANATIONS')=='1'))
    supported=[dict(code=code,matches=matches(code,major,year,rules)) for code in sorted(set(completed))]
    return dict(results=ranked,coverage=coverage(major,year),
        supported=[x for x in supported if x['matches']],latency_ms=round(latency*1000,2),method=method)

def inspect_courses(profile, retriever, rules):
    major=profile.get('major','CS');year=int(profile.get('year',2026))
    ids=profile.get('ids',[])[:2]
    return [dict(course=c,prerequisite=prerequisite(c,profile.get('completed',[]),rules),
                 requirements=matches(c['code'],major,year,rules)) for c in retriever.courses if c['id'] in ids]

class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(30)

    def send_json(self,data,status=200):
        raw=json.dumps(data).encode()
        self.send_response(status); self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)

    def do_GET(self):
        path=urlparse(self.path).path
        if path=='/health':
            return self.send_json(dict(status='ok',semantic=bool(self.server.retriever.model),neural=bool(self.server.retriever.reranker)))
        if path=='/api/catalog':
            r=self.server.retriever
            return self.send_json(dict(courses=r.courses,semantic=bool(r.model),semantic_error=r.semantic_error,
                career_presets=CAREER_PRESETS,
                neural=bool(r.reranker),neural_error=r.reranker_error,
                candidates=len(r.pool),cold_seconds=r.cold_seconds,api_enabled=os.getenv('ENABLE_API_EXPLANATIONS')=='1' and bool(os.getenv('OPENAI_API_KEY'))))
        if path=='/api/evaluation':
            p=ROOT/'data/evaluation/results.json'
            return self.send_json(json.loads(p.read_text()) if p.exists() else {'status':'Evaluation not yet run'})
        if path=='/api/training':
            p=ROOT/'data/reranker/experiments/results.json'
            result=json.loads(p.read_text()) if p.exists() else {'status':'Training evaluation pending'}
            auditfile=ROOT/'data/reranker/human_audit.json'
            if auditfile.exists():
                audit=json.loads(auditfile.read_text())
                result['human_audit']=dict(summary=audit['summary'],scope=audit['scope'])
                if 'disclosure' in result:
                    result['disclosure']=result['disclosure'].replace('Human audit pending.','A limited training/validation student audit was subsequently imported; the held-out test was not reviewed. Frozen experiment outputs are unchanged.')
            return self.send_json(result)
        if path=='/review' and self.server.server_address[0] in ['127.0.0.1','localhost']:
            raw=(ROOT/'docs/review_labels.html').read_bytes()
            self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8')
            self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw);return
        if path in ['/','/app.js','/style.css','/assets/duke-university-logo.webp']:
            p=ROOT/'src/web'/('index.html' if path=='/' else path[1:])
            raw=p.read_bytes()
            self.send_response(200);self.send_header('Content-Type',{'html':'text/html','js':'text/javascript','css':'text/css','webp':'image/webp'}[p.suffix[1:]])
            ancestors="https://huggingface.co https://*.hf.space" if os.getenv('SPACE_HOST') else "'none'"
            self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self'; script-src 'self'; connect-src 'self'; img-src 'self' data:; object-src 'none'; frame-ancestors "+ancestors)
            self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
        else: self.send_json({'error':'Not found'},404)

    def do_POST(self):
        if self.path not in ['/api/recommend','/api/inspect']: return self.send_json({'error':'Not found'},404)
        # Reject cross-origin browser writes; profile text is escaped by textContent in UI.
        origin=self.headers.get('Origin')
        allowed={f'http://127.0.0.1:{self.server.server_port}',f'http://localhost:{self.server.server_port}'}
        if os.getenv('SPACE_HOST'):allowed.add('https://'+os.environ['SPACE_HOST'])
        if os.getenv('APP_ORIGIN'):allowed.add(os.environ['APP_ORIGIN'].rstrip('/'))
        if origin and origin not in allowed:
            return self.send_json({'error':'Origin rejected'},403)
        acquired=False
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=20000: raise ValueError('Invalid profile size')
            data=json.loads(self.rfile.read(size))
            if not isinstance(data,dict):raise ValueError('Expected a JSON profile object')
            completed=data.get('completed',[])
            if not isinstance(completed,list) or len(completed)>500 or not all(isinstance(x,str) for x in completed):
                raise ValueError('Invalid completed-course list')
            acquired=self.server.inference_gate.acquire(blocking=False)
            if not acquired:return self.send_json({'error':'The application is busy. Please retry shortly.'},429)
            self.send_json(recommend(data,self.server.retriever,self.server.rules) if self.path=='/api/recommend'
                           else inspect_courses(data,self.server.retriever,self.server.rules))
        except (ValueError,TypeError,KeyError) as e: self.send_json({'error':str(e)},400)
        except Exception: self.send_json({'error':'Recommendation failed; check server log and model setup.'},500)
        finally:
            if acquired:self.server.inference_gate.release()

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--lexical-only',action='store_true');p.add_argument('--port',type=int,default=8501)
    p.add_argument('--host',default='127.0.0.1',help='Default loopback; use 0.0.0.0 explicitly only in a deployment container.')
    args=p.parse_args()
    retriever,rules=create_context(args.lexical_only)
    server=ThreadingHTTPServer((args.host,args.port),Handler);server.retriever=retriever;server.rules=rules
    server.inference_gate=threading.BoundedSemaphore(1)
    print(f'Duke Course Compass: http://127.0.0.1:{args.port} | semantic={bool(retriever.model)}',flush=True)
    if retriever.semantic_error: print(retriever.semantic_error,flush=True)
    server.serve_forever()

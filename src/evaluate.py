"""Reproducible evaluation with fixed splits, paired ablations, and raw rankings. AI-generated."""
import csv
import json
import math
import os
import platform
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from src.ingest import ROOT
from src.retrieval import Retriever, MODEL_ID
from src.explanations import explain, PROMPTS

def metrics(ids, judgments):
    grades={j['course_id']:j['grade'] for j in judgments}
    relevant={i for i,g in grades.items() if g>=2}
    hits=sum(i in relevant for i in ids[:5])
    dcg=sum((2**grades.get(i,0)-1)/math.log2(rank+2) for rank,i in enumerate(ids[:5]))
    ideal=sum((2**g-1)/math.log2(rank+2) for rank,g in enumerate(sorted(grades.values(),reverse=True)[:5]))
    return dict(precision=hits/5,recall=hits/len(relevant) if relevant else 0,ndcg=dcg/ideal if ideal else 0)

def run():
    out=ROOT/'data/evaluation'
    judgments=json.loads((out/'judgments.json').read_text())
    raw=[];summaries=[];cold={};errors=[]
    for titles in [True,False]:
        r=Retriever(titles=titles)
        if r.model is None: errors.append(r.semantic_error)
        methods=['lexical','semantic','hybrid'] if r.model else ['lexical']
        for method in methods:
            for q in judgments['queries']:
                # One unmeasured warm-up, then three identical timed calls per query/config.
                r.rank(q['query'],q['completed'],method)
                durations=[]
                for _ in range(3):
                    start=time.perf_counter();ranked=r.rank(q['query'],q['completed'],method);durations.append(1000*(time.perf_counter()-start))
                ids=[x['course']['id'] for x in ranked]
                assert not any(x['course']['code'] in q['completed'] for x in ranked)
                raw.append(dict(query_id=q['id'],split=q['split'],method=method,titles=titles,
                    ranking=[dict(id=x['course']['id'],code=x['course']['code'],score=x['score']) for x in ranked],
                    **metrics(ids,q['judgments']),latencies_ms=durations,warm_ms=statistics.mean(durations)))
            for split in ['dev','test']:
                rows=[x for x in raw if x['method']==method and x['titles']==titles and x['split']==split]
                summaries.append(dict(split=split,method=method,titles=titles,n=len(rows),
                    **{m:statistics.mean(x[m] for x in rows) for m in ['precision','recall','ndcg','warm_ms']}))
    # Cold process is distinct from warm query timing; weights are local, embeddings cached.
    for method in sorted({x['method'] for x in raw}):
        proc=subprocess.run([sys.executable,'-m','src.cold_benchmark',method],cwd=ROOT,capture_output=True,text=True)
        if proc.returncode==0: cold[method]=json.loads(proc.stdout.strip().splitlines()[-1])
        else: errors.append('Cold benchmark '+method+': '+proc.stderr[-500:])
    api=dict(status='Not run: API key or ENABLE_API_EXPLANATIONS=1 not supplied.',rubric='1: correct IDs; 1: bounded verbatim catalog quote; 1: relevance to query (AI review only). Fixed temperature=0 and model across all prompts.',prompts=PROMPTS,outcomes=[])
    if os.getenv('OPENAI_API_KEY') and os.getenv('ENABLE_API_EXPLANATIONS')=='1':
        courses={c['id']:c for c in r.courses}
        for design in range(3):
            for q in judgments['queries'][:3]:
                c=courses[q['judgments'][0]['course_id']]
                result=explain(c,q['query'],True,design)
                api['outcomes'].append(dict(design=design,query_id=q['id'],course_id=c['id'],result=result,
                    validated_id_and_quote_points=2 if result['api_status']=='success' else 0,relevance_review='Pending human review'))
        api['status']='Executed 3 designs × 3 development examples; raw responses below. Relevance review pending.'
    result=dict(timestamp=datetime.now(timezone.utc).isoformat(),seed=0,model=MODEL_ID,
        config=dict(rrf_k=60,equal_weights=True,tfidf='unigram+bigram, English stopwords, sublinear TF',term_bonus='off for all experiments',tuning='No metric-driven parameter tuning',repetitions=3),
        environment=dict(python=sys.version,platform=platform.platform()),summary=summaries,cold_seconds=cold,raw=raw,errors=errors,api_experiment=api,
        disclosure='AI-authored, unvalidated labels. 4 development and 6 held-out queries, including one ambiguous and one unsupported test. Unjudged courses score zero; relevant pool is incomplete. Empty-label unsupported query is assigned zero on all metrics and reported separately in raw output. These are retrieval results, not degree-audit or student-outcome evidence.')
    (out/'results.json').write_text(json.dumps(result,indent=2))
    with (out/'summary.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(summaries[0]));w.writeheader();w.writerows(summaries)
    (out/'environment.txt').write_text(subprocess.check_output([sys.executable,'-m','pip','freeze'],text=True))
    print(json.dumps(summaries,indent=2))

if __name__=='__main__':run()

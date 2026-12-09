"""One post-selection evaluation of the frozen model and baselines. AI-generated."""
import hashlib
import json
import statistics
import time
from pathlib import Path
from datetime import datetime,timezone
from src.ingest import ROOT
from src.retrieval import Retriever
from src.reranker import NeuralReranker
from src.evaluate import metrics

def main(run_dir=None,model_dir=None):
    folder=ROOT/'data/reranker'
    run_folder=Path(run_dir) if run_dir else folder/'experiments'
    resultfile=run_folder/'results.json'
    if resultfile.exists():raise SystemExit('Held-out evaluation already exists. Do not overwrite it or tune against this test set.')
    selection=json.loads((run_folder/'selection.json').read_text())
    manifest=json.loads((folder/'manifest.json').read_text())
    r=Retriever();net=NeuralReranker(r.pool,path=Path(model_dir)) if model_dir else NeuralReranker(r.pool)
    raw=[];summaries=[]
    for split in ['validation','test']:
        file=folder/f'{split}.json'
        assert hashlib.sha256(file.read_bytes()).hexdigest()==manifest['hashes'][file.name]
        queries=json.loads(file.read_text())['queries']
        for method in ['lexical','semantic','hybrid','neural']:
            for q in queries:
                call=lambda: net.rank(r,q['query'],q['completed']) if method=='neural' else r.rank(q['query'],q['completed'],method)
                call();durations=[]
                for _ in range(3):
                    start=time.perf_counter();ranked=call();durations.append((time.perf_counter()-start)*1000)
                ids=[x['course']['id'] for x in ranked]
                assert all(x['course']['code'] not in q['completed'] for x in ranked)
                raw.append(dict(split=split,query_id=q['id'],family=q['family'],method=method,
                    **metrics(ids,q['judgments']),warm_ms=statistics.mean(durations),latencies_ms=durations,
                    ranking=[dict(id=x['course']['id'],code=x['course']['code'],score=x['score']) for x in ranked]))
            subset=[x for x in raw if x['split']==split and x['method']==method]
            summaries.append(dict(split=split,method=method,n=len(subset),
                **{m:statistics.mean(x[m] for x in subset) for m in ['precision','recall','ndcg','warm_ms']}))
    result=dict(timestamp=datetime.now(timezone.utc).isoformat(),summary=summaries,raw=raw,selection=selection,
        test_protocol='First v2 test evaluation after checkpoint selection; no post-test tuning permitted.',
        disclosure='48 AI-authored goals in 24 intent families: 28 train, 10 validation, 10 test. Family groups disjoint; 200/74/76 explicitly judged pairs. Human audit pending. Unjudged records score zero only for evaluation and are not training negatives. Labels are incomplete and non-expert; no student outcome claim.',
        legacy='v1 ten-query evaluation remains unchanged in data/evaluation/results.json.')
    resultfile.write_text(json.dumps(result,indent=2))
    print(json.dumps(summaries,indent=2))

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--run-dir');parser.add_argument('--model-dir')
    args=parser.parse_args();main(args.run_dir,args.model_dir)

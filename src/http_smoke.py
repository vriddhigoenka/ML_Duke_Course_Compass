"""Exercise actual local HTTP endpoints; saves observable responses. AI-generated."""
import json
import urllib.request
from src.ingest import ROOT

def main():
    base='http://127.0.0.1:8501'
    with urllib.request.urlopen(base+'/api/catalog') as r: catalog=json.load(r)
    with urllib.request.urlopen(base+'/health') as r: health=json.load(r)
    assert health['status']=='ok' and health['semantic']
    with urllib.request.urlopen(base) as r:
        assert r.status==200 and b'Duke Course Compass' in r.read()
    def post(path,data):
        req=urllib.request.Request(base+path,data=json.dumps(data).encode(),headers={'Content-Type':'application/json','Origin':base})
        with urllib.request.urlopen(req) as r: return json.load(r)
    profile=dict(major='CS',year=2026,goal='operating systems memory processes',completed=['COMPSCI 201','COMPSCI 250D'],method='hybrid')
    first=post('/api/recommend',profile)
    assert len(first['results'])==5
    ids={c['id'] for c in catalog['courses']}
    assert all(r['course']['id'] in ids for r in first['results'])
    assert all(r['course']['code'] not in profile['completed'] for r in first['results'])
    top=first['results'][0]['course']
    assert top['code'] in ['COMPSCI 310','ECE 353']
    second=post('/api/recommend',{**profile,'completed':profile['completed']+[top['code']]})
    assert top['code'] not in [r['course']['code'] for r in second['results']]
    compared=post('/api/inspect',{**profile,'ids':[r['course']['id'] for r in first['results'][:2]]})
    assert len(compared)==2 and all(x['prerequisite']['status']=='Appears satisfied' for x in compared)
    unsupported=post('/api/recommend',{**profile,'year':2024})
    assert not any(r['requirements'] for r in unsupported['results'])
    neural=post('/api/recommend',{**profile,'method':'neural'})
    assert neural['method']=='neural' and len(neural['results'])==5
    assert all(x['course']['code'] not in profile['completed'] for x in neural['results'])
    assert all(x['course']['id'] in ids for x in neural['results'])
    result=dict(status='passed',catalog_count=len(catalog['courses']),semantic=catalog['semantic'],
        first=first,after_completion=second,comparison=compared,older_cohort=unsupported,neural=neural,health=health,
        scope='Actual HTTP health, catalog, HTML, hybrid/neural recommendation, completed exclusion, comparison and cohort gates. Browser rendering/localStorage not verified by this script.')
    (ROOT/'data/evaluation/http_smoke.json').write_text(json.dumps(result,indent=2))
    print('HTTP smoke passed: real records, hybrid retrieval, exclusions, comparison, cohort gating.')

if __name__=='__main__':main()

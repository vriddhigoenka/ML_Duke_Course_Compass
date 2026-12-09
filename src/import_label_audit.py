"""Import an actual student audit without changing frozen training/test labels. AI-generated."""
import argparse
import json
import hashlib
from pathlib import Path
from src.ingest import ROOT

def main():
    parser=argparse.ArgumentParser();parser.add_argument('path');args=parser.parse_args()
    path=Path(args.path)
    audit=json.loads(path.read_text())
    if audit.get('schema')!='duke-label-audit-v1' or not audit.get('reviewer','').strip():raise ValueError('Invalid audit schema/reviewer')
    packet=json.loads((ROOT/'data/reranker/review_packet.json').read_text())
    expected={x['id']:x for x in packet['items']}
    if {x['id'] for x in audit['items']}!=set(expected):raise ValueError('Audit item IDs do not match the prepared packet')
    graded=[];unsure=0
    for row in audit['items']:
        original=expected[row['id']]
        if row['original_grade']!=original['grade']:raise ValueError('Original AI grade mismatch')
        if row['reviewed_grade'] in [None,'','unsure']:
            unsure+=1;continue
        grade=int(row['reviewed_grade'])
        if grade not in range(4):raise ValueError('Grade outside 0–3')
        graded.append(dict(**row,reviewed_grade_numeric=grade,agreement=grade==original['grade'],source=original['source']))
    result=dict(source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),reviewer=audit['reviewer'],timestamp=audit['timestamp'],
        summary=dict(graded=len(graded),agreements=sum(x['agreement'] for x in graded),uncertain_or_unreviewed=unsure),
        scope='Actual student/non-expert audit of selected train/validation pairs only. Frozen labels and experiment outputs unchanged.',items=graded)
    dest=ROOT/'data/reranker/human_audit.json'
    if dest.exists():raise ValueError('Audit already imported; preserve it and version subsequent reviews separately.')
    dest.write_text(json.dumps(result,indent=2));print(json.dumps(result['summary']))

if __name__=='__main__':main()

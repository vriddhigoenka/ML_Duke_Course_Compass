"""Small manually curated source-backed subset; no inferred suffix equivalence. AI authored."""
import json
from pathlib import Path
from src.ingest import ROOT

def build():
    courses = json.loads((ROOT/'data/processed/courses.json').read_text())
    chunks = {c['id']: c for c in json.loads((ROOT/'data/processed/document_chunks.json').read_text())}
    bycode = {c['code']: c for c in courses}
    prereqs = {}
    def add(code, tree, note=''):
        c = bycode[code]
        prereqs[code] = dict(tree=tree, source=c['source'], note=note)
    # Only unambiguous mandatory conditions, copied from actual catalog records.
    add('COMPSCI 201', {'any':['COMPSCI 101','COMPSCI 102','COMPSCI 116','EGR 103L',{'unknown':'or equivalent (approval unverified)'}]}, 'Catalog lists 101/102 without L; 101L/102L are not automatically substituted.')
    for code in ['COMPSCI 250D', 'ECE 250D']:
        add(code, 'COMPSCI 201')
    for code in ['COMPSCI 310', 'ECE 353']:
        add(code, {'all':['COMPSCI 201',{'any':['COMPSCI 210D','COMPSCI 250D','ECE 250D']}]})
    add('COMPSCI 316', {'all':['COMPSCI 201',{'any':['COMPSCI 210D','COMPSCI 250D']}]})
    add('COMPSCI 330', {'all':['COMPSCI 201',{'any':['COMPSCI 230','COMPSCI 231','COMPSCI 232']}]}, '231D is not silently treated as 231.')
    add('COMPSCI 371', 'COMPSCI 201', 'Recommended math/statistics preparation is additional guidance, not a mandatory gate; read the excerpt.')
    for code in ['COMPSCI 356','ECE 356']:
        add(code, {'any':['ECE 250D','COMPSCI 210D','COMPSCI 250D']})
    add('ECE 351', {'any':['COMPSCI 210D','COMPSCI 250D','ECE 250D']})
    add('ECE 270DL', {'all':['PHYSICS 152L',{'any':['MATH 212','MATH 219','MATH 222']},'ECE 110L']})
    add('ECE 480', {'all':[{'any':['MATH 216','MATH 218','MATH 221']},
        {'any':['STA 130L','STA 240L','MATH 230','MATH 340','ECE 380','ECE 555','EGR 238L']},
        {'any':['EGR 103L','COMPSCI 101L','COMPSCI 201']}]})
    req=[]
    def requirement(id, program, title, codes, sourceid, lo, hi, excerpt):
        s=chunks[sourceid]
        assert excerpt in s['text'], (sourceid, excerpt)
        req.append(dict(id=id,program=program,title=title,courses=codes,min_year=lo,max_year=hi,
            source=dict(id=sourceid,filename=s['filename'],page=s['page'],excerpt=excerpt,url=s['url'],cohort=s['cohort'])))
    requirement('cs-core','CS','CS core: selected explicit courses',['COMPSCI 201','COMPSCI 230','COMPSCI 210D','COMPSCI 250D','COMPSCI 330'], 'cs-p1',2026,2026,
        '1. COMPSCI 201\n2. COMPSCI 230 OR COMPSCI 231D OR COMPSCI 232 substitutions (ONLY apply to students who matriculated BEFORE Fall 2027)\n3. COMPSCI 210D OR COMPSCI 250D')
    requirement('cs-systems','CS','CS systems option',['COMPSCI '+n for n in ['310','510','316','516','345','350L','550','351','581','356','514','512']], 'cs-p2',2026,2026,
        'Systems Course (1 unit) - one of the following:\nCOMPSCI 310 OR COMPSCI 510\nCOMPSCI 316 OR COMPSCI 516\nCOMPSCI 345\nCOMPSCI 350L OR COMPSCI 550\nCOMPSCI 351 OR COMPSCI 581\nCOMPSCI 356 OR COMPSCI 514\nCOMPSCI 512')
    requirement('cs-ai','CS','CS AI option (exact listed IDs only)',['COMPSCI '+n for n in ['370','570','371','671','372','526','527','575']], 'cs-p2',2026,2026,
        'Artiﬁcial Intelligence Course (1 unit) - one of the following:\nCOMPSCI 370 OR COMPSCI 570\nCOMPSCI 371 OR COMPSCI 671\nCOMPSCI 372\nCOMPSCI 526\nCOMPSCI 527\nCOMPSCI 575')
    requirement('ece-core','ECE','ECE required core',['ECE '+n for n in ['110L','230L','250D','270DL','280L']], 'ece-p10',2021,2024,
        'The following five core courses are required for all ECE majors: ECE 110L, ECE 230L, ECE \n250D, ECE 270DL, ECE 280L.')
    requirement('ece-cs201','ECE','ECE programming: COMPSCI 201',['COMPSCI 201'], 'ece-p10',2021,2024,
        'All ECE students must take EGR 103L (if they matriculated prior to Fall 2024) or EGR 105L (if \nthey matriculated Fall 2024 or later) and Computer Science 201.')
    (ROOT/'data/processed/rules.json').write_text(json.dumps(dict(prerequisites=prereqs,requirements=req),indent=2))
    print(f'{len(prereqs)} prerequisite rules, {len(req)} requirement mappings')

if __name__ == '__main__': build()

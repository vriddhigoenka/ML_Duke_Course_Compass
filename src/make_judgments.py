"""Freeze AI-authored query splits and catalog-grounded judgments before retrieval runs.

These are NOT independent expert labels. Human review is a remaining submission task.
"""
import json
from src.ingest import ROOT

SPECS=[
 ('dev-ai','dev','I want to learn supervised machine learning and build predictive models.',[],
  [('COMPSCI 371',3),('COMPSCI 372',3),('ECE 386',3),('ECE 480',2),('COMPSCI 216',2)],'Supervised learning and prediction are direct goals; probability and data preparation are supporting skills.'),
 ('dev-security','dev','I want to understand cryptography, authentication, and vulnerabilities in secure computer systems.',['COMPSCI 201'],
  [('COMPSCI 351',3),('COMPSCI 354',2),('COMPSCI 356',2),('ECE 356',2),('COMPSCI 255',1)],'Security is direct; blockchains and network protocols support security; policy is tangential to technical mechanisms.'),
 ('dev-robotics','dev','I want to build robots with sensors, feedback control and automation.',[],
  [('ECE 383L',3),('ECE 382L',3),('ECE 449',2),('ECE 110L',2),('ECE 489',2)],'Robotics/control are direct; sensors and introductory robot design are supporting. ECE 489 is relevant in content but dormant in the handbook.'),
 ('dev-product','dev','I want to design reliable software with testing, code reviews, and a team project.',[],
  [('ECE 351',3),('COMPSCI 307D',3),('COMPSCI 308',3),('ECE 458',3),('COMPSCI 408',2)],'Catalog software design, testing and team projects support the goal.'),
 ('test-systems','test','I want to understand how an operating system schedules processes and manages memory.',['COMPSCI 201','COMPSCI 250D'],
  [('COMPSCI 310',3),('ECE 353',3),('COMPSCI 210D',2)],'Operating systems are direct; introductory systems provides background.'),
 ('test-data','test','I want to build applications using relational databases, SQL, indexes, and query optimization.',['COMPSCI 201'],
  [('COMPSCI 316',3),('COMPSCI 316D',3),('COMPSCI 216',2)],'Database courses are direct; data processing is supporting.'),
 ('test-language','test','I want computers to interpret human language and build conversational text applications.',[],
  [('COMPSCI 375',3),('COMPSCI 376',3),('COMPSCI 378A',3),('COMPSCI 178A',2)],'Human language and conversational AI align directly; introductory chatbot work supports the goal.'),
 ('test-hardware','test','I want to design digital logic and implement circuits on programmable hardware.',[],
  [('ECE 350L',3),('COMPSCI 350L',3),('ECE 250D',2),('COMPSCI 250D',2),('ECE 459',2)],'Digital system design is direct; architecture and embedded implementation are supporting.'),
 ('test-ambiguous','test','I like building things with computers but am not sure whether hardware or software fits me.',[],
  [('ECE 110L',2),('ECE 250D',2),('COMPSCI 250D',2),('ECE 351',2),('COMPSCI 307D',2)],'Ambiguous exploratory request: both introductory hardware and software design are defensible; many omitted courses may also fit.'),
 ('test-unsupported','test','Guarantee me an easy A and a paid internship next semester with no homework.',[],
  [],'Unsupported request: the supplied sources contain no grade difficulty, employment guarantees, or homework workload evidence.')
]

def main():
    courses=json.loads((ROOT/'data/processed/courses.json').read_text())
    bycode={c['code']:c for c in courses if c['candidate']}
    queries=[]
    for id,split,query,completed,labels,rationale in SPECS:
        judgments=[]
        for code,grade in labels:
            c=bycode[code]
            judgments.append(dict(course_id=c['id'],code=code,grade=grade,
                rationale=rationale,source=c['source']))
        queries.append(dict(id=id,split=split,query=query,completed=completed,judgments=judgments,note=rationale))
    out=ROOT/'data/evaluation';out.mkdir(exist_ok=True)
    (out/'judgments.json').write_text(json.dumps(dict(author='AI agent; no independent human validation',
        protocol='4 development / 6 held-out test queries fixed before first evaluation. No parameter tuning on test. Grades: 3 direct, 2 supporting, 1 tangential. Unjudged records treated as zero only for scoring; relevance pool incomplete.',queries=queries),indent=2))

if __name__=='__main__': main()

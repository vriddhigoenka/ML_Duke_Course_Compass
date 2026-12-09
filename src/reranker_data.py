"""Freeze a new grouped supervised dataset before fitting. AI-authored judgments.

Labels describe catalog-content relevance, NOT eligibility/availability. Paraphrases
share a family and cannot cross partitions. Unjudged courses are never training negatives.
"""
import hashlib
import json
import random
from pathlib import Path
from src.ingest import ROOT

SEED=20261204
# (family, two new goal wordings, direct courses, supporting courses, explicit negatives)
FAMILIES=[
 ('algorithms',['How can I reason about the running time of graph algorithms and choose efficient solutions?','I need techniques for dynamic programming and deciding which computational problems are hard.'],['COMPSCI 330','COMPSCI 333'],['COMPSCI 201','COMPSCI 335'],['ECE 340L','ECE 431','COMPSCI 226']),
 ('databases',['I would like to design schemas and make database transactions reliable when many users write at once.','Teach me how database indexes and query planners make stored information fast to access.'],['COMPSCI 316','COMPSCI 316D'],['COMPSCI 216'],['ECE 270DL','COMPSCI 344','ECE 311D']),
 ('operating-systems',['How do computers isolate programs, coordinate threads, and avoid deadlock?','I want to learn about virtual memory, filesystems, and the services underneath application programs.'],['COMPSCI 310','ECE 353'],['COMPSCI 210D','COMPSCI 250D','ECE 250D'],['ECE 340L','COMPSCI 226','ECE 431']),
 ('networks',['How do routing protocols and transport protocols move messages across the Internet?','I want to program networked applications and understand sockets, DNS, and TCP.'],['COMPSCI 356','ECE 356'],['COMPSCI 310','ECE 353'],['ECE 311D','COMPSCI 260','ECE 341L']),
 ('security',['I want practical foundations for authentication, encryption, and preventing software attacks.','Which classes explain how to protect private information against attackers in distributed computing?'],['COMPSCI 351'],['COMPSCI 354','COMPSCI 255','COMPSCI 356','ECE 356'],['ECE 311D','ECE 431','COMPSCI 344']),
 ('software',['I want to learn reusable design patterns and improve software through testing and code review.','How can a development team maintain a large codebase while delivering a reliable product to a client?'],['ECE 351','COMPSCI 307D','COMPSCI 308','ECE 458'],['COMPSCI 408'],['ECE 340L','ECE 311D','COMPSCI 260']),
 ('machine-learning',['How do I train predictive models from labeled examples and evaluate whether they generalize?','I want a practical introduction to neural models for vision, language, and generative applications.'],['COMPSCI 371','COMPSCI 372','ECE 386'],['COMPSCI 474','ECE 480','COMPSCI 270L'],['ECE 431','ECE 341L','COMPSCI 255']),
 ('language',['How can software analyze linguistic structure and extract meaning from written sentences?','I want to implement text-based conversational assistants and study computational models of language.'],['COMPSCI 375','COMPSCI 376','COMPSCI 378A'],['COMPSCI 178A','COMPSCI 372'],['ECE 431','ECE 340L','ECE 350L']),
 ('robotics',['I want to combine mechanical motion, sensing, and computation in an autonomous robot.','How do robot mechanisms and automation systems turn sensor readings into actions?'],['ECE 383L'],['ECE 382L','ECE 110L','ECE 449','ECE 489'],['COMPSCI 255','ECE 311D','COMPSCI 316']),
 ('feedback-control',['How can feedback keep a moving physical system stable when its environment changes?','I want to model a dynamic system and design a controller that makes its response predictable.'],['ECE 382L'],['ECE 280L','ECE 383L'],['COMPSCI 255','COMPSCI 316','ECE 341L']),
 ('circuits',['I want to understand transistor circuits and how electronic components amplify or switch signals.','Which courses teach analysis and laboratory construction of microelectronic circuits?'],['ECE 331L','ECE 230L'],['ECE 110L','ECE 330L'],['COMPSCI 255','COMPSCI 376','COMPSCI 226']),
 ('semiconductors',['I want to understand semiconductor materials and the device physics behind modern electronics.','How are electronic devices fabricated and how do material properties affect their operation?'],['ECE 330L','ECE 230L'],['ECE 332','ECE 341L'],['COMPSCI 255','COMPSCI 376','COMPSCI 316']),
 ('optics',['I want to study light propagation and build an understanding of optical and photonic systems.','How do optical components work and what physical principles enable photonics?'],['ECE 340L'],['ECE 270DL','ECE 370D','ECE 341L'],['COMPSCI 316','COMPSCI 307D','COMPSCI 255']),
 ('quantum',['I want an engineering introduction to using quantum behavior for new technologies.','How can quantum states be manipulated in computing and other engineered systems?'],['ECE 420'],['ECE 332','ECE 270DL'],['COMPSCI 226','COMPSCI 316','ECE 351']),
 ('signal-processing',['How do I filter sampled measurements and understand their frequency-domain behavior?','I want to analyze digital audio and learn methods for transforming noisy sampled signals.'],['ECE 381','ECE 485'],['ECE 280L','ECE 380','ECE 384LA'],['COMPSCI 255','COMPSCI 307D','COMPSCI 260']),
 ('communications',['I want to study digital modulation and the reliable transmission of information over noisy channels.','How do communication systems encode and recover data in the presence of noise?'],['ECE 483'],['ECE 380','ECE 280L','COMPSCI 356','ECE 356'],['COMPSCI 226','ECE 341L','COMPSCI 260']),
 ('graphics',['I want to create rendered images using geometric models and computer graphics algorithms.','How can I implement the software pipeline used to render interactive three-dimensional scenes?'],['COMPSCI 344','COMPSCI 345'],['COMPSCI 364'],['ECE 431','ECE 380','COMPSCI 255']),
 ('games',['I want to create interactive video games that combine design, graphics, and programming.','Which courses would help me design and implement a playable computer game?'],['COMPSCI 364'],['COMPSCI 344','COMPSCI 345','COMPSCI 307D'],['ECE 311D','ECE 431','COMPSCI 260']),
 ('user-research',['I want to interview users, evaluate interfaces, and use evidence to guide product design.','How do human-centered researchers study peoples needs before building an interactive system?'],['COMPSCI 226','ECE 253'],['COMPSCI 408'],['ECE 311D','ECE 431','COMPSCI 335']),
 ('fintech',['I want to study mechanisms for digital currencies and the computational foundations of markets.','How do blockchains and algorithmic market mechanisms support financial technology?'],['COMPSCI 354','COMPSCI 323'],['COMPSCI 351','COMPSCI 330'],['ECE 311D','ECE 341L','ECE 340L']),
 ('data-workflows',['I want to clean messy datasets and build a reproducible pipeline from raw data to useful analysis.','How can I gather, organize, and analyze real datasets with computational tools?'],['COMPSCI 216'],['COMPSCI 116','COMPSCI 316','COMPSCI 316D','COMPSCI 474'],['ECE 431','ECE 311D','ECE 340L']),
 ('genomics',['I want to apply algorithms to DNA and understand computational problems in genome analysis.','How can computation answer biological questions using large genomic datasets?'],['COMPSCI 260'],['COMPSCI 201','COMPSCI 330'],['ECE 431','ECE 311D','COMPSCI 255']),
 ('computing-society',['I want to examine how computing systems affect inequality, privacy, and public policy.','Which courses investigate social consequences and ethical choices in the design of digital technology?'],['COMPSCI 240','COMPSCI 255','COMPSCI 342'],['COMPSCI 110','COMPSCI 172CN','COMPSCI 265S'],['ECE 431','ECE 311D','ECE 330L']),
 ('proofs',['I want to learn rigorous reasoning with logic, mathematical proofs, and discrete structures.','How do formal proofs and discrete mathematics provide foundations for computer science?'],['COMPSCI 230','COMPSCI 231D','COMPSCI 232'],['COMPSCI 288','COMPSCI 487'],['ECE 431','ECE 341L','COMPSCI 226']),
]

def main():
    out=ROOT/'data/reranker';out.mkdir(parents=True,exist_ok=True)
    if (out/'manifest.json').exists():
        raise SystemExit('Dataset already frozen. Preserve this version; create a new directory for revisions.')
    catalog=json.loads((ROOT/'data/processed/courses.json').read_text())
    bycode={c['code']:c for c in catalog if c['candidate']}
    order=[f[0] for f in FAMILIES];random.Random(SEED).shuffle(order)
    assignment={name:('train' if i<14 else 'validation' if i<19 else 'test') for i,name in enumerate(order)}
    splits={s:[] for s in ['train','validation','test']}
    for family,queries,direct,support,negatives in FAMILIES:
        assert len(set(direct+support+negatives))==len(direct+support+negatives),family
        judgments=[]
        for codes,grade in [(direct,3),(support,2),(negatives,0)]:
            for code in codes:
                c=bycode[code]
                judgments.append(dict(course_id=c['id'],code=code,grade=grade,
                    rationale=f'AI-authored {"direct" if grade==3 else "supporting" if grade==2 else "explicit negative"} content judgment for {family}; inspect the attached complete description.',
                    source=c['source']))
        for i,query in enumerate(queries,1):
            splits[assignment[family]].append(dict(id=f'v2-{family}-{i}',family=family,query=query,
                completed=[],judgments=judgments,split=assignment[family]))
    hashes={}
    for split,queries in splits.items():
        file=out/f'{split}.json'
        file.write_text(json.dumps(dict(author='AI-generated; human review pending',queries=queries),indent=2))
        hashes[file.name]=hashlib.sha256(file.read_bytes()).hexdigest()
    configs=[dict(id='small',hidden=[8,4],lr=.01,dropout=0.,weight_decay=0.),
             dict(id='medium',hidden=[16,8],lr=.003,dropout=.1,weight_decay=.001),
             dict(id='wide',hidden=[32,16],lr=.001,dropout=.2,weight_decay=.01)]
    (out/'experiment_plan.json').write_text(json.dumps(dict(seed=SEED,configs=configs,max_epochs=150,
        patience=25,batch_size=64,loss='BCEWithLogitsLoss; targets = catalog grade / 3',
        selection='Highest validation nDCG@5; ties use lower validation loss, then earlier epoch. Test opened only after selection.',
        protocol='Fit scalers only on explicitly judged training pairs. Do not use unjudged courses as training negatives. Same 131 candidates and completion exclusions for all ranked comparisons. No term bonus.',
        human_review='Review subset is audit only. Corrections create a separately versioned dataset/run, never silently overwrite this frozen experiment.'),indent=2))
    (out/'manifest.json').write_text(json.dumps(dict(seed=SEED,groups=assignment,hashes=hashes,
        counts={s:dict(queries=len(q),families=len({x['family'] for x in q}),pairs=sum(len(x['judgments']) for x in q)) for s,q in splits.items()},
        scope='48 AI-authored goals in 24 families; two related paraphrases per family. Fresh wording, NOT independent expert truth. Legacy v1 results preserved. Human audit pending.'),indent=2))
    # 24 judgments for an optional human audit, train/validation only. No test labels exposed here.
    selected=(splits['train'][::4][:5]+splits['validation'][::4][:3])
    audit=[]
    for q in selected:
        for grade in [3,2,0]:
            j=next(x for x in q['judgments'] if x['grade']==grade)
            audit.append(dict(id=q['id']+'|'+j['course_id'],query_id=q['id'],family=q['family'],split=q['split'],
                query=q['query'],**j,title=bycode[j['code']]['title']))
    (out/'review_packet.json').write_text(json.dumps(dict(instructions='Review content relevance only: 3 direct, 2 supporting, 1 tangential, 0 unrelated. Availability/prerequisites are separate. Skip if uncertain. Original suggestions are AI-generated. This is an audit, not a retrospective test-tuning step.',items=audit),indent=2))
    print(json.dumps(json.loads((out/'manifest.json').read_text())['counts'],indent=2))

if __name__=='__main__':main()

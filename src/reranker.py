"""Six-signal neural relevance scorer with train-only scaling. AI-generated.

MiniLM remains frozen. This is a separate supervised network, not encoder fine-tuning.
Runtime uses a validated NumPy export of the trained PyTorch weights.
"""
import hashlib
import json
import re
import numpy as np
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
from src.ingest import ROOT

FEATURE_NAMES=['semantic_cosine','tfidf_cosine','title_goal_coverage','description_goal_coverage',
               'lexical_rank_percentile','semantic_rank_percentile']
MODEL_DIR=ROOT/'models/reranker'

def feature_matrix(features):
    """The fitted scaler and network require finite rows in the saved feature order."""
    x=np.asarray(features,dtype=np.float32)
    if x.ndim!=2 or x.shape[1]!=len(FEATURE_NAMES):
        raise ValueError('Expected a matrix with six relevance features per row.')
    if not np.isfinite(x).all():
        raise ValueError('Relevance features must be finite; missing values need explicit handling.')
    return x

def words(text):
    return set(re.findall(r'[a-z]{2,}',text.lower()))-ENGLISH_STOP_WORDS

def fingerprint(courses):
    payload=[(c['id'],c['title'],c['description']) for c in courses]
    return hashlib.sha256(json.dumps(payload).encode()).hexdigest()

def signals(retriever,query,completed=()):
    if retriever.model is None:raise ValueError('The neural scorer requires the local semantic encoder.')
    if not retriever.titles:raise ValueError('The trained six-signal pipeline requires title-inclusive indexing.')
    completed=set(completed)
    allowed=[i for i,c in enumerate(retriever.pool) if c['code'] not in completed]
    lex=(retriever.lex @ retriever.vectorizer.transform([query]).T).toarray().ravel()
    q=retriever.model.encode([query],normalize_embeddings=True,show_progress_bar=False)[0]
    sem=retriever.embeddings@q
    lr=sorted(allowed,key=lambda i:(-float(lex[i]),retriever.pool[i]['id']))
    sr=sorted(allowed,key=lambda i:(-float(sem[i]),retriever.pool[i]['id']))
    denom=max(1,len(allowed)-1)
    lpos={i:1-rank/denom for rank,i in enumerate(lr)}
    spos={i:1-rank/denom for rank,i in enumerate(sr)}
    qw=words(query);n=max(1,len(qw))
    features=np.array([[float(sem[i]),float(lex[i]),len(qw&words(retriever.pool[i]['title']))/n,
        len(qw&words(retriever.pool[i]['description']))/n,lpos[i],spos[i]] for i in allowed],dtype=np.float32).reshape(-1,6)
    return allowed,features,lex,sem

class NeuralReranker:
    def __init__(self,courses,path=MODEL_DIR):
        from src.retrieval import MODEL_ID,MODEL_REVISION
        self.metadata=json.loads((path/'metadata.json').read_text())
        if self.metadata.get('feature_names')!=FEATURE_NAMES:
            raise ValueError('Reranker feature order mismatch; use the matching training pipeline.')
        if self.metadata.get('encoder')!=MODEL_ID or self.metadata.get('encoder_revision')!=MODEL_REVISION:
            raise ValueError('Reranker encoder mismatch; use the pretrained encoder used for training.')
        if self.metadata['corpus_sha256']!=fingerprint(courses):
            raise ValueError('Reranker corpus mismatch; retrain against the current candidate texts.')
        raw=(path/'weights.npz').read_bytes()
        if hashlib.sha256(raw).hexdigest()!=self.metadata['weights_sha256']:
            raise ValueError('Reranker weight checksum mismatch.')
        with np.load(path/'weights.npz',allow_pickle=False) as archive:
            self.mean=archive['mean'];self.scale=archive['scale']
            self.layers=[(archive[f'w{i}'],archive[f'b{i}']) for i in range(len(self.metadata['hidden'])+1)]
        size=len(FEATURE_NAMES)
        if self.mean.shape!=(size,) or self.scale.shape!=(size,) or not np.isfinite(self.mean).all() or not np.isfinite(self.scale).all() or np.any(self.scale<=0):
            raise ValueError('Invalid saved feature scaler; expected finite means and positive scales.')
        for width,(weight,bias) in zip([*self.metadata['hidden'],1],self.layers):
            if weight.shape!=(width,size) or bias.shape!=(width,) or not np.isfinite(weight).all() or not np.isfinite(bias).all():
                raise ValueError('Invalid saved network dimensions or non-finite parameters.')
            size=width

    def score(self,features):
        x=(feature_matrix(features)-self.mean)/self.scale
        for i,(weight,bias) in enumerate(self.layers):
            x=x@weight.T+bias
            if i<len(self.layers)-1:x=np.maximum(x,0)
        if not np.isfinite(x).all():raise ValueError('Non-finite network output; check feature magnitudes.')
        return x.ravel()

    def rank(self,retriever,query,completed=(),term='',k=5):
        if not query.strip():return []
        allowed,x,lex,sem=signals(retriever,query,completed)
        if not allowed:return []
        logits=self.score(x)
        # Sigmoid is a monotonic bounded relevance score, not a calibrated probability.
        scores=1/(1+np.exp(-np.clip(logits,-50,50)))
        for j,i in enumerate(allowed):
            if term and term.lower() in retriever.pool[i]['typical'].lower():scores[j]*=1.02
        order=sorted(range(len(allowed)),key=lambda j:(-float(scores[j]),retriever.pool[allowed[j]]['id']))[:k]
        return [dict(course=retriever.pool[allowed[j]],score=round(float(scores[j]),7),
                     lexical_score=round(float(lex[allowed[j]]),5),semantic_score=round(float(sem[allowed[j]]),5)) for j in order]

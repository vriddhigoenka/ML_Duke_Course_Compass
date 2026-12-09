"""Transparent TF-IDF, sentence embeddings, and RRF. AI-generated; see attribution."""
import hashlib
import json
import time
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from src.ingest import ROOT

MODEL_ID = 'sentence-transformers/all-MiniLM-L6-v2'
MODEL_REVISION = '1110a243fdf4706b3f48f1d95db1a4f5529b4d41'
MODEL_PATH = ROOT/'models/all-MiniLM-L6-v2'

class Retriever:
    def __init__(self, titles=True, semantic=True):
        start=time.perf_counter()
        self.titles=titles
        self.courses=json.loads((ROOT/'data/processed/courses.json').read_text())
        self.pool=[c for c in self.courses if c['candidate']]
        self.texts=[(c['title']+'. ' if titles else '')+c['description'] for c in self.pool]
        self.vectorizer=TfidfVectorizer(stop_words='english',ngram_range=(1,2),sublinear_tf=True)
        self.lex=self.vectorizer.fit_transform(self.texts)
        self.model=None
        self.semantic_error=None
        self.embeddings=None
        self.reranker=None
        self.reranker_error=None
        if semantic:
            try:
                if not (MODEL_PATH/'config.json').exists():
                    raise FileNotFoundError('Embedding model not set up. Run python -m src.setup_model; lexical-only mode is available.')
                from sentence_transformers import SentenceTransformer
                self.model=SentenceTransformer(str(MODEL_PATH),device='cpu',local_files_only=True)
                fingerprint=hashlib.sha256((json.dumps(self.texts)+MODEL_ID+MODEL_REVISION).encode()).hexdigest()[:20]
                cache=ROOT/f'models/embeddings-{fingerprint}.npz'
                if cache.exists():
                    self.embeddings=np.load(cache)['vectors']
                else:
                    self.embeddings=self.model.encode(self.texts,normalize_embeddings=True,show_progress_bar=False)
                    np.savez_compressed(cache,vectors=self.embeddings)
            except Exception as e:
                self.model=None
                self.semantic_error=f'{type(e).__name__}: {str(e)[:350]}'
        if self.model is not None and titles:
            try:
                from src.reranker import NeuralReranker,MODEL_DIR
                if (MODEL_DIR/'metadata.json').exists():self.reranker=NeuralReranker(self.pool)
            except Exception as e:self.reranker_error=f'{type(e).__name__}: {str(e)[:250]}'
        self.cold_seconds=time.perf_counter()-start

    def rank(self, query, completed=(), method='hybrid', term='', k=5):
        if method not in {'lexical','semantic','hybrid','neural'}:
            raise ValueError('Unknown retrieval method')
        if method!='lexical' and self.model is None:
            raise ValueError(self.semantic_error or 'Semantic retrieval disabled')
        if method=='neural':
            if self.reranker is None:raise ValueError(self.reranker_error or 'Trained reranker unavailable; run the documented training workflow.')
            return self.reranker.rank(self,query,completed,term,k)
        if not query.strip():
            return []
        allowed=[i for i,c in enumerate(self.pool) if c['code'] not in set(completed)]
        if not allowed:
            return []
        lexical=(self.lex @ self.vectorizer.transform([query]).T).toarray().ravel()
        lr=sorted(allowed,key=lambda i:(-float(lexical[i]),self.pool[i]['id']))
        if method!='lexical':
            q=self.model.encode([query],normalize_embeddings=True,show_progress_bar=False)[0]
            sem=self.embeddings @ q
            sr=sorted(allowed,key=lambda i:(-float(sem[i]),self.pool[i]['id']))
        if method=='hybrid':
            # Equal rank weight avoids arbitrary calibration of cosine score scales.
            scores={i:0.0 for i in allowed}
            for ranking in [lr,sr]:
                for rank,i in enumerate(ranking,1): scores[i]+=1/(60+rank)
        else:
            scores={i:float(lexical[i] if method=='lexical' else sem[i]) for i in allowed}
        # The documented typical term is only a <=2% ranking bonus, never a filter.
        for i in allowed:
            if term and term.lower() in self.pool[i]['typical'].lower(): scores[i]*=1.02
        ranked=sorted(allowed,key=lambda i:(-scores[i],self.pool[i]['id']))
        if method=='lexical': ranked=[i for i in ranked if lexical[i]>0]
        return [dict(course=self.pool[i],score=round(scores[i],7),
                     lexical_score=round(float(lexical[i]),5),
                     semantic_score=round(float(sem[i]),5) if method!='lexical' else None) for i in ranked[:k]]

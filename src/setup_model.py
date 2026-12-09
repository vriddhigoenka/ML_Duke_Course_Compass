"""Explicit one-time download; app inference never downloads. AI-generated."""
import os
os.environ.setdefault('HF_HOME',str(__import__('pathlib').Path(__file__).resolve().parents[1]/'models/hf-cache'))
from sentence_transformers import SentenceTransformer
from src.retrieval import MODEL_ID, MODEL_REVISION, MODEL_PATH, Retriever

if __name__=='__main__':
    model=SentenceTransformer(MODEL_ID,revision=MODEL_REVISION,device='cpu')
    model.save(str(MODEL_PATH))
    for titles in [True,False]:
        r=Retriever(titles=titles)
        if r.model is None: raise RuntimeError(r.semantic_error)
        print('Cached title inclusion:',titles,'courses:',len(r.pool))

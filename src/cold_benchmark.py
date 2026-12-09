"""Fresh process benchmark; timer starts before model/library imports. AI-generated."""
import sys
import time
start=time.perf_counter()
from src.retrieval import Retriever
method=sys.argv[1]
r=Retriever(semantic=method!='lexical')
r.rank('machine learning predictive models',method=method)
print(__import__('json').dumps({'method':method,'process_init_and_first_query_seconds':time.perf_counter()-start,'index_init_seconds':r.cold_seconds}))

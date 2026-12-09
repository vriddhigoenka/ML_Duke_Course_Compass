# Research connection and technical tradeoffs

Scope: these design tradeoffs were documented for the original retrieval prototype. Later neural experiments and the expanded app are described in training_results.md and rebuild/implementation_status.md.

Course discovery combines a real student information need with the NLP problem
of ranking short documents for natural-language queries. The project's metrics
measure content retrieval, not verified degree completion or student outcomes.

Two concrete research connections motivate the design:

1. **Reimers and Gurevych (2019), Sentence-BERT.** The paper develops sentence
   embeddings that can be compared using cosine similarity, making semantic search
   practical without jointly encoding every query-document pair. This project uses
   the Sentence Transformers ecosystem and a later MiniLM sentence encoder. It
   applies the separate-query/document embedding idea to Duke catalog discovery;
   it does not reproduce the paper's benchmark or train its architecture.
   [Primary source and paper](https://aclanthology.org/D19-1410/).
2. **Cormack, Clarke and Büttcher (2009), Reciprocal Rank Fusion.** The paper defines
   a reciprocal-rank score for combining retrieval lists, with k=60 in its
   experiments. This project implements the same form to combine TF-IDF and
   semantic rankings. Its local Duke evaluation does not reproduce the paper's
   findings: semantic retrieval beats hybrid on the small held-out test set.
   [Authors' paper](https://cormack.uwaterloo.ca/cormack/cormacksigir09-rrf.pdf).

## Decisions to explain in the technical walkthrough

- **Pretrained CPU encoder versus task-specific fine-tuning:** only ten labeled
  queries exist, authored by AI, so there is no credible training set or basis for
  claiming a fine-tuned relevance model. Reusing a small encoder keeps setup
  manageable and yielded measured warm semantic retrieval around 5.79 ms on the
  test run. This is a practical choice, not proof that fine-tuning would be worse.
- **Local encoder versus API-dependent core retrieval:** weights are about 90 MB,
  and the core app works after one setup without credentials or network calls.
  The optional API selects evidence only. No API retrieval benchmark was run, so
  this is a privacy/dependency/operating-cost tradeoff, not a measured API accuracy
  or speed comparison.
- **RRF versus directly summing raw similarities:** ranks avoid an unsupported
  assumption that TF-IDF and embedding cosine scales have comparable calibration.
  The method is transparent, but the saved test score shows that a lexical branch
  can hurt; fusion is not guaranteed to improve relevance.
- **Exact matrix scoring versus a vector database:** 131 × 384 floats is small.
  Exact scoring is easy to explain and cache. No ANN/database performance study
  was run or needed to establish the current implementation.
- **Independent deterministic evidence versus model-made academic claims:** catalog
  relevance can be useful even where a prerequisite is unknown. Exact rules and
  cohort gating prevent similarity scores from becoming ungrounded degree claims.

These are applied uses of published ideas, not claims of algorithmic novelty,
research reproduction, or superiority over an established public benchmark.

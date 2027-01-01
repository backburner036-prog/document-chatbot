# Upgrade path: embeddings + Neon pgvector (NOT wired in the MVP)

The MVP is lexical BM25 on purpose: free, offline, zero hallucination.
When a client outgrows it (synonyms, paraphrases, thousands of documents),
the upgrade keeps the same chunk/citation/refusal contract and swaps the
retriever:

1. Embed each chunk (client's embedding provider of choice).
2. Store chunks + vectors in Neon Postgres with pgvector.
3. Hybrid search: BM25/full-text + vector cosine, merged ranking.
4. Optional LLM rewrite grounded only in retrieved chunks, citations kept.
5. Re-run the same eval harness before shipping; refusal threshold re-tuned.

Example schema (sketch only, no live database is touched by this repo):

```sql
create extension if not exists vector;

create table rag_chunks (
  id          text primary key,
  source      text not null,
  section     text not null,
  body        text not null,
  embedding   vector(1536),
  created_at  timestamptz not null default now()
);

create index rag_chunks_embedding_idx
  on rag_chunks using hnsw (embedding vector_cosine_ops);

create index rag_chunks_fts_idx
  on rag_chunks using gin (to_tsvector('simple', section || ' ' || body));
```

Branching note: test document updates on a Neon branch, run eval against
the branch, then promote — the same workflow as the AKAS backend template.

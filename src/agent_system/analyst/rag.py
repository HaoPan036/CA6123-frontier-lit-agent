"""Retrieval-augmented generation helpers for the Analyst.

Thin wrapper on top of ``storage/vectors.py`` that builds the context string
fed into the Analyst's prompt: top-k similar past posts, de-duplicated by
source, with citation metadata preserved.

STEP 1 scaffold: populated by Member 3.
"""

# TODO (Analyst owner): retrieve_context(query, k) -> list[RetrievedChunk];
# build_rag_prompt(post, context_chunks) -> str.

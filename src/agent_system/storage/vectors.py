"""ChromaDB vector store layer.

Wraps a persistent Chroma client around a single collection
(``analyzed_posts_embeddings``). Embeddings use the Gemini embedding model
configured in ``Settings``.

STEP 1 scaffold: implementation lands in STEP 3.
"""

# TODO (STEP 3): implement add_analyzed_post(post), search_similar(query, k),
# rebuild_index(). Persistent client path comes from Settings.chroma_dir.

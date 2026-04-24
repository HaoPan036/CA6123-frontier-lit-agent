"""Analyst agent.

Reads ``RawPost`` records, produces ``AnalyzedPost`` with structured fields:
category, entities, claims (each claim with a citation span), and an
embedding-ready summary. Uses ``rag.py`` for retrieval-augmented context when
analyzing a single post against prior-art posts already in the index.

STEP 1 scaffold: class shell only. Logic authored by Member 3 starting
Week 1 Day 3.
"""

# TODO (STEP 7): class Analyst with analyze(post: RawPost) -> AnalyzedPost.

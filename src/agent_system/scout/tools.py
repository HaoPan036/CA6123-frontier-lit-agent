"""Fetch and parse tools used by Scout.

These are the concrete tool functions that the Scout agent calls via Google
ADK tool-calling: RSS fetch, HTML scrape, arXiv API query, Hugging Face papers
listing, etc. Each tool returns normalized ``RawPost`` dicts.

STEP 1 scaffold: populated later by Member 2.
"""

# TODO (Scout owner): implement fetch_rss, fetch_html, fetch_arxiv,
# fetch_hf_papers, each decorated with @traced for observability.

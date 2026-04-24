"""Source registry for Scout.

A declarative list of feeds the system knows about: lab blogs (Anthropic,
OpenAI, DeepMind, Google Research, Meta AI), Hugging Face, arXiv categories,
and whatever else we add later. Each entry declares its kind (rss, api, html)
so ``tools`` can pick the right fetcher.

STEP 1 scaffold: populated later by Member 2 as part of Scout implementation.
"""

# TODO (Scout owner): populate with concrete Source records (name, url, kind,
# category tags).

"""SQLite persistence layer.

Repository-pattern helpers over a single SQLite database: raw posts, analyzed
posts, syntheses, critic reports, user feedback, agent traces. Every function
here takes/returns a dataclass from ``schemas.py`` — no dicts leak out.

STEP 1 scaffold: implementation lands in STEP 3.
"""

# TODO (STEP 3): init schema (CREATE TABLE IF NOT EXISTS ...) and implement
# save_raw_post / get_raw_post / list_analyzed_posts / save_synthesis /
# save_critic_report / save_user_feedback / save_agent_trace. Path comes
# from Settings.sqlite_path.

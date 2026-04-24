"""Output templates for the four synthesis intents.

Each intent (digest, tracker, comparison, reading_plan) has a markdown
template that the Synthesizer fills in. Templates live here rather than in
``prompts/`` because they are post-LLM formatting, not prompt text.

STEP 1 scaffold: populated by Member 3.
"""

# TODO (Synthesizer owner): define render_digest, render_tracker,
# render_comparison, render_reading_plan — each takes a DraftSynthesis and
# returns a markdown string.

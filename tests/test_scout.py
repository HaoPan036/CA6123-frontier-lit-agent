"""Tests for the Scout agent.

STEP 1 scaffold: empty — filled in once Scout has methods to exercise.
"""

import pprint
from agent_system.scout.agent import ScoutAgent
from agent_system.shared_structures import UserProfile

def main():
    # initialize Scout Agent
    scout = ScoutAgent()

    user_goal = "I want to know what's new from OpenAI and DeepMind this week, and also find some recent papers on 'agentic rag' from arXiv."
    user_profile = UserProfile(
        user_id="test-user-123",
        interests=["agentic AI", "RAG", "LLM evaluation"]
    )

    found_posts = scout.run(goal=user_goal, user_profile=user_profile)

    pprint.pprint(found_posts)

if __name__ == "__main__":
    main()

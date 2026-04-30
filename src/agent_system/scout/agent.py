"""
Core implementation of the Scout Agent.
This Agent is responsible for creating a literature search plan based on a user's goal,
executing that plan, and returning the deduplicated results.
"""
import os
import json
import logging
from typing import List, Dict, Any, Callable

import google.generativeai as genai
from dotenv import load_dotenv

from agent_system.schemas import RawPost, UserProfile
from agent_system.scout import tools
from agent_system.scout.prompts import SCOUT_SYSTEM_PROMPT

load_dotenv(dotenv_path='.env.example')

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class ScoutAgent:
    """
    Scout Agent: Responsible for the "Perceive" step - finding and fetching relevant literature.
    """
    def __init__(self, model_name: str = "gemini-1.5-flash"):
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_API_KEY not found in environment variables.")
        genai.configure(api_key=api_key)
        
        self.model = genai.GenerativeModel(model_name)
        self.tools: Dict[str, Callable] = {
            "url_fetch": tools.url_fetch,
            "rss_fetch": tools.rss_fetch,
            "arxiv_search": tools.arxiv_search,
            "semanticscholar_search": tools.semanticscholar_search,
            "openalex_search": tools.openalex_search,
            "google_scholar_search": tools.google_scholar_search,
        }
        logging.info(f"ScoutAgent initialized with model '{model_name}' and tools: {list(self.tools.keys())}")

    def _generate_plan(self, goal: str, user_profile: UserProfile) -> List[Dict[str, Any]]:
        """
        Generates a tool-calling plan using the LLM.
        """
        prompt = f"{SCOUT_SYSTEM_PROMPT}\n\nUser Goal: \"{goal}\"\nUser Profile Interests: {user_profile.interests}"
        
        try:
            response = self.model.generate_content(prompt)
            # Clean and parse the JSON returned by the LLM
            plan_text = response.text.strip().replace("```json", "").replace("```", "")
            plan_data = json.loads(plan_text)
            logging.info(f"Generated plan: {plan_data}")
            return plan_data.get("plan", [])
        except (json.JSONDecodeError, AttributeError, ValueError) as e:
            logging.error(f"Failed to generate or parse a valid plan: {e}. Response was: {response.text}")
            return []

    def _execute_plan(self, plan: List[Dict[str, Any]]) -> List[RawPost]:
        """Executes each tool call in the plan."""
        all_posts = []
        for step in plan:
            tool_name = step.get("tool_name")
            params = step.get("parameters", {})
            
            if tool_name in self.tools:
                try:
                    logging.info(f"Executing tool: {tool_name} with params: {params}")
                    result = self.tools[tool_name](**params)
                    if isinstance(result, list):
                        all_posts.extend(result)
                    elif isinstance(result, RawPost):
                        all_posts.append(result)
                except Exception as e:
                    logging.error(f"Error executing tool {tool_name}: {e}")
            else:
                logging.warning(f"Tool '{tool_name}' not found.")
        return all_posts

    def run(self, goal: str, user_profile: UserProfile) -> List[RawPost]:
        """
        The main execution flow of the Scout Agent.
        1. Generate Plan
        2. Execute Plan
        3. Deduplicate
        4. Return Results
        """
        logging.info(f"ScoutAgent running for goal: '{goal}'")
        plan = self._generate_plan(goal, user_profile)
        
        if not plan:
            logging.warning("No plan generated. ScoutAgent will not proceed.")
            return []
            
        raw_posts = self._execute_plan(plan)

        # Deduplicate posts based on post_id, which is a stable hash
        unique_posts = list({post.post_id: post for post in raw_posts}.values())
        logging.info(f"ScoutAgent finished. Found {len(raw_posts)} posts, returning {len(unique_posts)} unique posts.")
        
        return unique_posts
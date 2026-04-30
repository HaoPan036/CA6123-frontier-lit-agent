"""
MCP (Machine-to-Machine Communication Protocol) server implementation.

We expose the Scout's toolset through a server.
Since Google ADK and its native MCP are not publicly available, we use FastAPI
to simulate this functionality, creating a RESTful API that allows other Agents
(or other clients) to call the Scout's tools over the network.

This demonstrates the core principle of decoupling functionalities into
independent services (microservices architecture).

How to run:
uvicorn agent_system.scout.mcp_server:app --reload
"""
from fastapi import FastAPI, HTTPException
from typing import List, Optional

from agent_system.scout import tools
from agent_system.shared_structures import RawPost

app = FastAPI(
    title="Scout Agent Tools MCP Server",
    description="Exposes Scout Agent's data fetching tools via a RESTful API.",
    version="1.0.0"
)

@app.get("/tools/url_fetch", response_model=Optional[RawPost])
def url_fetch_endpoint(url: str):
    try:
        return tools.url_fetch(url)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/tools/rss_fetch", response_model=List[RawPost])
def rss_fetch_endpoint(source_id: str):
    try:
        return tools.rss_fetch(source_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/tools/arxiv_search", response_model=List[RawPost])
def arxiv_search_endpoint(query: str, max_results: int = 5):
    try:
        return tools.arxiv_search(query, max_results=max_results)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/tools/semanticscholar_search", response_model=List[RawPost])
def semanticscholar_search_endpoint(query: str, max_results: int = 5):
    try:
        return tools.semanticscholar_search(query, max_results=max_results)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/tools/openalex_search", response_model=List[RawPost])
def openalex_search_endpoint(query: str, max_results: int = 5):
    try:
        return tools.openalex_search(query, max_results=max_results)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/tools/google_scholar_search", response_model=List[RawPost])
def google_scholar_search_endpoint(query: str, max_results: int = 5):
    try:
        return tools.google_scholar_search(query, max_results=max_results)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

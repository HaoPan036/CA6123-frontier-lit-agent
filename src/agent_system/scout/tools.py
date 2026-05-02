"""
Toolset for the Scout Agent.
Includes: RSS feed fetching, URL content extraction, PDF parsing, and API calls to multiple academic search engines.
"""
import os
import hashlib
import logging
from datetime import datetime, date
from typing import List, Dict, Optional

import arxiv
import feedparser
import requests
from scholarly import scholarly
from bs4 import BeautifulSoup
from markdownify import markdownify as md
from tenacity import retry, stop_after_attempt, wait_exponential
from pypdf import PdfReader
from io import BytesIO

from agent_system.schemas import RawPost

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# --- Configuration ---

SOURCE_REGISTRY = {
    # Note: Anthropic does not seem to provide a public RSS feed currently. These links point to the blog homepages, which can be handled by url_fetch but is less efficient.
    "transformer_circuits": "https://transformer-circuits.pub/rss.xml",
    "openai": "https://openai.com/blog/rss.xml",
    "deepmind": "https://deepmind.google/discover/blog/rss.xml",
    "google_research": "https://research.google/blog/rss/",
    "meta_ai": "https://ai.meta.com/blog/rss/",
    "hugging_face": "https://huggingface.co/blog/feed.xml",
    "microsoft_research": "https://www.microsoft.com/en-us/research/blog/feed/",
}


def _generate_post_id(source: str, url: str) -> str:
    """Generates a stable ID for an article."""
    return hashlib.sha256(f"{source}:{url}".encode()).hexdigest()


def _hash_content(content: str) -> str:
    """Generates a hash for the content, used for deduplication."""
    return hashlib.sha256(content.encode()).hexdigest()


def _reconstruct_abstract_from_inverted_index(inverted_index: Optional[Dict[str, List[int]]]) -> str:
    """Reconstructs the abstract text from OpenAlex's inverted index."""
    if not inverted_index:
        return ""
    try:
        # Create a list large enough to hold the longest index
        max_index = max(max(indices) for indices in inverted_index.values() if indices)
        abstract_list = [''] * (max_index + 1)

        # Fill the list with words
        for word, indices in inverted_index.items():
            for index in indices:
                abstract_list[index] = word

        # Filter out empty strings that might result from a sparse index
        return " ".join(filter(None, abstract_list))
    except (ValueError, TypeError):
        # If the index is empty or incorrectly formatted, return an empty string
        return ""


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
def _make_request(url: str, headers: Optional[Dict] = None, params: Optional[Dict] = None) -> requests.Response:
    """A network request with a retry mechanism."""
    headers = headers or {'User-Agent': 'FrontierAILabLiteratureAgent/1.0'}
    response = requests.get(url, headers=headers, timeout=20, params=params)
    response.raise_for_status()
    return response


def parse_pdf_from_url(url: str) -> str:
    """Downloads a PDF from a URL and extracts its text content."""
    logging.info(f"Parsing PDF from URL: {url}")
    try:
        response = _make_request(url)
        pdf_file = BytesIO(response.content)
        reader = PdfReader(pdf_file)
        text = "".join(page.extract_text() for page in reader.pages if page.extract_text())
        if not text:
            # Fallback to unstructured if pypdf fails (e.g., for scanned PDFs)
            # Note: 'unstructured' is a heavier dependency
            from unstructured.partition.pdf import partition_pdf
            elements = partition_pdf(file=pdf_file)
            text = "\n\n".join([str(el) for el in elements])
        return text
    except Exception as e:
        logging.error(f"Failed to parse PDF from {url}: {e}")
        return ""


def url_fetch(url: str) -> Optional[RawPost]:
    """
    Fetches the content of a given URL, converts it to Markdown, and wraps it in a RawPost object.
    If the URL is a PDF, it calls the PDF parser.
    """
    logging.info(f"Fetching URL: {url}")
    try:
        if url.lower().endswith('.pdf'):
            content = parse_pdf_from_url(url)
            content_type = "paper"
            # PDFs usually don't have explicit author/title metadata; it needs to be extracted from the content or rely on the calling context.
            title = os.path.basename(url)
            authors = []
        else:
            response = _make_request(url)
            soup = BeautifulSoup(response.content, 'html.parser')

            # Attempt to extract title and authors
            title = soup.title.string if soup.title else "No Title Found"
            # The logic for extracting authors needs to be customized for different websites; a generic pattern is used here.
            authors = [meta['content'] for meta in soup.find_all('meta', attrs={'name': 'author'})]

            # Remove irrelevant content like navigation, footers, etc.
            for selector in ['nav', 'footer', 'header', '.sidebar']:
                if tag := soup.select_one(selector):
                    tag.decompose()
            # Main content is usually within <article> or <main> tags
            main_content = soup.find('article') or soup.find('main') or soup.body
            content = md(str(main_content), heading_style="ATX")
            content_type = "blog"

        if not content:
            return None

        source_domain = url.split('/')[2]
        post_id = _generate_post_id(source_domain, url)

        return RawPost(
            post_id=post_id,
            source=source_domain,
            url=url,
            title=title,
            authors=authors,
            content=content,
            content_type=content_type,
            raw_html_hash=_hash_content(response.text if 'response' in locals() else content)
        )
    except Exception as e:
        logging.error(f"Failed to fetch or parse URL {url}: {e}")
        return None


def rss_fetch(source_id: str, since: Optional[date] = None) -> List[RawPost]:
    """Fetches articles from predefined RSS sources."""
    if source_id not in SOURCE_REGISTRY:
        logging.warning(f"Source ID '{source_id}' not found in registry.")
        return []

    url = SOURCE_REGISTRY[source_id]
    logging.info(f"Fetching RSS feed from {source_id} ({url})")
    feed = feedparser.parse(url)
    posts = []

    for entry in feed.entries:
        published_dt = datetime(*entry.published_parsed[:6]) if hasattr(entry, 'published_parsed') else datetime.now()
        if since and published_dt.date() < since:
            continue

        link = entry.link
        # Attempt to fetch cleaner content
        raw_post = url_fetch(link)
        if raw_post:
            raw_post.source = source_id
            raw_post.title = entry.title
            raw_post.published_at = published_dt.isoformat()
            raw_post.authors = [author['name'] for author in entry.authors] if hasattr(entry, 'authors') else []
            posts.append(raw_post)

    logging.info(f"Found {len(posts)} new posts from {source_id}.")
    return posts


def arxiv_search(query: str, categories: Optional[List[str]] = None, max_results: int = 10) -> List[RawPost]:
    """Searches arXiv.org using the arxiv library."""
    logging.info(f"Searching arXiv for query: '{query}' with max_results={max_results}")

    # Build the query: combine categories (if provided) with the main query
    if categories:
        cat_query = " OR ".join([f"cat:{cat}" for cat in categories])
        search_query = f"({query}) AND ({cat_query})"
    else:
        search_query = query

    search = arxiv.Search(
        query=search_query,
        max_results=max_results,
        sort_by=arxiv.SortCriterion.SubmittedDate
    )

    results = []
    for r in search.results():
        post_id = _generate_post_id('arxiv', r.entry_id)
        content = parse_pdf_from_url(r.pdf_url)
        if not content:
            content = r.summary  # Fallback to abstract

        post = RawPost(
            post_id=post_id,
            source='arxiv',
            url=r.entry_id,
            title=r.title,
            authors=[str(author) for author in r.authors],
            published_at=r.published.isoformat(),
            content=content,
            content_type='paper',
            raw_html_hash=_hash_content(content)  # Use content hash for PDFs
        )
        results.append(post)
    logging.info(f"Found {len(results)} results from arXiv.")
    return results


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
def semanticscholar_search(query: str, year_from: Optional[int] = None, max_results: int = 10) -> List[RawPost]:
    """Searches the Semantic Scholar API."""
    logging.info(f"Searching Semantic Scholar for query: '{query}'")
    headers = {}
    params = {
        'query': query,
        'limit': max_results,
        'fields': 'title,url,authors,year,abstract,isOpenAccess,openAccessPdf'
    }
    if year_from:
        params['year'] = f"{year_from}-"

    response = _make_request('https://api.semanticscholar.org/graph/v1/paper/search', params=params, headers=headers)
    data = response.json()

    results = []
    for item in data.get('data', []):
        pdf_url = item.get('openAccessPdf', {}).get('url') if item.get('isOpenAccess') else None
        content = parse_pdf_from_url(pdf_url) if pdf_url else item.get('abstract', '')

        if not content:
            continue

        post_id = _generate_post_id('semanticscholar', item['url'])
        post = RawPost(
            post_id=post_id,
            source='semanticscholar',
            url=item['url'],
            title=item['title'],
            authors=[author['name'] for author in item['authors']],
            published_at=f"{item['year']}-01-01" if item['year'] else "",
            content=content,
            content_type='paper',
            raw_html_hash=_hash_content(content)
        )
        results.append(post)
    logging.info(f"Found {len(results)} results from Semantic Scholar.")
    return results


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
def openalex_search(query: str, year_from: Optional[int] = None, max_results: int = 10) -> List[RawPost]:
    """Searches publications using the OpenAlex API."""
    logging.info(f"Searching OpenAlex for query: '{query}'")

    base_url = "https://api.openalex.org/works"
    params = {
        "search": query,
        "per_page": max_results,
        "mailto": "gemini.code.assist@example.com"  # Polite pool practice
    }

    filters = []
    if year_from:
        filters.append(f"publication_year:>{year_from}")

    if filters:
        params["filter"] = ",".join(filters)

    response = _make_request(base_url, params=params)
    data = response.json()

    results = []
    for item in data.get('results', []):
        content = ""
        # Prioritize using open-access PDFs
        oa_url = item.get('open_access', {}).get('oa_url')
        if oa_url and oa_url.lower().endswith('.pdf'):
            content = parse_pdf_from_url(oa_url)

        # If no PDF is available, fall back to the abstract
        if not content:
            content = _reconstruct_abstract_from_inverted_index(item.get('abstract_inverted_index'))

        if not content:
            continue

        # Use DOI or OpenAlex ID as the URL
        url = item.get('doi') or item.get('id')
        post_id = _generate_post_id('openalex', url)

        post = RawPost(
            post_id=post_id,
            source='openalex',
            url=url,
            title=item.get('display_name', 'No Title'),
            authors=[author['author']['display_name'] for author in item.get('authorships', [])],
            published_at=item.get('publication_date', ""),
            content=content,
            content_type='paper',
            raw_html_hash=_hash_content(content)
        )
        results.append(post)

    logging.info(f"Found {len(results)} results from OpenAlex.")
    return results


def google_scholar_search(query: str, max_results: int = 10) -> List[RawPost]:
    """Searches Google Scholar using the scholarly library."""
    logging.info(f"Searching Google Scholar for query: '{query}'")

    try:
        search_results = scholarly.search_pubs(query)

        results = []
        for i, r in enumerate(search_results):
            if i >= max_results:
                break

            content = r['bib'].get('abstract', '')
            # Prioritize fetching PDF content from eprint_url (usually arXiv)
            if 'eprint_url' in r and r['eprint_url'].lower().endswith('.pdf'):
                pdf_content = parse_pdf_from_url(r['eprint_url'])
                if pdf_content:
                    content = pdf_content

            if not content:
                continue

            # Use eprint_url or pub_url as the URL
            url = r.get('eprint_url') or r.get('pub_url', '')
            post_id = _generate_post_id('google_scholar', url or r['bib']['title'])

            post = RawPost(
                post_id=post_id,
                source='google_scholar',
                url=url,
                title=r['bib'].get('title', 'No Title'),
                authors=r['bib'].get('author', []),
                published_at=str(r['bib'].get('pub_year', '')),
                content=content,
                content_type='paper',
                raw_html_hash=_hash_content(content)
            )
            results.append(post)

        logging.info(f"Found {len(results)} results from Google Scholar.")
        return results
    except Exception as e:
        logging.error(f"Failed to search Google Scholar: {e}")
        return []

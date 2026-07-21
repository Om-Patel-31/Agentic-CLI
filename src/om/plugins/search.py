from __future__ import annotations

import html
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any
from urllib.parse import parse_qs, quote_plus, unquote, urljoin, urlparse

import httpx

from om.core.schema import SourceCitation
from om.plugins.base import ToolPlugin


@dataclass(slots=True)
class SearchResult:
    title: str
    url: str
    excerpt: str


class WebSearchTool(ToolPlugin):
    name = "web_search"
    description = "Search the web and return structured source citations."

    def __init__(self, timeout: float = 15.0) -> None:
        self.timeout = timeout

    def run(self, arguments: Mapping[str, Any]) -> list[SourceCitation]:
        query = str(arguments.get("query", "")).strip()
        max_results = int(arguments.get("max_results", 3))
        if not query:
            raise ValueError("query is required")

        try:
            results = self._search(query, max_results=max_results)
        except Exception:
            return []

        citations: list[SourceCitation] = []
        for result in results:
            citations.append(
                SourceCitation(
                    source_type="web",
                    title=result.title,
                    url=result.url,
                    excerpt=result.excerpt,
                )
            )
        return citations

    def _search(self, query: str, max_results: int = 3) -> list[SearchResult]:
        search_url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
        with httpx.Client(timeout=self.timeout, follow_redirects=True, headers={"User-Agent": "om-cli/0.1"}) as client:
            response = client.get(search_url)
            response.raise_for_status()
            html_text = response.text

        links = self._extract_links(html_text)
        results: list[SearchResult] = []
        for link in links[:max_results]:
            title, excerpt = self._fetch_page_metadata(link)
            results.append(SearchResult(title=title or link, url=link, excerpt=excerpt))
        return results

    def _extract_links(self, html_text: str) -> list[str]:
        matches = re.findall(r'<a[^>]+class="result__a"[^>]+href="([^"]+)"', html_text)
        urls: list[str] = []
        for match in matches:
            url = html.unescape(match)
            url = self._unwrap_redirect(url)
            if url.startswith("//"):
                url = f"https:{url}"
            if url.startswith("/"):
                url = urljoin("https://duckduckgo.com", url)
            if url not in urls:
                urls.append(url)
        return urls

    def _unwrap_redirect(self, url: str) -> str:
        parsed = urlparse(url)
        if parsed.netloc.endswith("duckduckgo.com") and parsed.path.startswith("/l/"):
            query = parse_qs(parsed.query)
            target = query.get("uddg", [""])[0]
            if target:
                return unquote(target)
        return url

    def _fetch_page_metadata(self, url: str) -> tuple[str, str]:
        try:
            with httpx.Client(timeout=self.timeout, follow_redirects=True, headers={"User-Agent": "om-cli/0.1"}) as client:
                response = client.get(url)
                response.raise_for_status()
                page = response.text
        except Exception:
            return url, ""

        title_match = re.search(r"<title[^>]*>(.*?)</title>", page, flags=re.IGNORECASE | re.DOTALL)
        title = html.unescape(title_match.group(1)).strip() if title_match else url
        title = re.sub(r"\s+", " ", title)

        paragraph_match = re.search(r"<p[^>]*>(.*?)</p>", page, flags=re.IGNORECASE | re.DOTALL)
        excerpt = html.unescape(paragraph_match.group(1)).strip() if paragraph_match else ""
        excerpt = re.sub(r"<[^>]+>", "", excerpt)
        excerpt = re.sub(r"\s+", " ", excerpt)[:240]
        return title, excerpt
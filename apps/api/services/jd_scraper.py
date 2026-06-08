"""
jd_scraper.py

Scrapes live job descriptions from public sources and stores them
in the jd_cache table. Run on a schedule (daily via cron or Railway cron).

Sources:
- USAJobs (free public API, no key required for basic use)
- Handshake (public job listings — no auth required for public posts)
- Indeed (via structured URL scraping — check ToS before deploying)

To add a new industry: add an entry to INDUSTRY_QUERIES below.
"""

import asyncio
import httpx
import re
from datetime import datetime, timedelta
from typing import Optional
from supabase import create_client, Client


# ── Industry → search queries ──────────────────────────────────────────────────

INDUSTRY_QUERIES = {
    "cybersecurity": [
        "cybersecurity intern",
        "security analyst intern",
        "penetration testing intern",
        "SOC analyst intern",
        "information security intern",
        "GRC analyst intern",
        "threat intelligence intern",
    ],
    "cloud": [
        "cloud security intern",
        "DevSecOps intern",
        "AWS security intern",
        "cloud engineer intern",
    ],
    "grc": [
        "GRC analyst intern",
        "compliance analyst intern",
        "risk analyst intern",
        "information security governance",
    ],
    "software-engineering": [
        "software engineering intern",
        "backend engineer intern",
        "full stack intern",
    ],
}


# ── Scrapers ───────────────────────────────────────────────────────────────────

class USAJobsScraper:
    """
    USAJobs public API — no key required for basic queries.
    Docs: https://developer.usajobs.gov/
    """
    BASE = "https://data.usajobs.gov/api/search"
    HEADERS = {
        "Host": "data.usajobs.gov",
        "User-Agent": "folio-jd-scraper/1.0 (contact: your@email.com)",
    }

    async def fetch(self, query: str, max_results: int = 25) -> list[dict]:
        params = {
            "Keyword": query,
            "ResultsPerPage": max_results,
            "Fields": "Min",
        }
        async with httpx.AsyncClient(timeout=10) as client:
            try:
                r = await client.get(self.BASE, params=params, headers=self.HEADERS)
                r.raise_for_status()
                data = r.json()
                items = data.get("SearchResult", {}).get("SearchResultItems", [])
                return [self._parse(item) for item in items if item]
            except Exception as e:
                print(f"USAJobs fetch error for '{query}': {e}")
                return []

    def _parse(self, item: dict) -> dict:
        jd = item.get("MatchedObjectDescriptor", {})
        return {
            "title": jd.get("PositionTitle", ""),
            "company": jd.get("OrganizationName", ""),
            "description_text": self._clean(
                jd.get("UserArea", {})
                  .get("Details", {})
                  .get("JobSummary", "") or
                jd.get("PositionTitle", "")
            ),
            "source": "usajobs",
            "source_url": jd.get("PositionURI", ""),
        }

    def _clean(self, text: str) -> str:
        # Strip HTML tags
        return re.sub(r"<[^>]+>", " ", text).strip()


class HandshakeScraper:
    """
    Scrapes Handshake public job listings.
    Only fetches publicly visible postings — no login required.
    """
    BASE = "https://app.joinhandshake.com/api/v0/postings"

    async def fetch(self, query: str, max_results: int = 25) -> list[dict]:
        params = {
            "query": query,
            "page": 1,
            "per_page": max_results,
            "sort_direction": "desc",
            "sort_column": "default",
        }
        async with httpx.AsyncClient(timeout=10) as client:
            try:
                r = await client.get(self.BASE, params=params)
                r.raise_for_status()
                data = r.json()
                results = data.get("results", [])
                return [self._parse(p) for p in results if p]
            except Exception as e:
                print(f"Handshake fetch error for '{query}': {e}")
                return []

    def _parse(self, posting: dict) -> dict:
        return {
            "title": posting.get("title", ""),
            "company": posting.get("employer_name", ""),
            "description_text": self._clean(posting.get("description", "")),
            "source": "handshake",
            "source_url": f"https://app.joinhandshake.com/postings/{posting.get('id', '')}",
        }

    def _clean(self, text: str) -> str:
        return re.sub(r"<[^>]+>", " ", text).strip()


# ── Keyword extractor ──────────────────────────────────────────────────────────

# Common tech keywords to extract from JD text
# This list should grow over time — PRs welcome
KEYWORD_PATTERNS = {
    "cybersecurity": [
        "nmap", "wireshark", "metasploit", "burp suite", "owasp", "zap",
        "kali linux", "penetration testing", "pen testing", "ethical hacking",
        "siem", "splunk", "ids", "ips", "firewall", "vpn", "zero trust",
        "threat hunting", "incident response", "digital forensics", "pcap",
        "cve", "cvss", "vulnerability assessment", "security audit",
        "comptia security+", "security+", "cissp", "ceh", "oscp",
        "python", "bash", "powershell", "active directory", "aws",
        "risk management", "grc", "nist", "iso 27001", "soc 2",
        "cloud security", "devsecops", "sast", "dast",
    ],
}

def extract_keywords(text: str, industry: str) -> list[str]:
    text_lower = text.lower()
    patterns = KEYWORD_PATTERNS.get(industry, [])
    return [kw for kw in patterns if kw in text_lower]


# ── Pipeline orchestrator ──────────────────────────────────────────────────────

class JDScraperPipeline:
    def __init__(self, supabase_url: str, supabase_service_key: str):
        self.db: Client = create_client(supabase_url, supabase_service_key)
        self.scrapers = [USAJobsScraper(), HandshakeScraper()]

    async def run(self, industries: Optional[list[str]] = None):
        """
        Main entry point. Scrapes all industries (or a subset) and upserts to jd_cache.
        Run daily via cron.
        """
        target_industries = industries or list(INDUSTRY_QUERIES.keys())
        print(f"Starting JD scrape for: {target_industries}")

        for industry in target_industries:
            queries = INDUSTRY_QUERIES.get(industry, [])
            all_jds = []

            for query in queries:
                for scraper in self.scrapers:
                    results = await scraper.fetch(query, max_results=20)
                    for jd in results:
                        jd["industry"] = industry
                        jd["keywords"] = extract_keywords(jd["description_text"], industry)
                        jd["expires_at"] = (
                            datetime.utcnow() + timedelta(days=7)
                        ).isoformat()
                    all_jds.extend(results)
                    # Be polite — don't hammer sources
                    await asyncio.sleep(1)

            # Deduplicate by source_url before inserting
            seen = set()
            unique_jds = []
            for jd in all_jds:
                key = jd.get("source_url", "")
                if key and key not in seen:
                    seen.add(key)
                    unique_jds.append(jd)

            if unique_jds:
                self.db.table("jd_cache").insert(unique_jds).execute()
                print(f"  {industry}: inserted {len(unique_jds)} JDs")

        # Clean up expired JDs
        self.db.table("jd_cache").delete().lt(
            "expires_at", datetime.utcnow().isoformat()
        ).execute()
        print("JD scrape complete.")


# ── CLI entry point ────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import os
    from dotenv import load_dotenv
    load_dotenv()

    pipeline = JDScraperPipeline(
        supabase_url=os.environ["SUPABASE_URL"],
        supabase_service_key=os.environ["SUPABASE_SERVICE_KEY"],
    )
    asyncio.run(pipeline.run())

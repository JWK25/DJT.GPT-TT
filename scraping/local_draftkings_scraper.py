#!/usr/bin/env python3
"""
Local DraftKings Web Scraper - Uses BeautifulSoup for direct content extraction
Simulates Tinyfish API response format for testing
"""

import json
import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any
import requests
from bs4 import BeautifulSoup
import time

CONFIG_PATH = Path(__file__).parent / "draftkings-batch-config.json"


class LocalDraftKingsScraper:
    def __init__(self, config_path: str):
        self.config = self._load_config(config_path)
        self.results = []
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })

    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load batch configuration from JSON file"""
        with open(config_path, 'r') as f:
            return json.load(f)

    def scrape_url(self, url: str, page_type: str, domain: str) -> Dict[str, Any]:
        """Scrape URL and extract content"""
        print(f"Scraping: {url}")

        result = {
            "url": url,
            "domain": domain,
            "page_type": page_type,
            "timestamp": datetime.now().isoformat(),
            "status": "error",
            "content": None,
            "error": None
        }

        try:
            response = self.session.get(url, timeout=15)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            # Extract content
            content = {
                "title": self._extract_title(soup),
                "description": self._extract_description(soup),
                "headings": self._extract_headings(soup),
                "paragraphs": self._extract_paragraphs(soup),
                "links": self._extract_links(soup),
                "html_length": len(response.content),
                "status_code": response.status_code
            }

            result["status"] = "success"
            result["content"] = content

        except requests.exceptions.Timeout:
            result["error"] = "Request timeout (>15s)"
        except requests.exceptions.ConnectionError:
            result["error"] = "Connection error"
        except requests.exceptions.HTTPError as e:
            result["error"] = f"HTTP {e.response.status_code}"
        except Exception as e:
            result["error"] = str(e)

        return result

    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract page title"""
        title = soup.find('title')
        if title:
            return title.get_text().strip()
        h1 = soup.find('h1')
        if h1:
            return h1.get_text().strip()
        return "No title found"

    def _extract_description(self, soup: BeautifulSoup) -> str:
        """Extract meta description"""
        meta = soup.find('meta', attrs={'name': 'description'})
        if meta:
            return meta.get('content', '')
        return ""

    def _extract_headings(self, soup: BeautifulSoup) -> List[Dict[str, str]]:
        """Extract all headings"""
        headings = []
        for level in range(1, 4):
            for tag in soup.find_all(f'h{level}'):
                text = tag.get_text().strip()
                if text:
                    headings.append({
                        "level": level,
                        "text": text[:200]
                    })
        return headings[:20]

    def _extract_paragraphs(self, soup: BeautifulSoup) -> List[str]:
        """Extract main paragraphs"""
        paragraphs = []
        for p in soup.find_all('p'):
            text = p.get_text().strip()
            if len(text) > 50:
                paragraphs.append(text[:300])
        return paragraphs[:10]

    def _extract_links(self, soup: BeautifulSoup) -> List[Dict[str, str]]:
        """Extract relevant links"""
        links = []
        for a in soup.find_all('a', href=True):
            href = a.get('href')
            text = a.get_text().strip()
            if text and len(text) > 2:
                links.append({
                    "text": text[:100],
                    "href": href[:300]
                })
        return links[:15]

    def run_batch(self) -> None:
        """Execute batch scraping for all configured domains"""
        print(f"Starting batch scrape: {self.config['batch_name']}")
        print(f"Total URLs to scrape: {len(self.config['domains'])}")
        print("-" * 80)

        for i, item in enumerate(self.config["domains"], 1):
            result = self.scrape_url(
                url=item["url"],
                page_type=item["page_type"],
                domain=item["domain"]
            )
            self.results.append(result)

            status = "✓" if result["status"] == "success" else "✗"
            print(f"{status} [{i:2d}/15] {result['page_type']}")

            # Rate limiting
            if i < len(self.config["domains"]):
                time.sleep(2)

        print("-" * 80)
        self._save_results()
        self._print_summary()

    def _save_results(self) -> None:
        """Save results to JSON file"""
        output_dir = Path(__file__).parent / "output"
        output_dir.mkdir(exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = output_dir / f"draftkings_local_scrape_{timestamp}.json"

        with open(output_file, 'w') as f:
            json.dump({
                "batch_name": self.config["batch_name"],
                "scraper_type": "local_beautifulsoup",
                "timestamp": datetime.now().isoformat(),
                "total_urls": len(self.config["domains"]),
                "results": self.results
            }, f, indent=2)

        print(f"Results saved to: {output_file}")

    def _print_summary(self) -> None:
        """Print execution summary"""
        successful = sum(1 for r in self.results if r["status"] == "success")
        failed = sum(1 for r in self.results if r["status"] == "error")

        print(f"\nSummary:")
        print(f"  Successful: {successful}/15")
        print(f"  Failed: {failed}/15")
        print(f"  Success Rate: {successful/len(self.results)*100:.1f}%")


def main():
    if not CONFIG_PATH.exists():
        print(f"Error: Configuration file not found: {CONFIG_PATH}")
        sys.exit(1)

    scraper = LocalDraftKingsScraper(str(CONFIG_PATH))
    scraper.run_batch()


if __name__ == "__main__":
    main()

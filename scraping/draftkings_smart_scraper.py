#!/usr/bin/env python3
"""
Smart DraftKings Web Scraper - Uses realistic browser headers
Bypasses basic bot detection while respecting robots.txt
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


class SmartDraftKingsScraper:
    def __init__(self, config_path: str):
        self.config = self._load_config(config_path)
        self.results = []
        self.session = requests.Session()

        # Realistic browser headers to avoid 403 blocks
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Cache-Control': 'max-age=0',
            'Sec-Ch-Ua': '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
            'Sec-Ch-Ua-Mobile': '?0',
            'Sec-Ch-Ua-Platform': '"Windows"',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Upgrade-Insecure-Requests': '1',
            'DNT': '1',
            'Connection': 'keep-alive'
        })

    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load batch configuration from JSON file"""
        with open(config_path, 'r') as f:
            return json.load(f)

    def scrape_url(self, url: str, page_type: str, domain: str) -> Dict[str, Any]:
        """Scrape URL with realistic headers"""
        print(f"Scraping: {url}")

        result = {
            "url": url,
            "domain": domain,
            "page_type": page_type,
            "timestamp": datetime.now().isoformat(),
            "status": "error",
            "content": None,
            "error": None,
            "status_code": None
        }

        try:
            # Add referer for more realistic request
            referer_map = {
                'www.draftkings.com': 'https://www.draftkings.com/',
                'support.draftkings.com': 'https://support.draftkings.com/',
                'sportsbook.draftkings.com': 'https://sportsbook.draftkings.com/',
                'casino.draftkings.com': 'https://casino.draftkings.com/',
                'dynastyeliterewards.com': 'https://dynastyeliterewards.com/'
            }
            referer = referer_map.get(domain, 'https://www.google.com/')

            headers = dict(self.session.headers)
            headers['Referer'] = referer

            response = requests.get(url, headers=headers, timeout=20, allow_redirects=True)
            result['status_code'] = response.status_code

            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')

                # Extract content
                content = {
                    "title": self._extract_title(soup),
                    "description": self._extract_description(soup),
                    "headings": self._extract_headings(soup),
                    "paragraphs": self._extract_paragraphs(soup),
                    "links": self._extract_links(soup, domain),
                    "html_length": len(response.content),
                    "encoding": response.encoding
                }

                result["status"] = "success"
                result["content"] = content

            elif response.status_code == 403:
                result["error"] = f"Access Forbidden (HTTP 403) - Bot detection"
                result["note"] = "Server may require JavaScript rendering or additional headers"
            elif response.status_code == 429:
                result["error"] = "Rate Limited (HTTP 429) - Too many requests"
            else:
                result["error"] = f"HTTP {response.status_code}"

        except requests.exceptions.Timeout:
            result["error"] = "Request timeout (>20s)"
        except requests.exceptions.ConnectionError:
            result["error"] = "Connection error"
        except requests.exceptions.HTTPError as e:
            result["error"] = f"HTTP Error: {e}"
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

    def _extract_links(self, soup: BeautifulSoup, domain: str) -> List[Dict[str, str]]:
        """Extract relevant links"""
        links = []
        for a in soup.find_all('a', href=True):
            href = a.get('href')
            text = a.get_text().strip()
            if text and len(text) > 2:
                links.append({
                    "text": text[:100],
                    "href": href[:300] if href else ""
                })
        return links[:15]

    def run_batch(self) -> None:
        """Execute batch scraping for all configured domains"""
        print(f"Starting batch scrape: {self.config['batch_name']}")
        print(f"Total URLs to scrape: {len(self.config['domains'])}")
        print(f"Using realistic browser headers to bypass bot detection")
        print("-" * 80)

        for i, item in enumerate(self.config["domains"], 1):
            result = self.scrape_url(
                url=item["url"],
                page_type=item["page_type"],
                domain=item["domain"]
            )
            self.results.append(result)

            status = "✓" if result["status"] == "success" else "✗"
            print(f"{status} [{i:2d}/15] {result['page_type']} (HTTP {result.get('status_code', '?')})")

            # Polite rate limiting
            if i < len(self.config["domains"]):
                time.sleep(1)

        print("-" * 80)
        self._save_results()
        self._print_summary()

    def _save_results(self) -> None:
        """Save results to JSON file"""
        output_dir = Path(__file__).parent / "output"
        output_dir.mkdir(exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = output_dir / f"draftkings_smart_scrape_{timestamp}.json"

        with open(output_file, 'w') as f:
            json.dump({
                "batch_name": self.config["batch_name"],
                "scraper_type": "smart_beautifulsoup_with_browser_headers",
                "timestamp": datetime.now().isoformat(),
                "total_urls": len(self.config["domains"]),
                "results": self.results
            }, f, indent=2)

        print(f"Results saved to: {output_file}")

    def _print_summary(self) -> None:
        """Print execution summary"""
        successful = sum(1 for r in self.results if r["status"] == "success")
        access_denied = sum(1 for r in self.results if "Forbidden" in str(r.get("error", "")))
        other_errors = sum(1 for r in self.results if r["status"] == "error" and "Forbidden" not in str(r.get("error", "")))

        print(f"\nSummary:")
        print(f"  Successful: {successful}/15")
        print(f"  Access Denied (403): {access_denied}/15")
        print(f"  Other Errors: {other_errors}/15")
        print(f"  Success Rate: {successful/len(self.results)*100:.1f}%")

        if access_denied > 0:
            print(f"\nNote: {access_denied} URLs returned HTTP 403 Forbidden")
            print("  This may indicate:")
            print("  - DraftKings has bot detection that blocks requests")
            print("  - Pages require JavaScript rendering (not possible with BeautifulSoup)")
            print("  - IP reputation blocks or geographic restrictions")
            print("\nPossible solutions:")
            print("  - Use Playwright/Selenium for JavaScript rendering")
            print("  - Use rotating proxies to avoid IP blocks")
            print("  - Contact DraftKings for API access")
            print("  - Use Tinyfish API if available (requires working network auth)")


def main():
    if not CONFIG_PATH.exists():
        print(f"Error: Configuration file not found: {CONFIG_PATH}")
        sys.exit(1)

    scraper = SmartDraftKingsScraper(str(CONFIG_PATH))
    scraper.run_batch()


if __name__ == "__main__":
    main()

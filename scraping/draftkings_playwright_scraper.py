#!/usr/bin/env python3
"""
DraftKings Playwright Scraper - JavaScript-capable web scraping
Bypasses bot detection by rendering JavaScript like a real browser
"""

import json
import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any
from bs4 import BeautifulSoup
import asyncio
import time

CONFIG_PATH = Path(__file__).parent / "draftkings-batch-config.json"

# Try to import playwright
try:
    from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False


class PlaywrightDraftKingsScraper:
    def __init__(self, config_path: str):
        self.config = self._load_config(config_path)
        self.results = []

    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load batch configuration from JSON file"""
        with open(config_path, 'r') as f:
            return json.load(f)

    async def scrape_url(self, page, url: str, page_type: str, domain: str) -> Dict[str, Any]:
        """Scrape URL using Playwright with JavaScript rendering"""
        print(f"Scraping: {url}")

        result = {
            "url": url,
            "domain": domain,
            "page_type": page_type,
            "timestamp": datetime.now().isoformat(),
            "status": "error",
            "content": None,
            "error": None,
            "status_code": None,
            "rendered": False
        }

        try:
            # Navigate to URL with JavaScript rendering
            response = await page.goto(url, wait_until="networkidle", timeout=30000)
            result['status_code'] = response.status

            if response.status == 200:
                # Wait for any dynamic content to load
                await page.wait_for_load_state("networkidle")

                # Get the fully rendered HTML
                html_content = await page.content()
                soup = BeautifulSoup(html_content, 'html.parser')

                # Extract content
                content = {
                    "title": self._extract_title(soup),
                    "description": self._extract_description(soup),
                    "headings": self._extract_headings(soup),
                    "paragraphs": self._extract_paragraphs(soup),
                    "links": self._extract_links(soup, domain),
                    "html_length": len(html_content),
                    "rendered": True
                }

                result["status"] = "success"
                result["content"] = content
                result["rendered"] = True

            elif response.status == 403:
                result["error"] = "Access Forbidden (HTTP 403) - Persistent bot detection"
            elif response.status == 429:
                result["error"] = "Rate Limited (HTTP 429)"
            else:
                result["error"] = f"HTTP {response.status}"

        except PlaywrightTimeout:
            result["error"] = "Page load timeout (>30s)"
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

    async def run_batch(self) -> None:
        """Execute batch scraping with Playwright"""
        print(f"Starting batch scrape: {self.config['batch_name']}")
        print(f"Total URLs to scrape: {len(self.config['domains'])}")
        print("Using Playwright for JavaScript rendering")
        print("-" * 80)

        async with async_playwright() as p:
            # Launch browser in headless mode
            browser = await p.chromium.launch(
                headless=True,
                args=['--disable-blink-features=AutomationControlled']
            )

            # Create context with user agent spoofing
            context = await browser.new_context(
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                extra_http_headers={
                    'Accept-Language': 'en-US,en;q=0.9',
                    'DNT': '1'
                }
            )

            page = await context.new_page()

            # Scrape all URLs
            for i, item in enumerate(self.config["domains"], 1):
                result = await self.scrape_url(
                    page,
                    url=item["url"],
                    page_type=item["page_type"],
                    domain=item["domain"]
                )
                self.results.append(result)

                status = "✓" if result["status"] == "success" else "✗"
                print(f"{status} [{i:2d}/15] {result['page_type']} (HTTP {result.get('status_code', '?')})")

                # Polite rate limiting
                if i < len(self.config["domains"]):
                    await asyncio.sleep(2)

            await context.close()
            await browser.close()

        print("-" * 80)
        self._save_results()
        self._print_summary()

    def _save_results(self) -> None:
        """Save results to JSON file"""
        output_dir = Path(__file__).parent / "output"
        output_dir.mkdir(exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = output_dir / f"draftkings_playwright_scrape_{timestamp}.json"

        with open(output_file, 'w') as f:
            json.dump({
                "batch_name": self.config["batch_name"],
                "scraper_type": "playwright_javascript_rendering",
                "timestamp": datetime.now().isoformat(),
                "total_urls": len(self.config["domains"]),
                "results": self.results
            }, f, indent=2)

        print(f"Results saved to: {output_file}")

    def _print_summary(self) -> None:
        """Print execution summary"""
        successful = sum(1 for r in self.results if r["status"] == "success")
        rendered = sum(1 for r in self.results if r.get("rendered"))
        access_denied = sum(1 for r in self.results if "Forbidden" in str(r.get("error", "")))

        print(f"\nSummary:")
        print(f"  Successful: {successful}/15")
        print(f"  Pages Rendered: {rendered}/15")
        print(f"  Access Denied (403): {access_denied}/15")
        print(f"  Success Rate: {successful/len(self.results)*100:.1f}%")


async def main():
    if not PLAYWRIGHT_AVAILABLE:
        print("Error: Playwright not installed")
        print("Install with: pip install playwright")
        print("Then run: playwright install chromium")
        sys.exit(1)

    if not CONFIG_PATH.exists():
        print(f"Error: Configuration file not found: {CONFIG_PATH}")
        sys.exit(1)

    scraper = PlaywrightDraftKingsScraper(str(CONFIG_PATH))
    await scraper.run_batch()


if __name__ == "__main__":
    if not PLAYWRIGHT_AVAILABLE:
        print("Installing Playwright...")
        os.system("pip install playwright -q")
        print("Installing Chromium browser...")
        os.system("playwright install chromium 2>&1 | grep -v '^$'")

    asyncio.run(main())

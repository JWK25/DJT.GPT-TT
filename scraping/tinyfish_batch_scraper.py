#!/usr/bin/env python3
"""
Tinyfish Batch Web Scraper for DraftKings Domains
Extracts content from multiple DraftKings pages using Tinyfish API
"""

import json
import os
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

TINYFISH_API_KEY = os.getenv("TINYFISH_API_KEY")
TINYFISH_BASE_URL = "https://agent.tinyfish.ai/mcp"

if not TINYFISH_API_KEY:
    print("Error: TINYFISH_API_KEY not set in .env file")
    sys.exit(1)


class TinyfishBatchScraper:
    def __init__(self, api_key: str, config_path: str):
        self.api_key = api_key
        self.config = self._load_config(config_path)
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        self.results = []

    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load batch configuration from JSON file"""
        with open(config_path, 'r') as f:
            return json.load(f)

    def scrape_url(self, url: str, page_type: str, domain: str) -> Dict[str, Any]:
        """Scrape a single URL using Tinyfish API"""
        print(f"Scraping: {url} ({page_type})")

        payload = {
            "url": url,
            "extraction_config": self.config.get("extraction_config", {})
        }

        try:
            response = requests.post(
                f"{TINYFISH_BASE_URL}/extract",
                json=payload,
                headers=self.headers,
                timeout=60
            )
            response.raise_for_status()

            result = {
                "url": url,
                "domain": domain,
                "page_type": page_type,
                "status": "success",
                "timestamp": datetime.now().isoformat(),
                "content": response.json()
            }

        except requests.exceptions.RequestException as e:
            result = {
                "url": url,
                "domain": domain,
                "page_type": page_type,
                "status": "error",
                "timestamp": datetime.now().isoformat(),
                "error": str(e)
            }

        return result

    def run_batch(self) -> None:
        """Execute batch scraping for all configured domains"""
        print(f"Starting batch scrape: {self.config['batch_name']}")
        print(f"Total URLs to scrape: {len(self.config['domains'])}")
        print("-" * 80)

        for item in self.config["domains"]:
            result = self.scrape_url(
                url=item["url"],
                page_type=item["page_type"],
                domain=item["domain"]
            )
            self.results.append(result)

            # Print status
            status = "✓" if result["status"] == "success" else "✗"
            print(f"{status} {result['page_type']}: {result['url']}")

        print("-" * 80)
        self._save_results()
        self._print_summary()

    def _save_results(self) -> None:
        """Save results to JSON file"""
        output_dir = Path(__file__).parent / "output"
        output_dir.mkdir(exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = output_dir / f"draftkings_scrape_{timestamp}.json"

        with open(output_file, 'w') as f:
            json.dump({
                "batch_name": self.config["batch_name"],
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
        print(f"  Successful: {successful}")
        print(f"  Failed: {failed}")
        print(f"  Total: {len(self.results)}")


def main():
    config_path = Path(__file__).parent / "draftkings-batch-config.json"

    if not config_path.exists():
        print(f"Error: Configuration file not found: {config_path}")
        sys.exit(1)

    scraper = TinyfishBatchScraper(TINYFISH_API_KEY, str(config_path))
    scraper.run_batch()


if __name__ == "__main__":
    main()

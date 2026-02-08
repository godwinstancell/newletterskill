#!/usr/bin/env python3
"""
Scrape content from URLs using Firecrawl API.
Extracts clean markdown content for newsletter synthesis.
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Optional

import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

FIRECRAWL_API_KEY = os.getenv("FIRECRAWL_API_KEY")
FIRECRAWL_API_URL = "https://api.firecrawl.dev/v1/scrape"

# Rate limiting settings
MAX_RETRIES = 3
RETRY_DELAY = 2  # seconds
REQUEST_DELAY = 1  # seconds between requests


def scrape_url(url: str) -> Optional[dict]:
    """
    Scrape a single URL using Firecrawl API.
    
    Args:
        url: The URL to scrape
        
    Returns:
        Dictionary with title and markdown content, or None if failed
    """
    if not FIRECRAWL_API_KEY:
        print("Error: FIRECRAWL_API_KEY not found in environment variables.", file=sys.stderr)
        print("Please add it to your .env file.", file=sys.stderr)
        sys.exit(1)
    
    headers = {
        "Authorization": f"Bearer {FIRECRAWL_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "url": url,
        "formats": ["markdown"],
        "onlyMainContent": True
    }
    
    for attempt in range(MAX_RETRIES):
        try:
            response = requests.post(
                FIRECRAWL_API_URL,
                headers=headers,
                json=payload,
                timeout=60
            )
            
            if response.status_code == 429:
                # Rate limited - wait and retry
                wait_time = RETRY_DELAY * (attempt + 1)
                print(f"  Rate limited. Waiting {wait_time}s...")
                time.sleep(wait_time)
                continue
                
            response.raise_for_status()
            data = response.json()
            
            if data.get("success"):
                content = data.get("data", {})
                markdown = content.get("markdown", "")
                
                # Skip if content is too short
                if len(markdown) < 200:
                    print(f"  Skipped (content too short): {url[:50]}...")
                    return None
                
                return {
                    "url": url,
                    "title": content.get("metadata", {}).get("title", ""),
                    "description": content.get("metadata", {}).get("description", ""),
                    "markdown": markdown,
                    "word_count": len(markdown.split())
                }
            else:
                print(f"  Scrape failed: {data.get('error', 'Unknown error')}")
                return None
                
        except requests.exceptions.RequestException as e:
            if attempt < MAX_RETRIES - 1:
                print(f"  Retry {attempt + 1}/{MAX_RETRIES}: {e}")
                time.sleep(RETRY_DELAY)
            else:
                print(f"  Failed after {MAX_RETRIES} attempts: {url[:50]}...")
                return None
    
    return None


def scrape_urls(search_results_path: str) -> dict:
    """
    Scrape all URLs from search results file.
    
    Args:
        search_results_path: Path to the search results JSON file
        
    Returns:
        Dictionary with scraped content
    """
    with open(search_results_path, "r", encoding="utf-8") as f:
        search_data = json.load(f)
    
    topic = search_data.get("topic", "")
    urls = [r["url"] for r in search_data.get("results", [])]
    
    print(f"Scraping {len(urls)} URLs...")
    
    scraped = []
    failed = []
    
    for i, url in enumerate(urls, 1):
        print(f"[{i}/{len(urls)}] {url[:60]}...")
        
        result = scrape_url(url)
        if result:
            scraped.append(result)
            print(f"  ✓ Got {result['word_count']} words")
        else:
            failed.append(url)
        
        # Rate limiting between requests
        if i < len(urls):
            time.sleep(REQUEST_DELAY)
    
    return {
        "topic": topic,
        "total_scraped": len(scraped),
        "total_failed": len(failed),
        "content": scraped,
        "failed_urls": failed
    }


def main():
    parser = argparse.ArgumentParser(
        description="Scrape content from URLs using Firecrawl"
    )
    parser.add_argument(
        "search_results",
        help="Path to search results JSON file"
    )
    parser.add_argument(
        "--output", "-o",
        default=".tmp/scraped_content.json",
        help="Output file path (default: .tmp/scraped_content.json)"
    )
    
    args = parser.parse_args()
    
    # Validate input file exists
    if not Path(args.search_results).exists():
        print(f"Error: File not found: {args.search_results}", file=sys.stderr)
        sys.exit(1)
    
    # Ensure output directory exists
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Scrape URLs
    results = scrape_urls(args.search_results)
    
    # Save results
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"\nSummary:")
    print(f"  Successfully scraped: {results['total_scraped']}")
    print(f"  Failed: {results['total_failed']}")
    print(f"  Output saved to: {output_path}")


if __name__ == "__main__":
    main()

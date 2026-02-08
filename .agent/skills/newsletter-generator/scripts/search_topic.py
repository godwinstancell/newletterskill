#!/usr/bin/env python3
"""
Search for relevant articles on a topic using Serper.dev API.
Outputs structured JSON with URLs, titles, and snippets.
"""

import argparse
import json
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

SERPER_API_KEY = os.getenv("SERPER_API_KEY")
SERPER_API_URL = "https://google.serper.dev/search"

def search_topic(topic: str, count: int = 10) -> dict:
    """
    Search for articles on a given topic using Serper.dev.
    
    Args:
        topic: The search query/topic
        count: Number of results to return (default: 10)
    
    Returns:
        Dictionary with search results
    """
    if not SERPER_API_KEY:
        print("Error: SERPER_API_KEY not found in environment variables.", file=sys.stderr)
        print("Please add it to your .env file.", file=sys.stderr)
        sys.exit(1)
    
    headers = {
        "X-API-KEY": SERPER_API_KEY,
        "Content-Type": "application/json"
    }
    
    payload = {
        "q": topic,
        "num": count,
        "gl": "us",
        "hl": "en"
    }
    
    try:
        response = requests.post(SERPER_API_URL, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error calling Serper API: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Extract organic results
    results = []
    for item in data.get("organic", []):
        results.append({
            "title": item.get("title", ""),
            "url": item.get("link", ""),
            "snippet": item.get("snippet", ""),
            "position": item.get("position", 0)
        })
    
    # Include news results if available
    for item in data.get("news", []):
        results.append({
            "title": item.get("title", ""),
            "url": item.get("link", ""),
            "snippet": item.get("snippet", ""),
            "source": item.get("source", ""),
            "date": item.get("date", ""),
            "type": "news"
        })
    
    output = {
        "topic": topic,
        "total_results": len(results),
        "results": results
    }
    
    return output


def main():
    parser = argparse.ArgumentParser(
        description="Search for articles on a topic using Serper.dev"
    )
    parser.add_argument("topic", help="The topic to search for")
    parser.add_argument(
        "--count", "-c",
        type=int,
        default=10,
        help="Number of results to return (default: 10)"
    )
    parser.add_argument(
        "--output", "-o",
        default=".tmp/search_results.json",
        help="Output file path (default: .tmp/search_results.json)"
    )
    
    args = parser.parse_args()
    
    # Ensure output directory exists
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    print(f"Searching for: {args.topic}")
    results = search_topic(args.topic, args.count)
    
    # Save results
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"Found {results['total_results']} results")
    print(f"Results saved to: {output_path}")
    
    # Also print summary to stdout
    for i, r in enumerate(results["results"][:5], 1):
        print(f"  {i}. {r['title'][:60]}...")


if __name__ == "__main__":
    main()

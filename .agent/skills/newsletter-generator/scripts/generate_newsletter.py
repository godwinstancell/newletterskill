#!/usr/bin/env python3
"""
Generate a newsletter from scraped content using Google Gemini.
Synthesizes multiple sources into a cohesive, well-structured newsletter.
"""

import argparse
import json
import os
import sys
from pathlib import Path

from google import genai
from google.genai import types
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

# Newsletter templates for different styles
STYLE_PROMPTS = {
    "professional": "Write in a professional, informative tone suitable for a business audience.",
    "casual": "Write in a friendly, conversational tone that's easy to read.",
    "listicle": "Structure the content as a numbered list with clear, punchy points.",
    "longform": "Write in-depth with detailed analysis and comprehensive coverage."
}

LENGTH_TARGETS = {
    "short": 500,
    "medium": 1000,
    "long": 2000
}


def build_prompt(topic: str, content: list, style: str, length: str) -> str:
    """
    Build the prompt for Gemini to generate the newsletter.
    
    Args:
        topic: The newsletter topic
        content: List of scraped content dictionaries
        style: Writing style (professional, casual, listicle, longform)
        length: Target length (short, medium, long)
        
    Returns:
        Complete prompt string
    """
    style_instruction = STYLE_PROMPTS.get(style, STYLE_PROMPTS["professional"])
    word_target = LENGTH_TARGETS.get(length, LENGTH_TARGETS["medium"])
    
    # Compile source material
    source_text = ""
    sources = []
    for i, item in enumerate(content, 1):
        source_text += f"\n\n--- SOURCE {i}: {item['title']} ---\n"
        source_text += item['markdown'][:3000]  # Limit each source
        sources.append(f"[{i}] {item['title']} - {item['url']}")
    
    prompt = f"""You are an expert newsletter writer. Create a compelling newsletter about: "{topic}"

{style_instruction}

Target length: approximately {word_target} words.

Use the following source material to inform your writing. Synthesize the information - do NOT copy verbatim. Add your own insights and connections between the sources.

{source_text}

FORMAT REQUIREMENTS:
1. Start with a catchy, attention-grabbing headline (use # for H1)
2. Write a compelling introduction that hooks the reader
3. Organize into 3-5 clear sections with subheadings (use ## for H2)
4. Each section should provide valuable insights
5. End with a brief conclusion or call-to-action
6. Include a "Sources" section at the end citing all referenced material

SOURCES TO CITE:
{chr(10).join(sources)}

Write the newsletter in Markdown format. Make it engaging, informative, and valuable to readers.
"""
    
    return prompt


def generate_newsletter(
    topic: str,
    scraped_content_path: str,
    style: str = "professional",
    length: str = "medium"
) -> str:
    """
    Generate a newsletter using Gemini.
    
    Args:
        topic: The newsletter topic
        scraped_content_path: Path to scraped content JSON
        style: Writing style
        length: Target length
        
    Returns:
        Generated newsletter in Markdown format
    """
    if not GOOGLE_API_KEY:
        print("Error: GOOGLE_API_KEY not found in environment variables.", file=sys.stderr)
        print("Please add it to your .env file.", file=sys.stderr)
        sys.exit(1)
    
    # Load scraped content
    with open(scraped_content_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    content = data.get("content", [])
    if not content:
        print("Error: No scraped content available.", file=sys.stderr)
        sys.exit(1)
    
    print(f"Generating newsletter from {len(content)} sources...")
    
    # Configure Gemini 3.0 client
    client = genai.Client(api_key=GOOGLE_API_KEY)
    
    # Build prompt and generate
    prompt = build_prompt(topic, content, style, length)
    
    try:
        response = client.models.generate_content(
            model="gemini-3-pro-preview",
            contents=prompt
        )
        newsletter = response.text
    except Exception as e:
        print(f"Error generating newsletter: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Add metadata footer
    newsletter += f"\n\n---\n*Generated on {__import__('datetime').datetime.now().strftime('%Y-%m-%d')} | Topic: {topic} | Sources: {len(content)}*\n"
    
    return newsletter


def main():
    parser = argparse.ArgumentParser(
        description="Generate a newsletter from scraped content using Gemini"
    )
    parser.add_argument(
        "topic",
        help="The newsletter topic"
    )
    parser.add_argument(
        "--input", "-i",
        default=".tmp/scraped_content.json",
        help="Path to scraped content JSON (default: .tmp/scraped_content.json)"
    )
    parser.add_argument(
        "--output", "-o",
        default=".tmp/newsletter.md",
        help="Output file path (default: .tmp/newsletter.md)"
    )
    parser.add_argument(
        "--style", "-s",
        choices=["professional", "casual", "listicle", "longform"],
        default="professional",
        help="Writing style (default: professional)"
    )
    parser.add_argument(
        "--length", "-l",
        choices=["short", "medium", "long"],
        default="medium",
        help="Target length (default: medium)"
    )
    
    args = parser.parse_args()
    
    # Validate input file exists
    if not Path(args.input).exists():
        print(f"Error: File not found: {args.input}", file=sys.stderr)
        sys.exit(1)
    
    # Ensure output directory exists
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Generate newsletter
    newsletter = generate_newsletter(
        args.topic,
        args.input,
        args.style,
        args.length
    )
    
    # Save newsletter
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(newsletter)
    
    print(f"\n✓ Newsletter generated successfully!")
    print(f"  Output: {output_path}")
    print(f"  Word count: ~{len(newsletter.split())}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Add AI-generated images between newsletter sections using Gemini Imagen.
"""

import argparse
import os
import re
import sys
from pathlib import Path
from typing import List, Tuple

from google import genai
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")


def extract_sections(markdown: str) -> List[Tuple[int, str, str]]:
    """
    Extract section headings and their content from markdown.
    
    Returns:
        List of tuples: (line_number, heading_text, section_summary)
    """
    lines = markdown.split('\n')
    sections = []
    
    for i, line in enumerate(lines):
        # Match ## headings (H2)
        if line.startswith('## '):
            heading = line[3:].strip()
            
            # Get a summary from the next few lines for image context
            summary_lines = []
            for j in range(i + 1, min(i + 6, len(lines))):
                if lines[j].startswith('##') or lines[j].startswith('---'):
                    break
                if lines[j].strip():
                    summary_lines.append(lines[j].strip())
            
            summary = ' '.join(summary_lines)[:200]
            sections.append((i, heading, summary))
    
    return sections


def generate_image(prompt: str, output_path: Path) -> bool:
    """
    Generate an image using Gemini Nano Banana (gemini-2.5-flash-image).
    
    Args:
        prompt: Description for image generation
        output_path: Path to save the generated image
        
    Returns:
        True if successful, False otherwise
    """
    if not GOOGLE_API_KEY:
        print("Error: GOOGLE_API_KEY not found.", file=sys.stderr)
        return False
    
    try:
        client = genai.Client(api_key=GOOGLE_API_KEY)
        
        # Create a clean prompt for image generation
        image_prompt = f"Create a professional, editorial-style illustration for a newsletter section about: {prompt}. Clean, modern design suitable for a professional publication. No text overlays."
        
        # Use Nano Banana (gemini-2.5-flash-image) - matching official docs pattern
        response = client.models.generate_content(
            model="gemini-2.5-flash-image",
            contents=[image_prompt],
        )
        
        # Extract image from response using official pattern
        for part in response.parts:
            if part.text is not None:
                pass  # Skip text parts
            elif part.inline_data is not None:
                image = part.as_image()
                image.save(str(output_path))
                return True
        
        print(f"  No image in response for: {prompt[:50]}...")
        return False
            
    except Exception as e:
        print(f"  Image generation failed: {e}", file=sys.stderr)
        return False


def add_images_to_newsletter(newsletter_path: str, output_path: str = None) -> str:
    """
    Add generated images between sections of the newsletter.
    
    Args:
        newsletter_path: Path to the newsletter markdown file
        output_path: Path for output (defaults to overwriting input)
        
    Returns:
        Path to the updated newsletter
    """
    if output_path is None:
        output_path = newsletter_path
    
    # Read newsletter
    with open(newsletter_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Create images directory
    images_dir = Path('.tmp/images')
    images_dir.mkdir(parents=True, exist_ok=True)
    
    # Extract sections
    sections = extract_sections(content)
    print(f"Found {len(sections)} sections to illustrate")
    
    # Generate images for each section (skip first 2 and last section typically)
    lines = content.split('\n')
    insertions = []  # (line_number, image_markdown)
    
    for i, (line_num, heading, summary) in enumerate(sections):
        # Skip intro and sources sections
        if any(skip in heading.lower() for skip in ['source', 'bottom line', 'verdict', 'conclusion']):
            print(f"  Skipping: {heading}")
            continue
        
        print(f"[{i+1}/{len(sections)}] Generating image for: {heading[:40]}...")
        
        # Generate image
        image_filename = f"section_{i+1}_{re.sub(r'[^a-z0-9]', '_', heading.lower())[:30]}.png"
        image_path = images_dir / image_filename
        
        if generate_image(f"{heading}. {summary}", image_path):
            # Create relative path for markdown
            rel_path = f".tmp/images/{image_filename}"
            image_markdown = f"\n![{heading}]({rel_path})\n"
            insertions.append((line_num + 1, image_markdown))
            print(f"  ✓ Saved: {image_filename}")
    
    # Insert images (in reverse order to preserve line numbers)
    for line_num, image_md in reversed(insertions):
        lines.insert(line_num, image_md)
    
    # Write updated newsletter
    updated_content = '\n'.join(lines)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(updated_content)
    
    print(f"\n✓ Added {len(insertions)} images to newsletter")
    print(f"  Output: {output_path}")
    
    return output_path


def main():
    parser = argparse.ArgumentParser(
        description="Add AI-generated images between newsletter sections"
    )
    parser.add_argument(
        "newsletter",
        nargs='?',
        default=".tmp/newsletter.md",
        help="Path to newsletter markdown (default: .tmp/newsletter.md)"
    )
    parser.add_argument(
        "--output", "-o",
        help="Output path (defaults to overwriting input)"
    )
    parser.add_argument(
        "--max-images", "-m",
        type=int,
        default=5,
        help="Maximum number of images to generate (default: 5)"
    )
    
    args = parser.parse_args()
    
    if not Path(args.newsletter).exists():
        print(f"Error: Newsletter not found: {args.newsletter}", file=sys.stderr)
        sys.exit(1)
    
    add_images_to_newsletter(args.newsletter, args.output)


if __name__ == "__main__":
    main()

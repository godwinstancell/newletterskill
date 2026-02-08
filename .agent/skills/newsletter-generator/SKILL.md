---
name: newsletter-generator
description: Generate a researched newsletter from a topic or description using web search and content extraction
---

# Newsletter Generator Skill

## Goal

Generate a complete, well-researched markdown newsletter from a user-provided topic or description. The newsletter should be informative, engaging, cite sources, and optionally include AI-generated images and publish to Google Docs.

## Instructions

### Step 1: Gather Input

Collect:
- **Topic**: The main subject (e.g., "top 5 AI developments in 2025")
- **Style** (optional): formal, casual, listicle, long-form (default: professional)
- **Length** (optional): short (500 words), medium (1000 words), long (2000+ words) (default: medium)
- **Add images** (optional): Generate AI images for sections (default: no)
- **Publish to Docs** (optional): Auto-publish to Google Docs (default: no)

### Step 2: Search for Sources

```bash
python3 .agent/skills/newsletter-generator/scripts/search_topic.py "<topic>" --count 10
```

### Step 3: Extract Content

```bash
python3 .agent/skills/newsletter-generator/scripts/scrape_content.py .tmp/search_results.json
```

### Step 4: Generate Newsletter

```bash
python3 .agent/skills/newsletter-generator/scripts/generate_newsletter.py "<topic>" --style <style> --length <length>
```

### Step 5: Add Images (Optional)

```bash
python3 .agent/skills/newsletter-generator/scripts/add_section_images.py .tmp/newsletter.md
```

Generates AI images using Gemini Imagen and inserts them between sections.

### Step 6: Publish to Google Docs (Optional)

```bash
python3 .agent/skills/newsletter-generator/scripts/publish_to_gdocs.py .tmp/newsletter.md
```

Creates a new Google Doc with the newsletter content. First run will prompt for OAuth authorization.

---

## Tools/Scripts

| Script | Purpose | Output |
|--------|---------|--------|
| `search_topic.py` | Search Serper.dev | `.tmp/search_results.json` |
| `scrape_content.py` | Extract via Firecrawl | `.tmp/scraped_content.json` |
| `generate_newsletter.py` | Synthesize with Gemini 3 | `.tmp/newsletter.md` |
| `add_section_images.py` | Generate section images | `.tmp/images/` |
| `publish_to_gdocs.py` | Publish to Google Docs | Google Docs URL |

---

## Failure Modes

| Error | Fix |
|-------|-----|
| `SERPER_API_KEY not found` | Add to `.env` |
| `FIRECRAWL_API_KEY not found` | Add to `.env` |
| `No credentials found` | Add `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` to `.env` |
| `Image generation failed` | Check GOOGLE_API_KEY has Imagen access |

---

## Definition of Done

- [ ] Newsletter has compelling headline and intro
- [ ] 3-5 substantive sections with insights
- [ ] Sources cited with URLs
- [ ] Images added between sections (if requested)
- [ ] Published to Google Docs (if requested)

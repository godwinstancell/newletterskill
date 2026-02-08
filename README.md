# Newsletter Automation

AI-powered newsletter generator that researches topics, scrapes content, and publishes to Google Docs with embedded images.

## Features

- 🔍 **Topic Research** - Uses Serper.dev to find relevant sources
- 📝 **Content Scraping** - Extracts content using Firecrawl API
- ✨ **AI Generation** - Creates polished newsletters with Gemini AI
- 🖼️ **Image Generation** - Adds AI-generated section images (Nano Banana)
- 📄 **Google Docs Publishing** - Publishes directly to Google Docs with images

## Setup

1. Clone this repository
2. Copy `.env.example` to `.env`
3. Fill in your API keys:
   - [Serper.dev](https://serper.dev) - for search
   - [Firecrawl](https://firecrawl.dev) - for scraping
   - [Google AI Studio](https://aistudio.google.com/apikey) - for Gemini AI
4. Install dependencies:
   ```bash
   pip install -r .agent/skills/newsletter-generator/requirements.txt
   ```

## Usage

### Generate a Newsletter

```bash
# 1. Research topic
python3 .agent/skills/newsletter-generator/scripts/search_topic.py "your topic"

# 2. Scrape content
python3 .agent/skills/newsletter-generator/scripts/scrape_content.py .tmp/search_results.json

# 3. Generate newsletter
python3 .agent/skills/newsletter-generator/scripts/generate_newsletter.py "your topic" --input .tmp/scraped_content.json

# 4. Publish to Google Docs (optional)
python3 .agent/skills/newsletter-generator/scripts/publish_to_gdocs.py .tmp/newsletter.md
```

## Project Structure

```
.agent/skills/newsletter-generator/
├── SKILL.md              # Skill documentation
├── requirements.txt      # Python dependencies
└── scripts/
    ├── search_topic.py       # Topic research
    ├── scrape_content.py     # Content extraction
    ├── generate_newsletter.py # Newsletter generation
    ├── add_section_images.py  # Image generation
    └── publish_to_gdocs.py    # Google Docs publishing
```

## License

MIT

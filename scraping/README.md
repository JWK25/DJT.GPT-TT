# DraftKings Batch Web Scraping with Tinyfish

This directory contains configuration and scripts for batch extracting content from DraftKings domains using the Tinyfish API.

## Setup

### 1. Add Tinyfish MCP Server

```bash
claude mcp add --transport http tinyfish https://agent.tinyfish.ai/mcp
```

### 2. Configure API Key

The API key is stored securely in `.env` (not committed to git):

```bash
TINYFISH_API_KEY=sk-tinyfish-fsIIGw3TUw5jon-2XY_mYK4kZ3oWUa3k
```

### 3. Batch Configuration

All URLs to scrape are defined in `draftkings-batch-config.json`:
- 15 DraftKings domains
- Multiple page types (FAQ, Support, Terms, VIP, etc.)
- Configured for markdown extraction with metadata

## Files

- `draftkings-batch-config.json` - Batch configuration with all URLs
- `tinyfish_batch_scraper.py` - Python scraper using HTTP API
- `tinyfish_mcp_scraper.py` - MCP-based scraper (recommended)
- `output/` - Results directory (timestamped JSON files)

## Running the Scraper

### Option 1: Using MCP Server (Recommended)

```bash
python3 tinyfish_mcp_scraper.py
```

### Option 2: Using Direct HTTP API

```bash
python3 tinyfish_batch_scraper.py
```

## Output

Results are saved to `output/draftkings_scrape_YYYYMMDD_HHMMSS.json` with:
- URL and page type info
- Status (success/error)
- Extracted content (on success)
- Error details (on failure)

## Troubleshooting

### 403 Forbidden Error
- Verify API key is correct in `.env`
- Check Tinyfish MCP server is properly registered
- Use MCP-based scraper instead of direct HTTP

### Connection Issues
- Ensure outbound HTTPS is allowed
- Verify Tinyfish service is accessible
- Check network policy settings

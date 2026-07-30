# SabayNews Scraper

A Selenium-based web scraper for [Sabay News](https://news.sabay.com.kh) that extracts news articles by topic and date range, filters out ads and unrelated content, and outputs clean markdown.

## Features

- **Topic-based scraping** — works with any topic (`/topics/sport`, `/topics/technology`, `/topics/life`, etc.)
- **Date range filter** — scrape only articles published within a specific window
- **Ad/content filtering** — automatically removes ads (ពាណិជ្ជកម្ម), sidebar widgets, iframes, scripts, and other unrelated elements
- **Metadata extraction** — title, URL, published date, author, tags
- **Markdown output** — clean, readable markdown suitable for archiving or further processing

## Requirements

- **Python** 3.9+
- **Google Chrome** (or Chromium) installed on your system
- Internet connection

## Environment Setup

### macOS

```bash
# 1. Install Python (if not installed)
brew install python

# 2. Install Google Chrome (if not installed)
brew install --cask google-chrome

# 3. Clone the repo and enter the directory
git clone <your-repo-url>
cd web-scraping

# 4. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate

# 5. Install dependencies
pip install selenium beautifulsoup4 requests webdriver-manager
```

### Windows (PowerShell)

```powershell
# 1. Install Python from https://www.python.org/downloads/
#    Make sure to check "Add Python to PATH" during installation

# 2. Install Google Chrome from https://www.google.com/chrome/

# 3. Clone the repo and enter the directory
git clone <your-repo-url>
cd web-scraping

# 4. Create and activate a virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# 5. Install dependencies
pip install selenium beautifulsoup4 requests webdriver-manager
```

> **Note for Windows**: If you get a script execution policy error when activating the venv, run PowerShell as Administrator and execute `Set-ExecutionPolicy RemoteSigned -Scope CurrentUser`, then try again.

### Linux (Ubuntu/Debian)

```bash
# 1. Install Python and Chrome
sudo apt update
sudo apt install python3 python3-venv python3-pip
wget -q -O - https://dl.google.com/linux/linux_signing_key.pub | sudo apt-key add -
sudo sh -c 'echo "deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main" >> /etc/apt/sources.list.d/google-chrome.list'
sudo apt update
sudo apt install google-chrome-stable

# 2. Clone, venv, install
git clone <your-repo-url>
cd web-scraping
python3 -m venv venv
source venv/bin/activate
pip install selenium beautifulsoup4 requests webdriver-manager
```

## Usage

### Basic usage

```bash
# Activate virtual environment first
source venv/bin/activate   # macOS / Linux
.\venv\Scripts\Activate     # Windows (Cmd)
.\venv\Scripts\Activate.ps1 # Windows (PowerShell)

# Scrape today's sport articles
python sabay_scraper.py sport

# Scrape with date range
python sabay_scraper.py sport --from-date 2026-07-10 --to-date 2026-07-20

# Save output to a file
python sabay_scraper.py technology --from-date 2026-07-01 --to-date 2026-07-30 --output tech_articles.md
```

### All options

| Argument | Short | Description |
|---|---|---|
| `topic` | (positional) | Topic slug — `sport`, `entertainment`, `technology`, `life`, etc. |
| `--from-date` | `-f` | Start date in `YYYY-MM-DD` format |
| `--to-date` | `-t` | End date in `YYYY-MM-DD` format |
| `--output` | `-o` | Output markdown file path (prints to stdout if omitted) |
| `--visible` | `-v` | Run browser visibly (not headless) — useful for debugging |

### Examples

```bash
# Single day — sport
python sabay_scraper.py sport -f 2026-07-20 -t 2026-07-20 -o sport_july20.md

# Week range — entertainment
python sabay_scraper.py entertainment -f 2026-07-01 -t 2026-07-07 -o entertainment_week1.md

# All available articles (no date filter) — life
python sabay_scraper.py life -o all_life_articles.md

# View output in terminal instead of saving
python sabay_scraper.py technology -f 2026-05-01 -t 2026-05-31

# Debug mode — watch browser navigate in real time
python sabay_scraper.py sport -f 2026-07-20 -t 2026-07-20 -v
```

## Available Topics

| Slug | Khmer | URL |
|---|---|---|
| `entertainment` | កម្សាន្ត | `/topics/entertainment` |
| `technology` | បច្ចេកវិទ្យា | `/topics/technology` |
| `life` | ជីវិតនិងសង្គម | `/topics/life` |
| `sport` | កីឡា | `/topics/sport` |

## Output Format

Each article is formatted as:

```markdown
# Article Title

> **URL**: https://news.sabay.com.kh/article/123456
> **Date**: 2026-07-20 07:42:08
> **Author**: តារា
> **Tags**: tag1, tag2, tag3

---

Full article text goes here...

Paragraph 2 continues...

---

```

Articles are separated by `---` dividers when multiple are scraped.

## How It Works

1. **Metadata collection** — loads the topic page and paginates via Sabay's AJAX endpoint (`/ajax/topics/{topic}/{page}`) to collect article URLs, titles, and dates. Date filtering happens at this stage to avoid unnecessary page loads.
2. **Article scraping** — for each matching article, Selenium opens the page, waits for the content to render, and extracts the title, author, tags, and body paragraphs.
3. **Ad/boilerplate removal** — elements matching ad containers (`ad-wrapper`, `ads_items`, `category_bottom_ads`), iframes, scripts, and source/attribution lines are stripped from the content.
4. **Markdown output** — clean markdown is assembled with metadata in blockquotes and body text as plain paragraphs.

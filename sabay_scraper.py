#!/usr/bin/env python3
"""
SabayNews Selenium Scraper
Usage:
    python sabay_scraper.py sport --from-date 2026-07-01 --to-date 2026-07-30
    python sabay_scraper.py entertainment --from-date 2026-07-15 --to-date 2026-07-20 --output articles.md
"""

import argparse
import re
import sys
from datetime import datetime

import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

BASE_URL = "https://news.sabay.com.kh"
TOPIC_URL = f"{BASE_URL}/topics/{{topic}}"
AJAX_URL = f"{BASE_URL}/ajax/topics/{{topic}}/{{page}}"

SELENIUM_TIMEOUT = 15


def setup_driver(headless: bool = True) -> webdriver.Chrome:
    opts = Options()
    if headless:
        opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--disable-gpu")
    opts.add_argument(
        "user-agent=Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36"
    )
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=opts)
    return driver


def get_article_meta_from_page(page_source: str):
    soup = BeautifulSoup(page_source, "html.parser")
    items = soup.select("div.list-items div.list-item.item")
    results = []
    for item in items:
        a = item.find("a")
        if not a:
            continue
        url = a.get("href", "").split("#")[0]

        date_span = item.select_one("span.pub-date")
        date_str = ""
        if date_span:
            date_str = (date_span.get("date") or date_span.get_text(strip=True)).strip()

        title_el = item.select_one("div.title")
        title = title_el.get_text(strip=True) if title_el else ""

        results.append({"url": url, "date": date_str, "title": title})
    return results


def load_articles_meta(headless_driver, topic: str, from_date: str, to_date: str):
    from_dt = datetime.strptime(from_date, "%Y-%m-%d") if from_date else None
    to_dt = datetime.strptime(to_date, "%Y-%m-%d") if to_date else None

    headless_driver.get(TOPIC_URL.format(topic=topic))
    WebDriverWait(headless_driver, SELENIUM_TIMEOUT).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "div.list-items"))
    )

    seen_urls = set()
    all_articles = []
    page = 2

    def filter_append(items):
        for a in items:
            if a["url"] not in seen_urls:
                seen_urls.add(a["url"])
                if not from_dt or not to_dt:
                    all_articles.append(a)
                else:
                    try:
                        ad = datetime.strptime(a["date"][:10], "%Y-%m-%d") if a["date"] else None
                    except (ValueError, IndexError):
                        ad = None
                    if ad and from_dt <= ad <= to_dt:
                        all_articles.append(a)

    initial = get_article_meta_from_page(headless_driver.page_source)
    filter_append(initial)

    while True:
        ajax_url = AJAX_URL.format(topic=topic, page=page)
        try:
            resp = requests.get(ajax_url, timeout=10,
                                headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/149.0.0.0"})
            if resp.status_code != 200 or not resp.text.strip():
                break
            page_articles = get_article_meta_from_page(resp.text)
            if not page_articles:
                break
            filter_append(page_articles)
            page += 1
        except requests.RequestException:
            break

    return all_articles


def scrape_article(driver: webdriver.Chrome, url: str, meta_date: str = ""):
    driver.get(url)
    WebDriverWait(driver, SELENIUM_TIMEOUT).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "div.detail.content-detail"))
    )

    soup = BeautifulSoup(driver.page_source, "html.parser")

    title_el = soup.select_one("div.title.detail")
    title = title_el.get_text(strip=True) if title_el else ""

    pub_date = meta_date

    author_el = soup.select_one("div.author")
    author = ""
    if author_el:
        raw = author_el.get_text(strip=True)
        author = re.sub(r"^(ដោយ[៖:]|ដោយ)\s*", "", raw)

    content_el = soup.select_one("div.detail.content-detail")
    content_html = ""
    if content_el:
        for tag in content_el.find_all(["iframe", "script", "style"]):
            tag.decompose()
        for cls in ["ad-wrapper", "ads_items", "category_bottom_ads", "advertise-title"]:
            for el in content_el.find_all(class_=lambda c: c and cls in " ".join(c) if c else False):
                el.decompose()
        content_html = str(content_el)

    content_md = ""

    content_soup = BeautifulSoup(content_html, "html.parser")
    paragraphs = content_soup.find_all("p")
    for p in paragraphs:
        text = p.get_text(strip=True)
        if not text:
            continue

        if re.match(r'^(ប្រភព[៖:]|ដោយ[៖:])', text):
            continue
        img = p.find("img")
        if img:
            content_md += f"![image]({img.get('src', '')})\n\n"
        content_md += text + "\n\n"

    tags_el = soup.select_one("div.post_tags")
    tags = [a.get_text(strip=True) for a in tags_el.find_all("a")] if tags_el else []

    source_text = ""

    return {
        "title": title,
        "url": url,
        "date": pub_date,
        "author": author,
        "tags": tags,
        "content_md": content_md.strip(),
        "source": source_text,
    }


def format_article_md(article: dict) -> str:
    lines = [f"# {article['title']}", "",
             f"> **URL**: {article['url']}",
             f"> **Date**: {article['date']}"]
    if article["author"]:
        lines.append(f"> **Author**: {article['author']}")
    if article["tags"]:
        lines.append(f"> **Tags**: {', '.join(article['tags'])}")
    if article["source"]:
        lines.append(f"> **Source**: {article['source']}")
    lines += ["", "---", "", article["content_md"], "", "---", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Scrape SabayNews articles into markdown")
    parser.add_argument("topic", help="Topic slug (e.g., sport, entertainment, technology, life)")
    parser.add_argument("--from-date", "-f", default="", help="Start date YYYY-MM-DD")
    parser.add_argument("--to-date", "-t", default="", help="End date YYYY-MM-DD")
    parser.add_argument("--output", "-o", default="", help="Output markdown file")
    parser.add_argument("--visible", "-v", action="store_true", help="Show browser window")
    args = parser.parse_args()

    topic = args.topic.strip("/")
    from_date = args.from_date
    to_date = args.to_date

    print(f"[*] Topic: {topic}", file=sys.stderr)
    if from_date:
        print(f"[*] Date range: {from_date} -> {to_date or 'now'}", file=sys.stderr)

    driver = setup_driver(headless=not args.visible)

    try:
        print("[*] Collecting article links...", file=sys.stderr)
        articles_meta = load_articles_meta(driver, topic, from_date, to_date)
        print(f"[+] Found {len(articles_meta)} articles in range", file=sys.stderr)

        all_md = []
        for i, meta in enumerate(articles_meta, 1):
            print(f"    [{i}/{len(articles_meta)}] {meta['title'][:55]}...", file=sys.stderr)
            try:
                article = scrape_article(driver, meta["url"], meta["date"])
                all_md.append(format_article_md(article))
            except Exception as e:
                print(f"    [!] FAILED: {meta['url']} - {e}", file=sys.stderr)
                continue

        output = "\n\n".join(all_md)

        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(output)
            print(f"[+] Saved to {args.output}", file=sys.stderr)
        else:
            print(output)

    finally:
        driver.quit()


if __name__ == "__main__":
    main()

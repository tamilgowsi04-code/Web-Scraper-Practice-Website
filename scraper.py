"""
Web Scraper for Practice Website (quotes.toscrape.com)
Scrapes quotes, authors, and tags across all pages using requests and BeautifulSoup,
cleans the data, saves it to a CSV file, and prints 3 summary facts.
"""

from collections import Counter
import csv
import time
from typing import Dict, List
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://quotes.toscrape.com/"
OUTPUT_CSV = "quotes.csv"
REQUEST_DELAY_SECONDS = 0.5
REQUEST_TIMEOUT_SECONDS = 15


def fetch_page(url: str, session: requests.Session) -> str:
    """
    Fetch HTML content for a given URL.

    Args:
        url (str): The page URL to request.
        session (requests.Session): Active HTTP session.

    Returns:
        str: Raw HTML content of the page.
    """
    response = session.get(url, timeout=REQUEST_TIMEOUT_SECONDS)
    response.raise_for_status()
    return response.text


def parse_quotes(html: str) -> List[Dict[str, str]]:
    """
    Extract quote text, author, and tags from a single page's HTML.

    Args:
        html (str): HTML markup of a quotes.toscrape.com page.

    Returns:
        List[Dict[str, str]]: Cleaned quote records.
    """
    soup = BeautifulSoup(html, "html.parser")
    records: List[Dict[str, str]] = []

    for quote_block in soup.select("div.quote"):
        text_el = quote_block.select_one("span.text")
        author_el = quote_block.select_one("small.author")
        tag_els = quote_block.select("div.tags a.tag")

        if not text_el or not author_el:
            continue

        # Clean whitespace and outer curly/straight quotes
        quote_text = text_el.get_text(strip=True).strip("“”\"'")
        author = author_el.get_text(strip=True)
        tags = ", ".join(tag.get_text(strip=True) for tag in tag_els)

        records.append({
            "quote": quote_text,
            "author": author,
            "tags": tags,
        })

    return records


def get_next_page_url(html: str, current_url: str) -> str:
    """
    Find the URL of the next page by following the 'Next' link, if present.

    Returns:
        str: Absolute URL for the next page, or empty string if on the last page.
    """
    soup = BeautifulSoup(html, "html.parser")
    next_link = soup.select_one("li.next a")
    if next_link and next_link.get("href"):
        return urljoin(current_url, next_link["href"])
    return ""


def scrape_all_quotes(start_url: str = BASE_URL, delay: float = REQUEST_DELAY_SECONDS) -> List[Dict[str, str]]:
    """
    Crawl all pages starting from start_url and collect every quote record.
    """
    all_quotes: List[Dict[str, str]] = []
    current_url = start_url
    page_num = 1

    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; InternshipPracticeScraper/1.0)"
    }

    with requests.Session() as session:
        session.headers.update(headers)

        while current_url:
            print(f"Scraping page {page_num}: {current_url}")
            try:
                html = fetch_page(current_url, session)
            except requests.RequestException as err:
                print(f"Error fetching {current_url}: {err}")
                break

            page_quotes = parse_quotes(html)
            all_quotes.extend(page_quotes)
            print(f"  -> Found {len(page_quotes)} quotes")

            current_url = get_next_page_url(html, current_url)
            if current_url:
                page_num += 1
                time.sleep(delay)

    return all_quotes


def save_to_csv(records: List[Dict[str, str]], filepath: str = OUTPUT_CSV) -> None:
    """
    Save cleaned quote records to a CSV file.
    """
    fieldnames = ["quote", "author", "tags"]
    with open(filepath, "w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)


def print_summary_facts(records: List[Dict[str, str]]) -> None:
    """
    Print 3 insightful facts computed from the scraped dataset.
    """
    if not records:
        print("No data collected to analyze.")
        return

    author_counts = Counter(row["author"] for row in records)
    top_author, top_author_count = author_counts.most_common(1)[0]

    tag_counts = Counter()
    for row in records:
        if row["tags"]:
            for tag in row["tags"].split(","):
                cleaned_tag = tag.strip()
                if cleaned_tag:
                    tag_counts[cleaned_tag] += 1
    top_tag, top_tag_count = tag_counts.most_common(1)[0]

    avg_length = sum(len(row["quote"]) for row in records) / len(records)

    print("\n" + "=" * 50)
    print("         3 FACTS FROM THE SCRAPED DATA")
    print("=" * 50)
    print(f"1. Total quotes scraped : {len(records)} quotes from {len(author_counts)} unique authors")
    print(f"2. Most common author   : {top_author} ({top_author_count} quotes)")
    print(f"3. Most popular tag     : '{top_tag}' ({top_tag_count} uses)")
    print(f"   (Avg. quote length   : {avg_length:.1f} characters)")
    print("=" * 50)


def main() -> None:
    """Run the web scraper end-to-end."""
    print("Starting scrape of quotes.toscrape.com...")
    quotes = scrape_all_quotes(BASE_URL, delay=REQUEST_DELAY_SECONDS)

    if quotes:
        save_to_csv(quotes, OUTPUT_CSV)
        print(f"\nSaved {len(quotes)} cleaned records to '{OUTPUT_CSV}'.")
        print_summary_facts(quotes)
    else:
        print("No quotes were scraped. Please check your internet connection.")


if __name__ == "__main__":
    main()

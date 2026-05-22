import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import csv
import time

BASE_URL = "https://www.thesiliconforest.com/oregon-tech-companies"

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}

visited_pages = set()
companies = []


def get_soup(url):
    response = requests.get(url, headers=HEADERS, timeout=30)
    response.raise_for_status()
    return BeautifulSoup(response.text, "html.parser")


def find_career_link(company_url):
    """
    Try common career page paths first.
    """
    possible_paths = [
        "/careers",
        "/jobs",
        "/company/careers",
        "/about/careers",
        "/join-us",
        "/careers/",
        "/jobs/",
    ]

    for path in possible_paths:
        try:
            test_url = urljoin(company_url, path)
            r = requests.get(test_url, headers=HEADERS, timeout=15)

            if r.status_code == 200:
                return test_url

        except Exception:
            continue

    return company_url


def scrape_company_directory(page_url):
    print(f"Scraping: {page_url}")

    soup = get_soup(page_url)

    visited_pages.add(page_url)

    # Find company links
    company_links = soup.select("a")

    for link in company_links:
        href = link.get("href")
        text = link.get_text(strip=True)

        if not href or not text:
            continue

        # Skip internal anchors and social links
        if href.startswith("#"):
            continue

        # Look for likely company profile pages
        if "/companies/" in href or "/company/" in href:
            full_url = urljoin(page_url, href)

            # Avoid duplicates
            if any(c["company_url"] == full_url for c in companies):
                continue

            companies.append({
                "name": text,
                "company_url": full_url,
                "career_url": ""
            })

    # Find next page
    next_link = soup.find("a", string=lambda s: s and "Next" in s)

    if next_link:
        next_href = next_link.get("href")

        if next_href:
            next_url = urljoin(page_url, next_href)

            if next_url not in visited_pages:
                time.sleep(1)
                scrape_company_directory(next_url)


def enrich_career_links():
    for company in companies:
        print(f"Finding careers page for {company['name']}")

        try:
            # Load company profile page
            soup = get_soup(company["company_url"])

            external_links = soup.find_all("a", href=True)

            company_site = None

            # Find external website
            for a in external_links:
                href = a["href"]

                if href.startswith("http") and "thesiliconforest.com" not in href:
                    company_site = href
                    break

            if company_site:
                career_url = find_career_link(company_site)
                company["career_url"] = career_url
            else:
                company["career_url"] = company["company_url"]

        except Exception as e:
            print(f"Error processing {company['name']}: {e}")
            company["career_url"] = ""

        time.sleep(1)


def save_to_csv(filename="oregon_tech_company_careers.csv"):
    with open(filename, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(
            csvfile,
            fieldnames=["name", "company_url", "career_url"]
        )

        writer.writeheader()

        for company in companies:
            writer.writerow(company)

    print(f"Saved {len(companies)} companies to {filename}")
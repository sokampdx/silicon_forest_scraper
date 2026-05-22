
from silicon_forest_scraper.scraper import *


if __name__ == "__main__":
    scrape_company_directory(BASE_URL)

    print(f"Found {len(companies)} companies")

    enrich_career_links()

    save_to_csv()

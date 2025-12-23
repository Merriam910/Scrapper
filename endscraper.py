import requests
from bs4 import BeautifulSoup
import pandas as pd

# ===== SETTINGS =====
input_file ="companies.csv"      # Your list of URLs (one per line)
output_file = "uppervillage_businesses.csv"
# =====================


def scrape_uppervillage(url):
    try:
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")

        # Default placeholders
        data = {
            "URL": url,
            "Phone": "-",
            "Email": "-",
            "Website": "-"
        }

        # Find the main contact div
        contact_div = soup.find("div", id="uppervillage-listing-single-contact")
        if not contact_div:
            return data  # If not found, return defaults

        # Phone
        phone_div = contact_div.find("div", {"data-name": "entity_field_field_phone"})
        if phone_div and phone_div.a:
            data["Phone"] = phone_div.a.get_text(strip=True)

        # Email
        email_div = contact_div.find("div", {"data-name": "entity_field_field_email"})
        if email_div and email_div.a:
            data["Email"] = email_div.a.get_text(strip=True)

        # Website
        website_div = contact_div.find("div", {"data-name": "entity_field_field_website"})
        if website_div and website_div.a:
            data["Website"] = website_div.a.get_text(strip=True)

        return data

    except Exception as e:
        print(f"❌ Error scraping {url}: {e}")
        return {"URL": url, "Phone": "-", "Email": "-", "Website": "-"}


def main():
    # Read URLs from file
    with open(input_file, "r", encoding="utf-8") as f:
        urls = [line.strip() for line in f if line.strip()]

    print(f"🔍 Found {len(urls)} URLs to scrape...")

    results = []
    for i, link in enumerate(urls, start=1):
        print(f"({i}/{len(urls)}) Scraping: {link}")
        results.append(scrape_uppervillage(link))

    # Save to CSV
    df = pd.DataFrame(results)
    df.to_csv(output_file, index=False)
    print(f"\n✅ Done! Results saved in '{output_file}'")


if __name__ == "__main__":
    main()

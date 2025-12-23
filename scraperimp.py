import requests
from bs4 import BeautifulSoup
import re
import pandas as pd
import time
from urllib.parse import urljoin
import sys

# Input & Output
INPUT_FILE = "companies.csv"  # must have a column 'Website'
OUTPUT_FILE = "companies_with_contacts.csv"

df = pd.read_csv(INPUT_FILE)

# Regex patterns
email_pattern = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
phone_pattern = re.compile(r"(\+?\d[\d\s().-]{8,}\d)")

# Filters
bad_keywords = ["wixpress", "sentry", "example.com", "domain.com"]
bad_extensions = [".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp"]

# Keywords for links that may contain contact info
CONTACT_KEYWORDS = [
    "contact", "about", "privacy", "support", "help", "customer",
    "service", "legal", "team", "staff", "company", "who-we-are",
    "leadership", "our-story", "get-in-touch", "feedback", "location",
    "find-us", "connect", "call", "terms", "policy"
]

def clean_emails(emails):
    valid = []
    for email in emails:
        email_lower = email.lower()
        if any(ext in email_lower for ext in bad_extensions):
            continue
        if any(bad in email_lower for bad in bad_keywords):
            continue
        valid.append(email)
    return list(set(valid))

def scrape_page(page_url, collected_emails, collected_phones, max_email=1, max_phone=1):
    try:
        response = requests.get(page_url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
        text = response.text
        soup = BeautifulSoup(text, "html.parser")

        # Extract emails
        if len(collected_emails) < max_email:
            raw_emails = email_pattern.findall(text)
            for em in clean_emails(raw_emails):
                collected_emails.add(em)
                if len(collected_emails) >= max_email:
                    break

        # Extract phones
        if len(collected_phones) < max_phone:
            raw_phones = phone_pattern.findall(text)
            for ph in raw_phones:
                ph_clean = re.sub(r"[()\s.-]", "", ph)
                if len(ph_clean) >= 10:
                    collected_phones.add(ph)
                    if len(collected_phones) >= max_phone:
                        break

        # JSON-LD scripts
        if len(collected_emails) < max_email:
            for script in soup.find_all("script", type="application/ld+json"):
                raw = script.get_text()
                raw_emails = email_pattern.findall(raw)
                for em in clean_emails(raw_emails):
                    collected_emails.add(em)
                    if len(collected_emails) >= max_email:
                        break

        # Find more candidate links
        links = []
        for a in soup.find_all("a", href=True):
            href = a["href"].lower()
            if any(kw in href for kw in CONTACT_KEYWORDS):
                links.append(urljoin(page_url, href))

        return links
    except Exception:
        return []

def extract_contacts(url, max_email=1, max_phone=1):
    collected_emails = set()
    collected_phones = set()
    visited = set()

    to_visit = [url]

    # Crawl a few levels (homepage + important subpages)
    for _ in range(2):  # 2 levels deep
        new_links = []
        for link in to_visit:
            if link in visited or (len(collected_emails) >= max_email and len(collected_phones) >= max_phone):
                continue
            visited.add(link)
            more_links = scrape_page(link, collected_emails, collected_phones, max_email=max_email, max_phone=max_phone)
            new_links.extend(more_links)
        to_visit = new_links
        if len(collected_emails) >= max_email and len(collected_phones) >= max_phone:
            break

    return {
        "Emails": next(iter(collected_emails)) if collected_emails else "-",
        "Phones": next(iter(collected_phones)) if collected_phones else "-"
    }

results = []
total = len(df)

for idx in df.index:
    site = str(df.at[idx, "Website"]).strip()

    if site == "-" or not site or site.lower() == "nan":
        results.append({"Website": "-", "Emails": "-", "Phones": "-"})
    else:
        # ✅ Fix: Add https:// if missing
        if not site.startswith("http://") and not site.startswith("https://"):
            site = "https://" + site

        contacts = extract_contacts(site, max_email=1, max_phone=1)
        results.append({
            "Website": df.at[idx, "Website"],  # keep original format in output
            "Emails": contacts["Emails"],
            "Phones": contacts["Phones"]
        })

    # Live progress counter
    sys.stdout.write(f"\rProcessed {idx+1}/{total} companies...")
    sys.stdout.flush()
    time.sleep(1)

print("\n✅ Done! Saving results...")
out_df = pd.DataFrame(results)
out_df.to_csv(OUTPUT_FILE, index=False)
print(f"Contacts saved in {OUTPUT_FILE}")

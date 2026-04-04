import pandas as pd
import requests
import time
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

HEADERS_LIST = [
    {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"},
    {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"},
    {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"},
]

def make_session():
    session = requests.Session()
    retry = Retry(total=3, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.mount("http://",  HTTPAdapter(max_retries=retry))
    return session

def extract_meta(soup, *name_variants):
    for name in name_variants:
        tag = soup.find("meta", {"name": name})
        if tag and tag.get("content"):
            return tag.get("content")
    return ""

def scrape(url, session, counter):
    print(f"{counter} | {url}")
    for i, headers in enumerate(HEADERS_LIST):
        try:
            response = session.get(url, headers=headers, timeout=17)
            if response.status_code == 200:
                soup = BeautifulSoup(response.text, "html.parser")
                title    = soup.find("title").get_text(strip=True) if soup.find("title") else ""
                keywords = extract_meta(soup, "keywords", "Keywords")
                desc     = extract_meta(soup, "description", "Description")
                result   = " ".join(filter(None, [title, keywords, desc]))
                print(result)
                time.sleep(2)
                return result if result.strip() else "-1"
            elif response.status_code == 403 and i < len(HEADERS_LIST) - 1:
                time.sleep(2)
                continue  # try next user agent
            else:
                return "-1"
        except Exception:
            time.sleep(2)
    return "-1"

def main():
    df = pd.read_csv("C:/Users/shrey/OneDrive/Documents/Models_Website_classification/start_2026/cleaned_urls/travel_urls(cleaned).csv", names=["url"])
    df=df[350:650]

    session = make_session()
    results = []
    for i, url in enumerate(df["url"], 1):
        results.append(scrape(url, session, i))

    df["text"] = results
    df.to_csv("C:/Users/shrey/OneDrive/Documents/Models_Website_classification/start_2026/cleaned_urls/scraped_data/travel_urls(scraped)(350-700).csv", index=False)
    success = sum(1 for r in results if r != "-1")
    print(f"\nDone: {success}/{len(results)} successful")

if __name__ == "__main__":
    main()
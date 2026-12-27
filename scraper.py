import os
import re
import json
import datetime
import urllib.request
from urllib.parse import urljoin
from bs4 import BeautifulSoup

APPS_SCRIPT_URL = os.environ.get("APPS_SCRIPT_URL", "")
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def fetch_html(url, encoding="utf-8"):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as resp:
        raw = resp.read()
        return raw.decode(encoding, errors="ignore")

def parse_tr_date(text):
    m = re.search(r"(\d{2})[./-](\d{2})[./-](\d{4})", text)
    if not m:
        return ""
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"

def scrape_memurlar_net():
    base_url = "https://ilan.memurlar.net"
    urls = [
        f"{base_url}/kategori/2/memur-alimlari.aspx",
        f"{base_url}/kategori/10/isci-alimlari.aspx",
        f"{base_url}/kategori/3/sozlesmeli-personel.aspx"
    ]
    keywords = [
        "lise", "ortaöğretim", "destek", "temizlik", "şoför", "güvenlik",
        "işçi", "personel", "memur", "sözleşmeli", "bilişim", "alım"
    ]
    items = []
    seen_links = set()

    for page_url in urls:
        try:
            html = fetch_html(page_url, encoding="utf-8")
            soup = BeautifulSoup(html, "html.parser")
            links = soup.select("a[href*='/ilan/']")
            print(f"{page_url} bulunan ham link: {len(links)}")

            for a in links:
                text = " ".join(a.get_text(" ", strip=True).split())
                href = urljoin(base_url, a.get("href", ""))

                if len(text) < 12 or href in seen_links:
                    continue
                low = text.lower()
                if not any(k in low for k in keywords):
                    continue

                seen_links.add(href)
                son_tarih = parse_tr_date(text) or (datetime.date.today() + datetime.timedelta(days=10)).isoformat()

                kaynak = "Memurlar.net"
                if "işçi" in page_url or "işkur" in low:
                    kaynak = "İŞKUR"
                elif "kariyer" in low:
                    kaynak = "Kariyer Kapısı"

                items.append({
                    "kurum": text[:90],
                    "kadro": "Kamu Personeli İlanı",
                    "kaynak": kaynak,
                    "puan": "",
                    "egitim": "Ortaöğretim",
                    "cinsiyet": "Fark etmez",
                    "min_yas": 18,
                    "max_yas": 35,
                    "belgeler": "yok",
                    "son_tarih": son_tarih,
                    "sehir": "Türkiye Geneli",
                    "link": href
                })
        except Exception as e:
            print(f"Hata ({page_url}): {e}")

    print(f"Memurlar.net toplam uygun ilan: {len(items)}")
    return items

def post_to_sheets(items):
    print(f"Gonderilecek toplam ilan: {len(items)}")
    if not APPS_SCRIPT_URL:
        print("HATA: APPS_SCRIPT_URL bos!")
        return
    if not items:
        return
    data = json.dumps(items).encode("utf-8")
    req = urllib.request.Request(
        APPS_SCRIPT_URL,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        print("Sheets yaniti:", resp.read().decode("utf-8", errors="ignore"))

def main():
    all_items = scrape_memurlar_net()
    post_to_sheets(all_items)

if __name__ == "__main__":
    main()

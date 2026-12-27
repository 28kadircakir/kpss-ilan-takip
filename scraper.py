import os
import re
import json
import datetime
import urllib.request
from urllib.parse import urljoin
from bs4 import BeautifulSoup

APPS_SCRIPT_URL = os.environ.get("APPS_SCRIPT_URL", "")
HEADERS = {"User-Agent": "Mozilla/5.0"}

def fetch_html(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read().decode("windows-1254", errors="ignore")

def scrape_resmi_gazete():
    items = []
    keywords = [
        "personel", "sözleşmeli", "işçi", "destek", "şoför",
        "alım", "kadrolu", "memur", "temizlik", "güvenlik", "bilişim"
    ]
    today = datetime.date.today()
    for offset in range(7):
        day = today - datetime.timedelta(days=offset)
        url = f"https://www.resmigazete.gov.tr/ilanlar/eskiilanlar/{day.year}/{day.strftime('%m')}/{day.strftime('%Y%m%d')}-4.htm"
        try:
            html = fetch_html(url)
            soup = BeautifulSoup(html, "html.parser")
            links = soup.select("a[href]")
            day_count = 0
            for a in links:
                text = " ".join(a.get_text(" ", strip=True).split())
                href = a.get("href", "")
                low = text.lower()
                if len(text) < 10 or not any(k in low for k in keywords):
                    continue
                items.append({
                    "kurum": text[:80],
                    "kadro": "Resmi Gazete İlanı",
                    "kaynak": "Resmi Gazete",
                    "puan": "",
                    "egitim": "Ortaöğretim",
                    "cinsiyet": "Fark etmez",
                    "min_yas": 18,
                    "max_yas": 35,
                    "belgeler": "yok",
                    "son_tarih": (day + datetime.timedelta(days=14)).isoformat(),
                    "sehir": "Türkiye Geneli",
                    "link": urljoin(url, href)
                })
                day_count += 1
            print(f"{day.isoformat()} Resmi Gazete bulunan: {day_count}")
        except Exception as e:
            print(f"{day.isoformat()} atlandi: {e}")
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
    all_items = scrape_resmi_gazete()
    unique = {item["link"]: item for item in all_items}.values()
    post_to_sheets(list(unique))

if __name__ == "__main__":
    main()

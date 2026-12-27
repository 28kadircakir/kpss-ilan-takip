import os
import json
import urllib.request

APPS_SCRIPT_URL = os.environ.get("APPS_SCRIPT_URL", "")
API_URL = "https://api.kariyerkapisi.gov.tr/api/ilan/GetIseAlimPage"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json",
    "Content-Type": "application/json",
    "Origin": "https://kariyerkapisi.gov.tr",
    "Referer": "https://kariyerkapisi.gov.tr/"
}
PAYLOAD = {
    "krM_ID": 0,
    "searchText": "",
    "il": "0",
    "ilanTuru": "0"
}

def scrape_kariyer_kapisi():
    items = []
    try:
        body = json.dumps(PAYLOAD).encode("utf-8")
        req = urllib.request.Request(API_URL, data=body, headers=HEADERS, method="POST")
        with urllib.request.urlopen(req, timeout=25) as resp:
            raw = resp.read().decode("utf-8", errors="ignore")
            data = json.loads(raw)

        ilanlar = data.get("searchIlan", [])
        print(f"API'den gelen ham ilan sayisi: {len(ilanlar)}")

        for ilan in ilanlar:
            guid = ilan.get("guid", "")
            kurum = (ilan.get("kurumAdi") or "").strip()
            baslik = (ilan.get("ilanBaslik") or "").strip()
            tur = (ilan.get("ilanTuru") or "Kamu Personeli İlanı").strip().rstrip(",")
            bit_tarih = (ilan.get("bitTarih") or "")[:10]
            basvuru_linki = (ilan.get("basvuruLinki") or "").strip()

            link = basvuru_linki if basvuru_linki else "https://kariyerkapisi.gov.tr/isealim"
            if guid and not basvuru_linki:
                link = f"https://kariyerkapisi.gov.tr/isealim?ilan={guid}"

            kaynak = "Kariyer Kapısı"
            if "iskur" in basvuru_linki.lower():
                kaynak = "İŞKUR"

            items.append({
                "kurum": kurum[:90],
                "kadro": baslik[:140] if baslik else tur,
                "kaynak": kaynak,
                "puan": "",
                "egitim": "Ortaöğretim",
                "cinsiyet": "Fark etmez",
                "min_yas": 18,
                "max_yas": 35,
                "belgeler": "yok",
                "son_tarih": bit_tarih,
                "sehir": "Türkiye Geneli",
                "link": link
            })
    except Exception as e:
        print(f"Kariyer Kapisi API hata: {e}")

    print(f"Kariyer Kapisi islenen ilan: {len(items)}")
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
    all_items = scrape_kariyer_kapisi()
    unique = {item["link"]: item for item in all_items}.values()
    post_to_sheets(list(unique))

if __name__ == "__main__":
    main()

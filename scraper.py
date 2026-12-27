import os
import re
import json
import time
import urllib.request

APPS_SCRIPT_URL = os.environ.get("APPS_SCRIPT_URL", "")
LIST_API_URL = "https://api.kariyerkapisi.gov.tr/api/ilan/GetIseAlimPage"
DETAIL_API_URL = "https://api.kariyerkapisi.gov.tr/api/ilan/GetIlanPreviewPublic"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json",
    "Content-Type": "application/json",
    "Origin": "https://kariyerkapisi.gov.tr",
    "Referer": "https://kariyerkapisi.gov.tr/"
}
LIST_PAYLOAD = {
    "krM_ID": 0,
    "searchText": "",
    "il": "0",
    "ilanTuru": "0"
}

def post_json(url, payload, timeout=25):
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers=HEADERS, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="ignore")
        return json.loads(raw)

def clean_text(text):
    text = re.sub(r"\[/?[^\]]+\]", " ", text or "")
    text = text.replace("\u00a0", " ")
    return " ".join(text.split())

def extract_requirements(metin, baslik, tur):
    full = f"{baslik} {tur} {metin}".lower()

    puan = ""
    patterns = [
        r"kpss\s*p(?:3|93|94|1|2|48|[0-9]{1,2})[^\d]{0,25}(\d{2}(?:[.,]\d{1,2})?)",
        r"en\s+az\s+(\d{2}(?:[.,]\d{1,2})?)\s*(?:\([^)]+\))?\s*(?:puan|tam\s*puan)",
        r"(\d{2}(?:[.,]\d{1,2})?)\s*(?:ve\s+üzeri|puan\s+almış)",
        r"puanı\s*(?:en\s*az)?\s*(\d{2}(?:[.,]\d{1,2})?)"
    ]
    for pat in patterns:
        m = re.search(pat, full)
        if m:
            val = float(m.group(1).replace(",", "."))
            if 40 <= val <= 100:
                puan = val
                break

    egitim = "Ortaöğretim"
    if any(k in full for k in ["dört yıllık", "4 yıllık", "lisans mezun", "fakülte", "mühendis", "uzman yardımcısı", "müfettiş yardımcısı", "subay", "kpssp3", "kpss p3"]):
        if "ortaöğretim" not in full and "lise" not in full:
            egitim = "Lisans"
        else:
            egitim = "Ortaöğretim / Ön Lisans / Lisans"
    elif any(k in full for k in ["ön lisans", "önlisans", "kpssp93", "kpss p93"]):
        egitim = "Ön Lisans"
    elif any(k in full for k in ["ortaöğretim", "lise", "kpssp94", "kpss p94"]):
        egitim = "Ortaöğretim"

    cinsiyet = "Fark etmez"
    if "yalnızca kadın" in full or "sadece kadın" in full or "kadın adaylar" in full:
        if "erkek" not in full:
            cinsiyet = "Kadın"
    elif "yalnızca erkek" in full or "sadece erkek" in full or "erkek adaylar" in full:
        if "kadın" not in full:
            cinsiyet = "Erkek"

    max_yas = 35
    yas_m = re.search(r"(\d{2})\s*yaşını\s*doldurmamış", full)
    if yas_m:
        y = int(yas_m.group(1))
        if 20 <= y <= 65:
            max_yas = y

    return puan, egitim, cinsiyet, max_yas

def scrape_kariyer_kapisi():
    items = []
    try:
        data = post_json(LIST_API_URL, LIST_PAYLOAD)
        ilanlar = data.get("searchIlan", [])
        print(f"API'den gelen ham ilan sayisi: {len(ilanlar)}")

        for idx, ilan in enumerate(ilanlar, 1):
            guid = ilan.get("guid", "")
            kurum = (ilan.get("kurumAdi") or "").strip()
            baslik = (ilan.get("ilanBaslik") or "").strip()
            tur = (ilan.get("ilanTuru") or "Kamu Personeli İlanı").strip().rstrip(",")
            bit_tarih = (ilan.get("bitTarih") or "")[:10]
            basvuru_linki = (ilan.get("basvuruLinki") or "").strip()

            metin = ""
            if guid:
                try:
                    detail = post_json(DETAIL_API_URL, {"ilanGuid": guid}, timeout=15)
                    metin = clean_text(detail.get("ilanMetni", ""))
                    if not basvuru_linki:
                        basvuru_linki = (detail.get("basvuruLinki") or "").strip()
                except Exception as e:
                    print(f"Detay hatasi ({guid}): {e}")
                time.sleep(0.15)

            puan, egitim, cinsiyet, max_yas = extract_requirements(metin, baslik, tur)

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
                "puan": puan,
                "egitim": egitim,
                "cinsiyet": cinsiyet,
                "min_yas": 18,
                "max_yas": max_yas,
                "belgeler": "yok",
                "son_tarih": bit_tarih,
                "sehir": "Türkiye Geneli",
                "link": link
            })
            if idx % 10 == 0:
                print(f"Islenen ilan: {idx}/{len(ilanlar)}")
    except Exception as e:
        print(f"Kariyer Kapisi API hata: {e}")

    print(f"Kariyer Kapisi islenen toplam ilan: {len(items)}")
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

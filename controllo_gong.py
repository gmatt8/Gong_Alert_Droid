"""Avvisa su Telegram quando una Wing Droid Light diventa disponibile su gong-galaxy.com.

Il sito e' uno store Shopify: invece di scaricare tutto il catalogo (3000+ prodotti)
legge solo due endpoint JSON pubblici, cosi' bastano 1-2 richieste per controllo.

Notifica solo le varianti NUOVE rispetto al controllo precedente (stato in stato.json),
per non ricevere lo stesso messaggio ogni ora.
"""

import json
import os
import sys
import time

import requests

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

# Filtro misura sul titolo della variante, es. "5 m²" o "6,5 m²". Vuoto = tutte.
MISURA_CERCATA = os.environ.get("MISURA_CERCATA", "").strip()
# Includere anche la Droid Light nuova (non usata)? "1" = si'.
INCLUDI_NUOVA = os.environ.get("INCLUDI_NUOVA", "0").strip() == "1"

BASE_URL = "https://www.gong-galaxy.com"
# /fr-ch forza il mercato svizzero (prezzi CHF): senza prefisso il server GitHub (USA)
# riceve i prezzi del mercato europeo (es. 725 invece di 659).
MERCATO = f"{BASE_URL}/fr-ch"
COLLEZIONE_OCCASIONI = f"{MERCATO}/collections/occasions-wings/products.json?limit=250"
# .js (non .json): solo qui le varianti hanno il campo "available"; prezzi in centesimi
PRODOTTO_NUOVO = f"{MERCATO}/products/gong-wing-droid-light-26.js"
FILE_STATO = os.environ.get("FILE_STATO", "stato.json")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/json",
}


def scarica_json(url, tentativi=3):
    """GET con attesa crescente se Shopify risponde 429 (troppe richieste)."""
    for i in range(tentativi):
        r = requests.get(url, headers=HEADERS, timeout=20)
        if r.status_code == 200:
            return r.json()
        if r.status_code == 429 and i < tentativi - 1:
            attesa = 30 * (i + 1)
            print(f"429 su {url}, riprovo tra {attesa}s")
            time.sleep(attesa)
            continue
        raise RuntimeError(f"HTTP {r.status_code} su {url}")
    return None


def e_droid_light(titolo):
    t = titolo.lower()
    return "droid" in t and "light" in t


def varianti_disponibili(prodotto):
    """Restituisce le varianti disponibili che rispettano il filtro misura."""
    risultati = []
    for v in prodotto.get("variants", []):
        if not v.get("available", False):
            continue
        nome = v.get("title", "")
        if MISURA_CERCATA and MISURA_CERCATA.lower() not in nome.lower():
            continue
        risultati.append(
            {
                "id": str(v["id"]),
                "titolo": f"{prodotto['title']} — {nome}" if nome != "Default Title" else prodotto["title"],
                "prezzo": v.get("price", "N/D"),
                "link": f"{MERCATO}/products/{prodotto['handle']}?variant={v['id']}",
            }
        )
    return risultati


def cerca():
    trovati = []

    occasioni = scarica_json(COLLEZIONE_OCCASIONI).get("products", [])
    for p in occasioni:
        if e_droid_light(p.get("title", "")):
            trovati += varianti_disponibili(p)

    if INCLUDI_NUOVA:
        nuovo = scarica_json(PRODOTTO_NUOVO)
        for v in nuovo.get("variants", []):
            if isinstance(v.get("price"), int):
                v["price"] = f"{v['price'] / 100:.2f}"
        trovati += varianti_disponibili(nuovo)

    return trovati


def carica_stato():
    try:
        with open(FILE_STATO, encoding="utf-8") as f:
            return set(json.load(f))
    except (FileNotFoundError, json.JSONDecodeError):
        return set()


def salva_stato(ids):
    with open(FILE_STATO, "w", encoding="utf-8") as f:
        json.dump(sorted(ids), f)


def invia_telegram(testo):
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        print("TELEGRAM_TOKEN / TELEGRAM_CHAT_ID mancanti: messaggio non inviato.")
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    r = requests.post(
        url,
        data={"chat_id": TELEGRAM_CHAT_ID, "text": testo, "disable_web_page_preview": "true"},
        timeout=15,
    )
    print(f"Telegram: {r.status_code}")
    r.raise_for_status()


def main():
    try:
        trovati = cerca()
    except Exception as e:  # sito giu' o rate limit: niente spam, riprova al giro dopo
        print(f"Errore durante il controllo: {e}")
        return 0

    visti = carica_stato()
    nuovi = [t for t in trovati if t["id"] not in visti]

    if nuovi:
        righe = [f"🏄‍♂️ {t['titolo']}\n💰 CHF {t['prezzo']}\n🔗 {t['link']}" for t in nuovi]
        messaggio = "🚨 Wing Droid Light disponibile su GONG:\n\n" + "\n\n".join(righe)
        print(messaggio)
        invia_telegram(messaggio)
    else:
        print(f"Nessuna novita' ({len(trovati)} varianti disponibili gia' notificate).")

    # Salva solo quelle ancora disponibili: se una sparisce e torna, verra' rinotificata.
    salva_stato({t["id"] for t in trovati})
    return 0


if __name__ == "__main__":
    sys.exit(main())

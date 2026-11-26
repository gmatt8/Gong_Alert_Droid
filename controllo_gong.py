import os
import requests

TELEGRAM_TOKEN = "9115330316:AAHO4A_P8nN7ADaVxsaOntYFfMj2grzyGMQ"
TELEGRAM_CHAT_ID = "5371744968"
MISURA_CERCATA = ""

BASE_URL = "https://gong-galaxy.com"
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "application/json"
}

def invia_telegram(testo):
    url = "https://" + "api.telegram.org" + "/bot" + TELEGRAM_TOKEN + "/sendMessage"
    r = requests.post(url, data={"chat_id": TELEGRAM_CHAT_ID, "text": testo}, timeout=10)
    print(f"Risposta Telegram ({r.status_code}): {r.text}")

trovati = []

for page in range(1, 5):
    risposta = requests.get(f"{BASE_URL}?page={page}", headers=headers, timeout=10)
    if risposta.status_code != 200:
        break
    try:
        prodotti = risposta.json().get("products", [])
    except Exception:
        break

    if not prodotti:
        break

    for p in prodotti:
        titolo = p.get("title", "")
        titolo_lower = titolo.lower()

        match_modello = "droid" in titolo_lower and "light" in titolo_lower
        match_misura = (MISURA_CERCATA.lower() in titolo_lower) if MISURA_CERCATA else True

        if match_modello and match_misura:
            varianti = p.get("variants", [])
            disponibile = any(v.get("available", False) for v in varianti)

            if disponibile:
                prezzo = varianti[0].get("price", "N/D") if varianti else "N/D"
                link = f"https://gong-galaxy.com{p.get('handle')}"
                trovati.append(f"🏄‍♂️ {titolo}\n💰 CHF {prezzo}\n🔗 {link}")

if trovati:
    messaggio = "🚨 Wing Droid Light disponibile su GONG:\n\n" + "\n\n".join(trovati)
    invia_telegram(messaggio)
    print(messaggio)
else:
    print("ℹ️ Controllo completato: nessuna nuova Wing Droid Light disponibile.")
    invia_telegram("Test non trovato")

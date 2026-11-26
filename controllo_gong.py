import requests

TELEGRAM_TOKEN = "9115330316:AAHO4A_P8nN7ADaVxsaOntYFfMj2grzyGMQ"
TELEGRAM_CHAT_ID = "5371744968"
MISURA_CERCATA = ""  # Es. "5m" oppure lascia vuoto per tutte le misure

# Endpoint JSON corretto per gli store Shopify
BASE_URL = "https://gong-galaxy.com"
headers = {"User-Agent": "Mozilla/5.0"}

def invia_telegram(testo):
    # URL corretto per le Bot API di Telegram
    url = f"https://telegram.org{TELEGRAM_TOKEN}/sendMessage"
    requests.post(url, data={"chat_id": TELEGRAM_CHAT_ID, "text": testo}, timeout=10)

trovati = []

for page in range(1, 5):
    risposta = requests.get(f"{BASE_URL}?page={page}&limit=250", headers=headers, timeout=10)
    if risposta.status_code != 200:
        break
        
    prodotti = risposta.json().get("products", [])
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
                # Percorso /products/ aggiunto al link
                link = f"https://gong-galaxy.com{p.get('handle')}"
                trovati.append(f"🏄‍♂️ {titolo}\n💰 CHF {prezzo}\n🔗 {link}")

if trovati:
    messaggio = "🚨 Wing Droid Light disponibile su GONG:\n\n" + "\n\n".join(trovati)
    invia_telegram(messaggio)
    print(messaggio)
else:
    print("ℹ️ Controllo completato: nessuna nuova Wing Droid Light disponibile.")
    invia_telegram("Test non trovatro ")



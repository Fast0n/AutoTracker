# Auto Tracker
[![Donate](https://img.shields.io/badge/Donate-PayPal-blue?style=flat-square)](https://paypal.me/fast0n)

<kbd><img src='img/icon.jpg' alt='Auto Tracker' height='150' /></kbd>

Semplice Bot Telegram per il monitoraggio dei chilometri della vostra auto.

<a href='https://t.me/kmtrackbot'><img src='https://github.com/Fast0n/AFHSearchBot/raw/master/img/telegram_badge.png' alt='Available on Telegram' height='60' /></a>

------------------------------------------------------------------------------------

## Comandi

| Comando | Descrizione |
|---|---|
| `/aggiungi` | Aggiunge una lettura (contachilometri, tagliando, Ad-Blue) |
| `/info` | Riepilogo grafico dei km |
| `/garage` | Alimentazione, consumi e regione per stimare la spesa mensile |
| `/crediti` | Crediti |

## Installazione

Requisiti: Python 3.10+ e [Poetry](https://python-poetry.org/).

```bash
git clone https://github.com/Fast0n/AutoTracker.git
cd AutoTracker
cp config-dist.py config.py   # token del bot e URL del CSV prezzi carburanti
poetry install
poetry run python run.py
```

I dati degli utenti vengono salvati in `data_info/` (creata all'avvio).
Senza i dati di `/garage` il riepilogo funziona lo stesso: la spesa mensile viene mostrata come `-`.

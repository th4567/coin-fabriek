# coin fabriek

Bot die trends zoekt, elke 45 minuten een memecoin maakt en lanceert, en elke dag om 16:00 (New York) een stelling op de website zet (geen coin van de stelling). De website wordt door de bot zelf gebouwd.

## Starten (Windows PowerShell, in deze map)
1. `pip install -r requirements.txt`
2. Koppel je Pump.fun-wallet: `python koppel.py`, keuze 1 (vult je `.env`). Zet de regels uit `.env.example` die nog ontbreken in je `.env`. Laat `DRY_RUN=true` staan.
3. Test: `python main.py --coin` en `python main.py --statement`. Dan gebeurt er niets echts; kijk daarna in `website\index.html`.
4. Draaien: `python main.py` (blijft lopen). Pas als alles klopt: `DRY_RUN=false` en `PUMPPORTAL_API_KEY` invullen.

## Wat zit waar
- `trends/` oude trendzoeker (wordt niet meer gebruikt voor namen)
- `generator/` coin maken, foto zoeken (Pexels/Unsplash met key, Openverse en Wikimedia zonder account, dan `voorbeelden/`), Snapchat-bijschrift, duim-afbeeldingen
- `stelling/` dagelijkse stelling uit actueel politiek/economisch nieuws (BBC, NPR, Guardian, CNBC); met `ANTHROPIC_API_KEY` formuleert de bot hem zelf, anders kiest hij een vaste stelling bij het onderwerp
- `launcher/` lanceren op Pump.fun via PumpPortal
- `website/` bouwt de site; achtergronden staan in `website/img`
- `voorbeelden/` jouw foto's (reserve als er online niets gevonden wordt binnen 30 sec)
- `enhance_backgrounds.py` maakt de achtergrondfoto's scherper (bronnen in `website/img/bron/`; vereist `pip install opencv-python numpy`)
- `data/` coins, status, log; `cleanup.py` ruimt oude bestanden zelf op

## Agree/disagree
- `agreelarp` en `disagreelarp` worden precies een keer gemaakt, als eerste twee coins, en daarna nooit meer. Zelf gemaakt? Zet de links in `.env` bij `AGREE_COIN` en `DISAGREE_COIN`.
- Op de site klikt iemand Agree of Disagree; daarna verschijnt de uitslag (groen/rode procentenbalk, echte stemmen) met daaronder de links naar beide coins. De stem is aan te passen. De stemmen worden bijgehouden door de gratis teller abacus.jasoncameron.dev (geen account).

## Let op
- Foto's van anderen zijn standaard auteursrechtelijk beschermd, ook je voorbeelden en wat via Pinterest komt.
- Pinterest zoeken is best effort en kan stoppen met werken.
- De bot verkoopt nooit coins. Een eerste aankoop (dev buy) staat bij gewone coins en de stemcoins op 0 (`.env`); boven 0 past de disclaimer zich vanzelf aan.
- TikTok/Instagram kunnen niet betrouwbaar automatisch gelezen worden; trends komen van Google.
- Altijd aan zonder laptop: later via GitHub Actions (`python main.py --once` is daarvoor gemaakt).

## Altijd aan via GitHub (laptop mag uit)
1. Maak op github.com een nieuwe repository en zet deze map erin (zonder `.env`; die staat in `.gitignore`).
2. Settings > Secrets and variables > Actions > New repository secret. Maak aan: WALLET_PRIVATE_KEY, WALLET_PUBLIC_KEY, SITE_URL, PROFILE_URL (optioneel: PINATA_JWT, ANTHROPIC_API_KEY, PEXELS_API_KEY, AGREE_COIN, DISAGREE_COIN).
3. Settings > Pages > Source: GitHub Actions.
4. Actions > "coin fabriek" > Run workflow. Daarna draait hij elke 15 minuten en maakt een coin als het zijn beurt is (`COIN_INTERVAL_MIN`).
GitHub kan geplande runs enkele minuten later starten. Zet SITE_URL op het adres van je Pages-site.

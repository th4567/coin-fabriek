"""coin fabriek: draait de bot.
  python main.py             loopt voor altijd (elke 45 min een coin, elke dag 16:00 New York een stelling)
  python main.py --once      voert alleen uit wat nu aan de beurt is en stopt (handig voor GitHub Actions later)
  python main.py --coin      forceer nu een coin
  python main.py --statement zet nu een stelling op de website (geen coin van de stelling)
  python main.py --market    ververs koersen/grafieken en bouw de website
  python main.py --build     bouw alleen de website opnieuw
"""
import sys, time, datetime
from zoneinfo import ZoneInfo
import config, store, cleanup
from store import log
from trends import trends
from generator import coin as coinmod, thumbs
from launcher import pumpfun
from stelling import statement
from website import build as site, deploy
from market import data as market

VERSION = "2026-12-10-a"  # als dit niet in je PowerShell verschijnt bij het starten, draait er nog een oude versie


def site_url(c):
    return f"{config.SITE_URL}/coin-{c['id']}.html" if config.SITE_URL else ""


def launch(c, dev_buy):
    path = config.IMAGES / c["image"]
    mint, sig = pumpfun.launch(c, path, site_url(c), dev_buy)
    c.update(mint=mint, signature=sig, dry_run=config.DRY_RUN)
    store.add_coin(c)
    return c


def finish():
    site.build()
    deploy.push()


def run_coin():
    ensure_vote_coins()
    c = coinmod.make_coin("larp")
    launch(c, config.NORMAL_DEV_BUY)
    log(f"coin klaar: {c['name']} ${c['ticker']} foto={c['photo_source'][:70]}")
    finish()


def _mint_from(text):
    """Accepteert een mint-adres of een pump.fun-link."""
    t = (text or "").strip().split("?")[0].rstrip("/")
    return t.rsplit("/", 1)[-1]


def purge_dry_runs():
    """Zodra je echt live gaat (DRY_RUN=false) verdwijnt alles van de proefruns: testcoins, nepgrafieken, testfoto's en teststatus."""
    if config.DRY_RUN:
        return
    cs = store.coins()
    keep = [c for c in cs if not str(c.get("mint", "")).startswith("DRYRUN")]
    mk = store.load(market.MARKET, {})
    demo = [k for k, v in mk.items() if v.get("demo")]
    sts = store.load(site.STATEMENTS, [])
    ids = {c["id"] for c in keep}
    real = [x for x in sts if not x.get("dry_run") and ("statement_coin_id" not in x or x["statement_coin_id"] in ids)]
    if len(keep) == len(cs) and not demo and len(real) == len(sts):
        return
    gone = [c for c in cs if c not in keep]
    store.save(store.COINS, keep)
    store.save(site.STATEMENTS, real)
    store.save(market.MARKET, {k: v for k, v in mk.items() if k not in demo})
    for c in gone:
        if c.get("image") and c["image"] not in ("agree.png", "disagree.png"):
            (config.IMAGES / c["image"]).unlink(missing_ok=True)
    store.save(store.USED, [])
    store.save(store.STATE, {})
    store.save(site.STATEMENTS.parent / "statements_used.json", [])
    log(f"proefdata verwijderd ({len(gone)} testcoins); de site begint schoon")
    site.build()


def ensure_vote_coins():
    """De agreelarp- en disagreelarp-coin worden precies een keer gemaakt (als eerste twee coins) en daarna nooit meer.
    Heb je ze zelf gemaakt? Zet de links in .env (AGREE_COIN, DISAGREE_COIN); dan gebruikt de bot die."""
    purge_dry_runs()
    have = {c["kind"] for c in store.coins()}
    up, down = thumbs.make_all()
    for kind, name, ticker, img, link in (("agree", "agreelarp", "AGREE", up, config.AGREE_COIN),
                                          ("disagree", "disagreelarp", "DISAGREE", down, config.DISAGREE_COIN)):
        if kind in have:
            continue
        c = coinmod.make_coin(name, kind, f"{name}: vote {kind} on the daily statement", name, ticker, photo=False)
        c["image"] = img.name
        c["description"] = coinmod.describe(f"{name}. Vote {kind} on the daily statement.")
        if link:  # zelf gemaakt: alleen registreren
            c.update(mint=_mint_from(link), manual=True, dry_run=False)
            store.add_coin(c)
            log(f"{name} gekoppeld aan jouw coin {c['mint']}")
            continue
        try:
            launch(c, config.STATEMENT_DEV_BUY)
            log(f"{name} gemaakt (eenmalig)")
        except Exception as ex:
            raise RuntimeError(f"{name} kon niet gemaakt worden ({ex}). Maak hem zelf op Pump.fun en zet de link in .env "
                               f"({'AGREE_COIN' if kind == 'agree' else 'DISAGREE_COIN'}=...)")


def vote_coin(kind):
    return next((c for c in store.coins() if c["kind"] == kind), None)


def run_statement():
    """Zet alleen de stelling op de website. Er wordt GEEN coin van de stelling gemaakt."""
    try:
        ensure_vote_coins()  # alleen de twee vaste stemcoins, eenmalig
    except Exception as ex:
        log(f"stemcoins nog niet klaar, stelling wordt wel geplaatst: {ex}")
    s = statement.make_statement()
    log(f"stelling: {s['statement']}  (nieuws: {s['source']}: {s['headline']})")
    sts = store.load(site.STATEMENTS, [])
    sts.append({"date": datetime.datetime.now(ZoneInfo(config.TIMEZONE)).strftime("%Y-%m-%d"), "statement": s["statement"],
                "headline": s["headline"], "source": s["source"], "dry_run": config.DRY_RUN})
    store.save(site.STATEMENTS, sts)
    finish()


def tick():
    st = store.state()
    ny = datetime.datetime.now(ZoneInfo(config.TIMEZONE))
    today = ny.strftime("%Y-%m-%d")
    if ny.hour >= config.STATEMENT_HOUR and st.get("last_statement_date") != today and time.time() - st.get("last_statement_try", 0) >= 1800:
        store.set_state(last_statement_try=time.time())
        try:
            run_statement()
            store.set_state(last_statement_date=today)
        except Exception as ex:
            log(f"stelling faalde (probeer over 30 min opnieuw): {ex}")
    if time.time() - st.get("last_coin_ts", 0) >= config.COIN_INTERVAL_MIN * 60:
        store.set_state(last_coin_ts=time.time())
        try:
            run_coin()
        except Exception as ex:
            log(f"coin faalde: {ex}")
    if time.time() - st.get("last_market_ts", 0) >= config.MARKET_REFRESH_MIN * 60:
        store.set_state(last_market_ts=time.time())
        try:
            market.refresh()
            finish()
        except Exception as ex:
            log(f"koersdata faalde: {ex}")
    if st.get("last_cleanup") != today:
        store.set_state(last_cleanup=today)
        cleanup.run()


def main():
    a = sys.argv[1:]
    thumbs.make_all()
    log(f"start (versie {VERSION}, DRY_RUN={config.DRY_RUN})")
    if "--test-upload" in a:  # test alleen het uploaden van de afbeelding; kost niets en lanceert niets
        up, _ = thumbs.make_all()
        c = coinmod.make_coin("test", "coin", None, "agreelarp", "AGREE", photo=False)
        print("metadata-link:", pumpfun._upload_metadata(c, up, config.SITE_URL))
        return
    if "--market" in a:
        market.refresh()
        return finish()
    if "--build" in a:
        return site.build()
    if "--coin" in a:
        return run_coin()
    if "--statement" in a:
        return run_statement()
    if "--once" in a:
        return tick()
    while True:
        tick()
        time.sleep(30)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass

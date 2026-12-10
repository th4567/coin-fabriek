"""Lanceert coins op Pump.fun via PumpPortal (Lightning API). In DRY_RUN gebeurt er niets echts.
De bot koopt/verkoopt nooit zelf coins na de lancering. Alleen een eventuele eerste 'dev buy' (instelbaar, standaard 0 bij gewone coins)."""
import json
import requests
import config
from store import log


BROWSER = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
           "Origin": "https://pump.fun", "Referer": "https://pump.fun/create", "Accept": "application/json"}


def _mime(p):
    return "image/png" if p.suffix.lower() == ".png" else "image/jpeg"


def _meta_json(coin, image_url, website):
    return {"name": coin["name"], "symbol": coin["ticker"], "description": coin["description"], "image": image_url,
            "showName": True, "createdOn": "https://pump.fun", "twitter": "", "telegram": "", "website": website or ""}


def _via_pumpfun(coin, image_path, website):
    base = {"name": coin["name"], "symbol": coin["ticker"], "description": coin["description"], "showName": "true", "createdOn": "https://pump.fun"}
    errors = []
    for headers in ({}, BROWSER):
        for data in (dict(base, twitter="", telegram="", website=website), dict(base)):
            try:
                with open(image_path, "rb") as f:
                    r = requests.post("https://pump.fun/api/ipfs", files={"file": (image_path.name, f, _mime(image_path))}, data=data, headers=headers, timeout=60)
                if r.status_code == 200 and "metadataUri" in r.text:
                    return r.json()["metadataUri"]
                errors.append(f"{r.status_code} {r.text[:80]}")
            except Exception as ex:
                errors.append(type(ex).__name__)
    raise RuntimeError("; ".join(errors[:2]))


def _via_pinata(coin, image_path, website):
    h = {"Authorization": f"Bearer {config.PINATA_JWT}"}
    with open(image_path, "rb") as f:
        r = requests.post("https://api.pinata.cloud/pinning/pinFileToIPFS", headers=h, files={"file": (image_path.name, f, _mime(image_path))}, timeout=90)
    r.raise_for_status()
    img = "https://ipfs.io/ipfs/" + r.json()["IpfsHash"]
    r = requests.post("https://api.pinata.cloud/pinning/pinJSONToIPFS", headers=h,
                      json={"pinataContent": _meta_json(coin, img, website), "pinataMetadata": {"name": coin["name"]}}, timeout=60)
    r.raise_for_status()
    return "https://ipfs.io/ipfs/" + r.json()["IpfsHash"]


def _via_catbox(coin, image_path, website):
    """Geen account nodig: anonieme bestandshost. Minder permanent dan IPFS."""
    def up(name, data, mime):
        r = requests.post("https://catbox.moe/user/api.php", data={"reqtype": "fileupload"}, files={"fileToUpload": (name, data, mime)},
                          headers={"User-Agent": BROWSER["User-Agent"]}, timeout=90)
        r.raise_for_status()
        u = r.text.strip()
        if not u.startswith("http"):
            raise RuntimeError(u[:80])
        return u
    img = up(image_path.name, image_path.read_bytes(), _mime(image_path))
    return up("metadata.json", json.dumps(_meta_json(coin, img, website)).encode(), "application/json")


def _upload_metadata(coin, image_path, website):
    """Probeert achter elkaar: Pump.fun zelf, Pinata (als je een JWT hebt), anonieme host. Meldt welke werkte."""
    chain = [("pump.fun", _via_pumpfun)]
    if config.PINATA_JWT:
        chain.append(("pinata", _via_pinata))
    chain.append(("catbox", _via_catbox))
    errors = []
    for name, fn in chain:
        try:
            uri = fn(coin, image_path, website)
            log(f"metadata geupload via {name}")
            return uri
        except Exception as ex:
            errors.append(f"{name}: {str(ex)[:110]}")
    raise RuntimeError("metadata upload mislukt -> " + " | ".join(errors))


def _new_mint():
    from solders.keypair import Keypair
    import base58
    kp = Keypair()
    return str(kp.pubkey()), base58.b58encode(bytes(kp)).decode()


def _launch_local(coin, uri, dev_buy_sol):
    """Bestaande wallet: de bot tekent zelf met WALLET_PRIVATE_KEY (PumpPortal Local Transaction API)."""
    import base64
    from solders.keypair import Keypair
    from solders.transaction import VersionedTransaction
    wallet = Keypair.from_base58_string(config.WALLET_PRIVATE_KEY)
    mint_kp = Keypair()
    r = requests.post("https://pumpportal.fun/api/trade-local", json={
        "publicKey": str(wallet.pubkey()), "action": "create",
        "tokenMetadata": {"name": coin["name"], "symbol": coin["ticker"], "uri": uri},
        "mint": str(mint_kp.pubkey()), "denominatedInSol": "true", "amount": dev_buy_sol,
        "slippage": 10, "priorityFee": 0.0005, "pool": "pump"}, timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f"PumpPortal fout: {r.text[:200]}")
    tx = VersionedTransaction(VersionedTransaction.from_bytes(r.content).message, [mint_kp, wallet])
    raw = base64.b64encode(bytes(tx)).decode()
    rpc = requests.post(config.RPC_URL, json={"jsonrpc": "2.0", "id": 1, "method": "sendTransaction",
                        "params": [raw, {"encoding": "base64", "preflightCommitment": "confirmed"}]}, timeout=30).json()
    if "error" in rpc:
        raise RuntimeError(f"Solana fout: {rpc['error']}")
    return str(mint_kp.pubkey()), rpc["result"]


def balance_sol():
    """Saldo van je wallet in SOL (None als het niet op te halen is)."""
    if not config.WALLET_PUBLIC_KEY:
        return None
    try:
        r = requests.post(config.RPC_URL, json={"jsonrpc": "2.0", "id": 1, "method": "getBalance", "params": [config.WALLET_PUBLIC_KEY]}, timeout=15).json()
        return r["result"]["value"] / 1e9
    except Exception:
        return None


def launch(coin, image_path, website, dev_buy_sol):
    """Geeft (mint_adres, handtekening) terug."""
    if config.DRY_RUN:
        mint = f"DRYRUN{coin['id']}"
        log(f"[DRY_RUN] zou lanceren: {coin['name']} ({coin['ticker']}) dev_buy={dev_buy_sol} SOL, website={website}")
        return mint, "dry-run"
    if not (config.WALLET_PRIVATE_KEY or config.PUMPPORTAL_API_KEY):
        raise RuntimeError("Geen wallet gekoppeld: draai python koppel.py")
    b = balance_sol()
    if b is not None and b < config.MIN_BALANCE_SOL + dev_buy_sol:
        raise RuntimeError(f"saldo te laag ({b:.4f} SOL, minimaal {config.MIN_BALANCE_SOL + dev_buy_sol:.4f}); stort SOL of verlaag MIN_BALANCE_SOL")
    uri = _upload_metadata(coin, image_path, website)
    if config.WALLET_PRIVATE_KEY:
        return _launch_local(coin, uri, dev_buy_sol)
    mint_pub, mint_secret = _new_mint()
    r = requests.post("https://pumpportal.fun/api/trade", params={"api-key": config.PUMPPORTAL_API_KEY}, json={
        "action": "create", "tokenMetadata": {"name": coin["name"], "symbol": coin["ticker"], "uri": uri},
        "mint": mint_secret, "denominatedInSol": "true", "amount": dev_buy_sol, "slippage": 10,
        "priorityFee": 0.0005, "pool": "pump"}, timeout=60)
    data = r.json()
    if r.status_code != 200 or data.get("errors"):
        raise RuntimeError(f"PumpPortal fout: {data}")
    return mint_pub, data.get("signature", "")

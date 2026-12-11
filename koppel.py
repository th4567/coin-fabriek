"""Koppelt jouw Pump.fun-wallet aan de bot. Start met:  python koppel.py
Een Pump.fun-account is een wallet. Dit script maakt (of leest) de PumpPortal-wallet waarmee de bot lanceert en zet de gegevens in je .env."""
import json, getpass, base64, requests
import config

ENV = config.BASE / ".env"


def set_env(key, value):
    lines = ENV.read_text(encoding="utf-8-sig").splitlines() if ENV.exists() else []
    out, done = [], False
    for ln in lines:
        if ln.split("=", 1)[0].strip() == key:
            out.append(f"{key}={value}")
            done = True
        else:
            out.append(ln)
    if not done:
        out.append(f"{key}={value}")
    ENV.write_text("\n".join(out) + "\n", encoding="utf-8")


def parse_key(raw):
    """Accepteert base58 (64 of 32 bytes), JSON-lijst, hex of base64. Geeft (Keypair, base58-key) terug."""
    import base58
    from solders.keypair import Keypair
    raw = raw.strip().strip('"').strip("'")
    data, info = None, []
    if raw.startswith("["):
        try:
            data = bytes(json.loads(raw))
        except Exception:
            info.append("lijst niet te lezen")
    else:
        for name, fn in (("base58", base58.b58decode), ("hex", lambda x: bytes.fromhex(x.removeprefix("0x"))),
                         ("base64", lambda x: base64.b64decode(x, validate=True))):
            try:
                b = fn(raw)
                info.append(f"{name}: {len(b)} bytes")
                if len(b) in (32, 64):
                    data = b
                    break
            except Exception:
                pass
    if data is None:
        raise ValueError(f"{len(raw)} tekens; " + ("; ".join(info) or "formaat onbekend"))
    kp = Keypair.from_bytes(data) if len(data) == 64 else Keypair.from_seed(data)
    return kp, base58.b58encode(bytes(kp)).decode()


def main():
    print("1 = mijn Pump.fun-wallet koppelen (aanbevolen)\n2 = nieuwe losse wallet laten maken\n3 = ik heb al een PumpPortal API key")
    k = input("Keuze: ").strip()
    if k == "1":
        print("\nJe private key haal je uit de Pump-app: Profile > menu (drie streepjes) > Settings > wallet gegevens kopieren.")
        print("Plak hem alleen hier. Stuur hem nooit naar iemand.\n")
        key = getpass.getpass("Plak je private key (je ziet niets terwijl je plakt) en druk Enter: ").strip()
        try:
            kp, key = parse_key(key)
        except Exception as ex:
            print(f"Ik kan deze key niet lezen ({ex}).")
            print("Een gewone Solana private key is een lange reeks van ongeveer 87-88 tekens. Plak alleen de private key, geen seed phrase (woorden).")
            return
        set_env("WALLET_PRIVATE_KEY", key)
        set_env("WALLET_PUBLIC_KEY", str(kp.pubkey()))
        print(f"\nGekoppeld aan wallet: {kp.pubkey()}")
        print("Controleer dat dit hetzelfde adres is als de wallet op https://pump.fun/profile/limitlesslarp en dat er een klein bedrag SOL op staat.")
    elif k == "2":
        r = requests.get("https://pumpportal.fun/api/create-wallet", timeout=30)
        r.raise_for_status()
        w = r.json()
        set_env("PUMPPORTAL_API_KEY", w["apiKey"])
        set_env("WALLET_PUBLIC_KEY", w["walletPublicKey"])
        secret = config.DATA / "WALLET-BEWAAR-DIT.txt"
        secret.write_text(json.dumps(w, indent=1), encoding="utf-8")
        print(f"\nKlaar. Stuur wat SOL naar dit adres (begin klein): {w['walletPublicKey']}")
        print(f"Je private key staat in {secret} (staat in .gitignore). Let op: dit is een losse wallet, niet je Pump.fun-account.")
        print("Deel deze gegevens met niemand en zet ze nooit online.")
    elif k == "3":
        set_env("PUMPPORTAL_API_KEY", input("API key: ").strip())
        pub = input("Wallet public key (optioneel): ").strip()
        if pub:
            set_env("WALLET_PUBLIC_KEY", pub)
    else:
        return
    url = input("Website-URL (bijv. https://naam.github.io/th456, Enter om over te slaan): ").strip().rstrip("/")
    if url:
        set_env("SITE_URL", url)
    print("\nGekoppeld. DRY_RUN staat nog aan; zet die pas op false na een test.")


if __name__ == "__main__":
    main()

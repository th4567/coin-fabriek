import json, time, datetime
from config import DATA

COINS = DATA / "coins.json"
STATE = DATA / "state.json"
USED = DATA / "used.json"
LOG = DATA / "bot.log"


def load(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def save(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)


def log(msg):
    line = f"[{datetime.datetime.now():%Y-%m-%d %H:%M:%S}] {msg}"
    print(line, flush=True)
    try:
        with LOG.open("a", encoding="utf-8") as f:
            f.write(line + "\n")
        if LOG.stat().st_size > 500_000:  # houd het logbestand klein
            lines = LOG.read_text(encoding="utf-8").splitlines()[-2000:]
            LOG.write_text("\n".join(lines) + "\n", encoding="utf-8")
    except Exception:
        pass


def coins():
    return load(COINS, [])


def add_coin(coin):
    c = coins()
    c.append(coin)
    save(COINS, c)


def used_topics():
    return set(load(USED, []))


def mark_used(topic):
    u = load(USED, [])
    u.append(topic.lower())
    save(USED, u[-800:])


def state():
    return load(STATE, {})


def set_state(**kw):
    s = state()
    s.update(kw)
    save(STATE, s)

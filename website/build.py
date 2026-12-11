"""Bouwt de statische website (gratis te hosten op GitHub Pages).
Elke pagina toont een van jouw foto's in volle hoogte (niet bijgesneden tot een stukje), met een rustig scroll-effect."""
import hashlib
import html
from pathlib import Path
from PIL import Image
import config
from store import coins, load, DATA
from market import data as market

OUT = config.SITE_DIR
STATEMENTS = DATA / "statements.json"
BG_ROTATION = ["geld", "cash", "horloge", "jet", "jacht", "helikopter"]  # coin-pagina's: geen auto, wel cash
PAGE_BG = {"index": "hoofdpagina", "stellingen": "jet", "coins": "cash", "disclaimer": "horloge"}
e = html.escape

CSS = """
:root{--ink:#07070a;--text:#f5f2ec;--dim:#b4aea3;--line:rgba(245,242,236,.16);--agree:#34d98a;--disagree:#ff5c69;--p:0}
*{box-sizing:border-box}
a{color:inherit}
html{background:var(--ink);scroll-behavior:smooth}
body{margin:0;color:var(--text);font:17px/1.6 'Manrope',system-ui,-apple-system,'Segoe UI',sans-serif;-webkit-font-smoothing:antialiased}
.stage{position:fixed;inset:0;overflow:hidden;z-index:-1;background:var(--ink)}
.backdrop{position:absolute;inset:-10%;background:var(--photo) center/cover;filter:blur(48px) brightness(.5) saturate(1.35);
  transform:translate3d(0,calc(var(--p)*-3%),0) scale(1.1)}
.frame{position:absolute;top:0;right:0;height:100%;aspect-ratio:var(--ar);max-width:64vw;overflow:hidden;
  -webkit-mask-image:linear-gradient(90deg,transparent 0,#000 24%);mask-image:linear-gradient(90deg,transparent 0,#000 24%)}
.frame img{display:block;width:100%;height:100%;object-fit:cover;transform-origin:50% 40%;will-change:transform;
  transform:translate3d(0,calc(var(--p)*-2.5%),0) scale(calc(1.02 + var(--p)*.07))}
.shade{position:absolute;inset:0;background:linear-gradient(90deg,rgba(7,7,10,.92) 0,rgba(7,7,10,.4) 52%,rgba(7,7,10,.05));
  opacity:calc(.7 + var(--p)*.3)}
header{position:sticky;top:0;z-index:5;display:flex;gap:1.8rem;align-items:center;flex-wrap:wrap;padding:1.1rem clamp(1.1rem,5vw,4rem);
  border-bottom:1px solid transparent;background:linear-gradient(rgba(7,7,10,.88),rgba(7,7,10,0));transition:background .35s,border-color .35s,backdrop-filter .35s}
header.scrolled{background:rgba(7,7,10,.7);-webkit-backdrop-filter:blur(16px);backdrop-filter:blur(16px);border-color:var(--line)}
.brand{font-weight:800;font-size:1.15rem;letter-spacing:-.01em;text-decoration:none;margin-right:auto}
a.nav{text-shadow:0 1px 8px rgba(0,0,0,.6);color:var(--dim);text-decoration:none;font-size:.95rem;font-weight:600;padding:.2rem 0;border-bottom:2px solid transparent}
a.nav:hover{color:var(--text)}a.nav[aria-current]{color:var(--text);border-color:var(--text)}
main{padding:clamp(2rem,9vh,5.5rem) clamp(1.1rem,5vw,4rem) 7rem;max-width:min(800px,100%)}
.kicker{font-size:.76rem;font-weight:700;letter-spacing:.2em;text-transform:uppercase;color:var(--dim);margin:0 0 1rem}
h1{font-weight:800;font-size:clamp(2.2rem,5.4vw,4.5rem);line-height:1.03;letter-spacing:-.035em;margin:0 0 1.4rem;text-wrap:balance}
h2{font-weight:800;font-size:1.05rem;letter-spacing:.14em;text-transform:uppercase;color:var(--dim);margin:4rem 0 .4rem}
p{max-width:60ch;margin:0 0 1.1em}.dim{color:var(--dim)}
.vote{display:flex;gap:.9rem;flex-wrap:wrap;margin:2rem 0 1.4rem}
.btn{display:inline-flex;align-items:center;padding:.95rem 1.8rem;font-weight:800;text-decoration:none;border-radius:999px;
  border:1px solid transparent;transition:transform .2s,box-shadow .2s,background .2s}
button.btn{font:inherit;font-weight:800;cursor:pointer}
.btn:hover{transform:translateY(-2px)}
.btn[aria-pressed=true]{outline:3px solid var(--text);outline-offset:3px}
.after{margin:1.6rem 0 0;max-width:540px;padding:1.4rem 0 0;border-top:1px solid var(--line)}
.after[hidden]{display:none}
.after p{margin:0 0 .8rem}.after .go{grid-area:auto}.after .votes{margin:0 0 .8rem}
ul.list .poll .vote{margin:1rem 0 .4rem}
.links{display:flex;gap:.8rem;flex-wrap:wrap;margin:1.1rem 0 0}
.btn.yes{background:var(--agree);color:#04140b;box-shadow:0 10px 30px -12px var(--agree)}
.btn.no{background:var(--disagree);color:#1d0306;box-shadow:0 10px 30px -12px var(--disagree)}
.btn.ghost{border-color:var(--line);color:var(--text)}.btn.ghost:hover{background:rgba(245,242,236,.08)}
a:focus-visible,.btn:focus-visible{outline:3px solid #fff;outline-offset:3px}
.stats{display:flex;gap:2.4rem;flex-wrap:wrap;margin:3rem 0 0;padding:1.3rem 0 0;border-top:1px solid var(--line)}
.stats div{min-width:0}.stats dt{font-size:.74rem;letter-spacing:.16em;text-transform:uppercase;color:var(--dim)}
.stats dd{margin:.15rem 0 0;font-size:1.6rem;font-weight:800;letter-spacing:-.02em}
ul.list{list-style:none;margin:0;padding:0}
ul.list li{display:grid;grid-template-columns:88px minmax(0,1fr) 128px 84px auto;grid-template-areas:"th txt sp chg go";gap:1rem;align-items:center;padding:1rem 0;border-top:1px solid var(--line)}
ul.list li.plain{display:block}
ul.list .th{grid-area:th;width:88px;height:88px;object-fit:cover;border-radius:6px}
ul.list .txt{grid-area:txt;min-width:0}ul.list .txt a{text-decoration:none;font-weight:800;font-size:1.1rem}
ul.list .t{color:var(--dim);font-size:.88rem;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.spark{grid-area:sp;width:128px;height:38px;display:block}
.chg{grid-area:chg;font-weight:800;text-align:right;font-variant-numeric:tabular-nums}.up{color:var(--agree)}.down{color:var(--disagree)}.flat{color:var(--dim)}
.go{grid-area:go;justify-self:end;white-space:nowrap;padding:.5rem 1rem;border:1px solid var(--line);border-radius:999px;font-size:.85rem;font-weight:700;text-decoration:none;transition:background .2s,color .2s}
.go:hover{background:var(--text);color:var(--ink)}
.account{display:inline-flex;gap:.5rem;align-items:center;margin:0 0 1.8rem;padding:.5rem 1rem;border:1px solid var(--line);border-radius:999px;font-size:.85rem;font-weight:700;text-decoration:none;color:var(--dim);transition:background .2s,color .2s}
.account:hover{color:var(--ink);background:var(--text)}
.votes{margin:1.8rem 0 0;max-width:540px}
.votes .bar{display:flex;height:12px;border-radius:99px;overflow:hidden;background:rgba(245,242,236,.14)}
.votes .bar i{display:block;height:100%}.votes .a{background:var(--agree)}.votes .d{background:var(--disagree)}
.votes .nums{display:flex;justify-content:space-between;margin-top:.55rem;font-weight:800;font-size:1.05rem}
.votes .nums span:first-child{color:var(--agree)}.votes .nums span:last-child{color:var(--disagree)}
.votes small{display:block;color:var(--dim);margin-top:.25rem;font-size:.82rem}
.bigchart{margin:.5rem 0 1.6rem}.bigchart svg{width:100%;height:auto;display:block}
.big{display:flex;align-items:baseline;gap:1rem;flex-wrap:wrap;margin:0 0 .4rem}.big b{font-size:2rem;letter-spacing:-.02em}
.demo{display:inline-block;margin-left:.5rem;padding:.1rem .5rem;border:1px dashed var(--dim);border-radius:4px;color:var(--dim);font-size:.7rem;letter-spacing:.1em;text-transform:uppercase}
.coin img{width:min(100%,440px);display:block;margin:0 0 1.6rem;border-radius:8px;box-shadow:0 30px 60px -30px #000}
code{word-break:break-all;color:var(--dim);font-size:.85rem}
.js .reveal{opacity:0;transform:translateY(16px);transition:opacity .7s ease,transform .7s ease}
.js .reveal.in{opacity:1;transform:none}
@media(max-width:860px){
  .backdrop{display:none}
  .frame{left:0;width:100%;max-width:none;aspect-ratio:auto;-webkit-mask-image:none;mask-image:none}
  .shade{background:linear-gradient(180deg,rgba(7,7,10,.55),rgba(7,7,10,.78));opacity:calc(.8 + var(--p)*.2)}
  main{padding-top:2.4rem}
  ul.list li{grid-template-columns:56px minmax(0,1fr) auto;grid-template-areas:"th txt go" ". sp chg";gap:.6rem 1rem}
  ul.list .th{width:56px;height:56px}.spark{width:100%;max-width:200px}.chg{text-align:left}
  header{gap:.5rem 1.2rem}.brand{flex-basis:100%}a.nav{font-size:.88rem}
}
@media(prefers-reduced-motion:reduce){
  html{scroll-behavior:auto}.backdrop,.frame img{transform:none!important}.js .reveal{opacity:1;transform:none;transition:none}
}
"""

JS = """
(function(){var d=document.documentElement,h=document.querySelector('header'),t=false;d.classList.add('js');
function u(){var m=Math.max(1,document.body.scrollHeight-innerHeight),y=scrollY;d.style.setProperty('--p',Math.min(1,y/m).toFixed(4));
h.classList.toggle('scrolled',y>12);t=false}
addEventListener('scroll',function(){if(!t){t=true;requestAnimationFrame(u)}},{passive:true});addEventListener('resize',u);u();
var els=document.querySelectorAll('.reveal');
if('IntersectionObserver' in window){var o=new IntersectionObserver(function(a){a.forEach(function(x){if(x.isIntersecting){x.target.classList.add('in');o.unobserve(x.target)}})},{threshold:.12});
els.forEach(function(x){o.observe(x)})}else{els.forEach(function(x){x.classList.add('in')})}})();
"""


def _ar(name):
    w, h = Image.open(OUT / "img" / f"bg-{name}.jpg").size
    return f"{w}/{h}"


def page(fname, title, body, bg, current=""):
    nav = "".join(f'<a class="nav"{" aria-current=page" if current == f else ""} href="{f}.html">{lab}</a>'
                  for f, lab in (("index", "Today"), ("stellingen", "Statements"), ("coins", "Coins"), ("disclaimer", "Disclaimer")))
    if config.PROFILE_URL:
        nav += f'<a class="nav" href="{e(config.PROFILE_URL)}" target="_blank" rel="noopener">My Pump.fun ↗</a>'
    img = f"img/bg-{bg}.jpg"
    (OUT / f"{fname}.html").write_text(f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#07070a"><title>{e(title)}</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="preload" as="image" href="{img}">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;600;800&display=swap">
<style>{CSS}</style></head><body>
<div class="stage" style="--photo:url('{img}');--ar:{_ar(bg)}"><div class="backdrop"></div><div class="frame"><img src="{img}" alt="" fetchpriority="high" decoding="async"></div><div class="shade"></div></div>
<header><a class="brand" href="index.html">{e(config.BRAND)}</a>{nav}</header><main>{body}</main><script>{JS}</script></body></html>""", encoding="utf-8")


def buy_url(c):
    m = c.get("mint", "")
    return f"coin-{c['id']}.html" if (not m or m.startswith("DRYRUN")) else f"https://pump.fun/coin/{m}"


def thumb(c):
    src = config.IMAGES / c["image"] if c.get("image") else None
    if not src:
        return ""
    d = OUT / "img" / "coins"
    d.mkdir(parents=True, exist_ok=True)
    dst = d / (src.stem + ".jpg")
    if not dst.exists():
        if not src.exists():
            return ""
        im = Image.open(src).convert("RGB")
        im.thumbnail((1000, 1000), Image.LANCZOS)
        im.save(dst, quality=94, subsampling=0)
    return f"img/coins/{dst.name}"


def _pts(series, w, h, pad=3):
    lo, hi = min(series), max(series)
    span = (hi - lo) or 1
    n = len(series) - 1
    return [(pad + (w - 2 * pad) * i / n, pad + (h - 2 * pad) * (1 - (v - lo) / span)) for i, v in enumerate(series)]


def chart_svg(series, up, w, h, cls="spark"):
    col = "var(--agree)" if up else "var(--disagree)"
    if not series or len(series) < 2:
        return f'<svg class="{cls}" viewBox="0 0 {w} {h}" aria-hidden="true"><line x1="3" y1="{h/2}" x2="{w-3}" y2="{h/2}" stroke="var(--dim)" stroke-dasharray="3 4" stroke-width="2"/></svg>'
    pts = _pts(series, w, h)
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"{line} {w-3},{h} 3,{h}"
    return (f'<svg class="{cls}" viewBox="0 0 {w} {h}" preserveAspectRatio="none" aria-hidden="true">'
            f'<polygon points="{area}" fill="{col}" opacity=".16"/><polyline points="{line}" fill="none" stroke="{col}" stroke-width="2.2" '
            f'stroke-linejoin="round" stroke-linecap="round" vector-effect="non-scaling-stroke"/></svg>')


def _fmt_pct(x):
    return "–" if x is None else f"{x:+.1f}%"


def _fmt_money(x):
    if not x:
        return "–"
    return f"${x/1e6:.2f}M" if x >= 1e6 else (f"${x/1e3:.1f}K" if x >= 1e3 else f"${x:.0f}")


def mk(c, MK):
    return MK.get(c.get("mint", ""), {})


# Stemmen: gratis teller zonder account (Abacus). Per stelling vier tellers die alleen omhoog gaan:
# agree-in, agree-uit, disagree-in, disagree-uit. Stand = in - uit; zo kan iemand zijn stem aanpassen.
VOTE_API = "https://abacus.jasoncameron.dev"

VOTE_JS = """
(function(){var API='__API__',NS='__NS__',queue=Promise.resolve();
function call(op,key){return fetch(API+'/'+op+'/'+NS+'/'+key,{cache:'no-store'}).then(function(r){
  if(op==='get'&&r.status===404)return 0;if(!r.ok)throw new Error(r.status);return r.json().then(function(j){return j.value||0})})}
document.querySelectorAll('[data-poll]').forEach(function(box){
  var id=box.dataset.poll,k='poll-'+NS+'-'+id,btns=box.querySelectorAll('[data-vote]'),after=box.querySelector('.after'),
      msg=box.querySelector('.msg'),st={choice:null,counted:null},busy=false;
  try{st=JSON.parse(localStorage.getItem(k))||st}catch(e){}
  function save(){try{localStorage.setItem(k,JSON.stringify(st))}catch(e){}}
  function mark(){after.hidden=false;box.querySelector('.mine').textContent=st.choice;
    btns.forEach(function(b){b.setAttribute('aria-pressed',b.dataset.vote===st.choice)})}
  function results(){return Promise.all(['ai','ao','di','do'].map(function(s){return call('get',id+'-'+s)})).then(function(v){
    var a=Math.max(0,v[0]-v[1]),d=Math.max(0,v[2]-v[3]),n=a+d,p=n?Math.round(a/n*100):0,q=n?100-p:0;
    box.querySelector('.bar .a').style.width=p+'%';box.querySelector('.bar .d').style.width=q+'%';
    box.querySelector('.pa').textContent=p+'% agree';box.querySelector('.pd').textContent=q+'% disagree';
    box.querySelector('.total').textContent=n+(n===1?' vote':' votes')})}
  function send(){var v=st.choice,p=Promise.resolve();
    if(st.counted===v)return p;
    if(st.counted)p=call('hit',id+'-'+st.counted.charAt(0)+'o').then(function(){st.counted=null;save()});
    return p.then(function(){return call('hit',id+'-'+v.charAt(0)+'i')}).then(function(){st.counted=v;save()})}
  function run(){busy=true;mark();msg.textContent='';
    queue=queue.then(send).then(results).catch(function(){msg.textContent='Could not reach the vote counter. Click your choice again in a moment.'})
      .then(function(){busy=false})}
  btns.forEach(function(b){b.addEventListener('click',function(){if(busy)return;st.choice=b.dataset.vote;save();run()})});
  if(st.choice)run();
})})();
"""


def vote_script():
    ns = "limitlesslarp-votes" + ("-test" if config.DRY_RUN else "")  # proefstemmen komen nooit op de echte site
    return "<script>" + VOTE_JS.replace("__API__", VOTE_API).replace("__NS__", ns) + "</script>"


def poll_id(s):
    return s["date"] + "-" + hashlib.md5(s["statement"].encode("utf-8")).hexdigest()[:8]


def vote_widget(s, A, D):
    """Knoppen; na een stem: procentenbalk (groen/rood) en daaronder de links naar beide coins."""
    links = "".join(f'<a class="btn ghost" href="{buy_url(x)}">{lab} ↗</a>' for x, lab in ((A, "Buy agreelarp"), (D, "Buy disagreelarp")) if x)
    return (f'<div class="poll" data-poll="{e(poll_id(s))}">'
            '<div class="vote"><button class="btn yes" data-vote="agree" aria-pressed="false">Agree</button>'
            '<button class="btn no" data-vote="disagree" aria-pressed="false">Disagree</button></div>'
            '<div class="after" hidden><p>You voted <b class="mine"></b>. You can still change your vote.</p>'
            '<div class="votes"><div class="bar"><i class="a" style="width:0"></i><i class="d" style="width:0"></i></div>'
            '<div class="nums"><span class="pa">– agree</span><span class="pd">– disagree</span></div><small class="total"></small></div>'
            '<p class="msg dim" role="status"></p>'
            f'<div class="links">{links}</div></div></div>')


def vote_coin_of(kind):
    return next((c for c in coins() if c.get("kind") == kind), None)


def go_link(c):
    m = c.get("mint", "")
    if m and not m.startswith("DRYRUN"):
        return f'<a class="go" href="https://pump.fun/coin/{e(m)}">Pump.fun ↗</a>'
    return f'<a class="go" href="coin-{c["id"]}.html">Open →</a>'


def account_link():
    return f'<a class="account" href="{e(config.PROFILE_URL)}">Creator account on Pump.fun ↗</a>' if config.PROFILE_URL else ""


def li(c, MK=None):
    MK = MK if MK is not None else market.get()
    t = thumb(c)
    d = mk(c, MK)
    ch = d.get("change")
    cls = "flat" if ch is None else ("up" if ch >= 0 else "down")
    return (f'<li class="reveal">{"<img class=th src=%s alt=>" % t if t else ""}<div class="txt"><a href="coin-{c["id"]}.html">${e(c["ticker"])}</a>'
            f'<div class="t">{e(c["name"])} · {e(c["created"][5:16])}</div></div>'
            f'{chart_svg(d.get("series"), ch is None or ch >= 0, 128, 38)}<div class="chg {cls}">{_fmt_pct(ch)}</div>{go_link(c)}</li>')


def old_li(c):
    t = thumb(c)
    return (f'<li class="reveal">{"<img src=%s alt=>" % t if t else ""}<div><a href="coin-{c["id"]}.html">${e(c["ticker"])}</a>'
            f'<div class="t">{e(c["name"])} · {e(c["created"][:16])}</div></div></li>')


def _buys():
    if config.NORMAL_DEV_BUY > 0 or config.STATEMENT_DEV_BUY > 0:
        return "Apart from a small first purchase when a coin launches, I don't buy these coins myself, and I never sell."
    return "I don't buy these coins myself."


def build():
    OUT.mkdir(exist_ok=True)
    allc = [c for c in coins() if c.get("kind") != "thumb"]
    byid = {c["id"]: c for c in coins()}
    sts = load(STATEMENTS, [])
    latest = sts[-1] if sts else None
    MK = market.get()

    # voorpagina
    A, D = vote_coin_of("agree"), vote_coin_of("disagree")
    if latest:
        head = (f'<p class="kicker">Today\'s statement</p><h1>{e(latest["statement"])}</h1>'
                f'{"<p class=dim>In the news: " + e(latest["headline"]) + " (" + e(latest.get("source", "")) + ")</p>" if latest.get("headline") else ""}'
                f'{vote_widget(latest, A, D)}'
                '<p class="dim" style="margin-top:1.4rem">A new statement drops every day at 16:00 New York time. Results show up after you vote.</p>'
                f'{vote_script()}')
    else:
        head = '<p class="kicker">Coming up</p><h1>The first statement drops at 16:00 New York time.</h1>'
    stats = (f'<dl class="stats"><div><dt>Coins</dt><dd>{len(allc)}</dd></div><div><dt>Statements</dt><dd>{len(sts)}</dd></div>'
             '<div><dt>Next statement</dt><dd>16:00 NY</dd></div></dl>')
    recent = "".join(li(c, MK) for c in reversed(allc[-6:]))
    page("index", f"{config.BRAND}", head + stats + (f'<h2>Latest coins</h2>{account_link()}<ul class="list">{recent}</ul>' if recent else ""), PAGE_BG["index"], "index")

    # stellingen + coins overzicht
    st_html = "".join(f'<li class="plain"><div style="font-weight:800;font-size:1.15rem">{e(s["statement"])}</div>'
                      f'<div class="dim" style="font-size:.88rem">{e(s["date"])}</div>{vote_widget(s, A, D)}</li>' for s in reversed(sts)) or '<li class="plain dim">No statements yet.</li>'
    page("stellingen", "Statements", f'<p class="kicker">Archive</p><h1>Statements</h1><ul class="list">{st_html}</ul>{vote_script()}', PAGE_BG["stellingen"], "stellingen")
    page("coins", "Coins", f'<p class="kicker">Everything launched</p><h1>All coins</h1>{account_link()}<ul class="list">{"".join(li(c, MK) for c in reversed(allc)) or "<li class=plain>No coins yet.</li>"}</ul>', PAGE_BG["coins"], "coins")

    # disclaimer: alleen op deze ene pagina
    page("disclaimer", "Disclaimer", f"""<p class="kicker">Read this first</p><h1>Disclaimer</h1>
<p>{_buys()} I don't rug pull.</p>
<p>Memecoins are extremely risky and most of them go to zero. Be careful, do your own research and only spend what you can afford to lose.</p>""", PAGE_BG["disclaimer"], "disclaimer")

    # coin-pagina's: achtergrond wisselt per coin (geen auto, wel cash)
    for i, c in enumerate(allc):
        t = thumb(c)
        d = mk(c, MK)
        ch = d.get("change")
        cls = "flat" if ch is None else ("up" if ch >= 0 else "down")
        demo = '<span class="demo">demo</span>' if d.get("demo") else ""
        body = (f'<div class="coin">{account_link()}<p class="kicker">{e(c["name"])}</p><h1>${e(c["ticker"])}</h1>'
                f'<div class="big"><b class="{cls}">{_fmt_pct(ch)}</b><span class="dim">Market cap {_fmt_money(d.get("mcap"))}{demo}</span></div>'
                f'<div class="bigchart">{chart_svg(d.get("series"), ch is None or ch >= 0, 640, 200, "bigsvg")}</div>'
                f'<div class="vote" style="margin-top:0">{go_link(c).replace("class=" + chr(34) + "go" + chr(34), "class=" + chr(34) + "btn ghost" + chr(34))}</div>'
                f'{"<img src=%s alt=%s>" % (t, chr(34) + e(c["name"]) + chr(34)) if t else ""}{'<p>' + e(c['caption']) + '</p>' if c['caption'] != config.BRAND else ''}')
        if c.get("mint") and not c["mint"].startswith("DRYRUN"):
            body += f'<p><code>{e(c["mint"])}</code></p>'
        page(f"coin-{c['id']}", c["name"], body + "</div>", BG_ROTATION[i % len(BG_ROTATION)])
    live = {Path(config.IMAGES / c["image"]).stem + ".jpg" for c in allc if c.get("image")}
    for p in (OUT / "img" / "coins").glob("*.jpg"):
        if p.name not in live:
            p.unlink()
    keep = {f"coin-{c['id']}.html" for c in allc}
    for p in OUT.glob("coin-*.html"):
        if p.name not in keep:
            p.unlink()

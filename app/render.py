"""Put Burmese text, logo, real bag, repack photo and prices on top of the GPT background."""
import html as H
import re
import pathlib
import random

ROOT = pathlib.Path(__file__).resolve().parent.parent
T = ROOT / "templates"
A = "../assets"

PAWP = '<svg viewBox="0 0 64 64" fill="{c}"><ellipse cx="32" cy="43" rx="14" ry="12"/><ellipse cx="14" cy="27" rx="6" ry="8" transform="rotate(-15 14 27)"/><ellipse cx="26" cy="16" rx="6" ry="8"/><ellipse cx="38" cy="16" rx="6" ry="8"/><ellipse cx="50" cy="27" rx="6" ry="8" transform="rotate(15 50 27)"/></svg>'
CHECK = '<svg viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12l5 5 9-10"/></svg>'
CART = '<svg viewBox="0 0 48 48" fill="none" stroke="#fff" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"><path d="M4 8h6l5 22h22l5-15H13"/><circle cx="18" cy="38" r="3"/><circle cx="34" cy="38" r="3"/></svg>'
HEART = '<svg viewBox="0 0 48 44" fill="none" stroke="{c}" stroke-width="4" stroke-linejoin="round"><path d="M24 40S4 28 4 15C4 8 9 4 15 4c4 0 7 2 9 6 2-4 5-6 9-6 6 0 11 4 11 11 0 13-20 25-20 25z"/></svg>'
SWOOSH = '<svg viewBox="0 0 400 30" preserveAspectRatio="none"><path d="M6 20 Q 200 2 394 16" fill="none" stroke="{c}" stroke-width="9" stroke-linecap="round"/></svg>'
DASHES = '<svg viewBox="0 0 80 80" fill="none" stroke="{c}" stroke-width="6" stroke-linecap="round"><path d="M10 50 L30 10"/><path d="M34 58 L62 26"/><path d="M44 72 L74 60"/></svg>'
BULB = '<svg viewBox="0 0 100 120"><g stroke="#1D3A6E" stroke-width="5" stroke-linecap="round"><path d="M50 4v10M14 18l8 8M86 18l-8 8M4 52h10M86 52h10"/></g><path d="M50 22a30 30 0 0 0-18 54c4 3 6 8 6 12h24c0-4 2-9 6-12a30 30 0 0 0-18-54z" fill="#FFD43B" stroke="#1D3A6E" stroke-width="5"/><rect x="37" y="92" width="26" height="8" rx="3" fill="#9CC3F0" stroke="#1D3A6E" stroke-width="4"/><rect x="40" y="102" width="20" height="8" rx="3" fill="#9CC3F0" stroke="#1D3A6E" stroke-width="4"/></svg>'
MEGA = '<svg viewBox="0 0 120 110"><g transform="rotate(-18 60 55)"><rect x="12" y="40" width="22" height="34" rx="6" fill="#1D3A6E"/><path d="M34 40 L92 14 V100 L34 74 Z" fill="#F07A1A" stroke="#1D3A6E" stroke-width="5" stroke-linejoin="round"/><ellipse cx="92" cy="57" rx="9" ry="43" fill="#F5B321" stroke="#1D3A6E" stroke-width="5"/><path d="M26 74 l10 26 h12 l-6 -26" fill="#1D3A6E"/></g></svg>'
CAL = ('<svg viewBox="0 0 100 100"><rect x="8" y="14" width="84" height="78" rx="12" fill="#fff" stroke="#1D3A6E" stroke-width="5"/>'
       '<path d="M8 26a12 12 0 0 1 12-12h60a12 12 0 0 1 12 12v12H8z" fill="#F07A1A" stroke="#1D3A6E" stroke-width="5"/>'
       '<g stroke="#1D3A6E" stroke-width="6" stroke-linecap="round"><path d="M30 6v16M70 6v16"/></g><g fill="#1D3A6E">'
       + "".join(f'<rect x="{20+c*16}" y="{48+r*14}" width="10" height="9" rx="2"/>' for r in range(3) for c in range(4)) + "</g></svg>")

_s = 'fill="none" stroke="#1D3A6E" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"'
ICONS = {
    "weight": f'<svg viewBox="0 0 48 48" {_s}><rect x="8" y="8" width="32" height="32" rx="7"/><path d="M17 20a7 7 0 0 1 14 0"/><path d="M24 20l3-4"/><circle cx="24" cy="30" r="3"/></svg>',
    "hairball": f'<svg viewBox="0 0 48 48" {_s}><circle cx="24" cy="26" r="13"/><path d="M14 20c6 2 14 2 20 0M13 28c7 3 15 3 22 0M20 14c-2 8-2 16 2 24M28 14c2 8 2 16-2 24"/></svg>',
    "urinary": f'<svg viewBox="0 0 48 48" {_s}><path d="M24 6C18 16 12 22 12 30a12 12 0 0 0 24 0c0-8-6-14-12-24z"/><path d="M19 31a5 5 0 0 0 5 5"/></svg>',
    "odour": f'<svg viewBox="0 0 48 48" {_s}><path d="M10 38c0-16 10-26 28-28-2 18-12 28-28 28z"/><path d="M10 38L28 20"/></svg>',
    "shield": f'<svg viewBox="0 0 48 48" {_s}><path d="M24 5l15 6v11c0 10-6 17-15 21C15 39 9 32 9 22V11z"/><path d="M17 24l5 5 9-10"/></svg>',
    "brain": f'<svg viewBox="0 0 48 48" {_s}><path d="M18 10a6 6 0 0 0-6 6 6 6 0 0 0-3 10 6 6 0 0 0 5 10 6 6 0 0 0 10 2V12a6 6 0 0 0-6-2zM30 10a6 6 0 0 1 6 6 6 6 0 0 1 3 10 6 6 0 0 1-5 10 6 6 0 0 1-10 2"/></svg>',
    "tummy": f'<svg viewBox="0 0 48 48" {_s}><path d="M20 6v8c0 4-8 6-8 16a12 12 0 0 0 24 0c0-6-4-8-8-8s-6-2-6-6V6"/></svg>',
    "coat": f'<svg viewBox="0 0 48 48" {_s}><path d="M24 6l3 9 9 3-9 3-3 9-3-9-9-3 9-3z"/><path d="M37 30l1.5 4 4 1.5-4 1.5L37 41l-1.5-4-4-1.5 4-1.5z"/></svg>',
    "skin": f'<svg viewBox="0 0 48 48" {_s}><circle cx="24" cy="24" r="15"/><path d="M17 27c2 4 12 4 14 0M18 19h.01M30 19h.01"/></svg>',
    "mineral": f'<svg viewBox="0 0 48 48" {_s}><path d="M24 6v34M10 40h28M12 14h24M12 14l-5 12h10zM36 14l-5 12h10z"/></svg>',
}

WRAP = '''<script>document.querySelectorAll("[data-t]").forEach(function(el){var on=false;
el.innerHTML=el.textContent.trim().split(" ").map(function(w){var s=w.charAt(0)=="*",e=w.length>1&&w.charAt(w.length-1)=="*";
if(s)on=true;var c=on;if(e||(s&&w.length>1&&w.slice(1).indexOf("*")>-1))on=false;w=w.replace(/\\*/g,"");
return "<span style=\\"white-space:nowrap\\""+(c?" class=hl":"")+">"+w+"</span>"}).join(" ")});
document.fonts.ready.then(function(){document.querySelectorAll("[data-max]").forEach(function(el){var m=+el.getAttribute("data-max"),f=parseFloat(getComputedStyle(el).fontSize);
while(el.offsetHeight>m&&f>30){f-=2;el.style.fontSize=f+"px";}});});</script>'''


def paws(c, spots):
    return "".join(f'<div class="paw" style="left:{x}px;top:{y}px;width:{w}px;transform:rotate({r}deg)">{PAWP.format(c=c)}</div>' for x, y, w, r in spots)


def esc(x):
    import re
    t = H.escape(str(x or ""), quote=False)
    # keep runs of English words/numbers together, e.g. "Regular Fit 32" never splits over two lines
    return re.sub(r"(?<=[A-Za-z0-9&*])\s+(?=[A-Za-z0-9&*])", "\u00a0", t)


def money(n):
    return f"{int(round(n)):,}"


def price_pills(sizes, discount=0):
    out = []
    for s in sizes[:2]:
        if discount:
            new = round(s["price"] * (100 - discount) / 100 / 100) * 100
            out.append(f'<div class="p pill"><span class=w>{esc(s["label"])}</span><span class=d></span><span class=col><s>{money(s["price"])}</s><b>{money(new)}</b></span><small>ကျပ်</small></div>')
        else:
            out.append(f'<div class="p pill"><span class=w>{esc(s["label"])}</span><span class=d></span><b>{money(s["price"])}</b><small>ကျပ်</small></div>')
    return "".join(out)


def chk(items):
    return "".join(f'<div class=chk><i>{CHECK}</i><span>{esc(t)}</span></div>' for t in items)


def build(post, product, scene_path, settings):
    """Return (template_name, values)."""
    cat = post["category"]
    t = post.get("text", {})
    sizes = post.get("sizes", [])
    v = dict(SCENE=scene_path, SCENE_IMG=scene_path, LOGO=f'<img src="{A}/brand/logo_circle.png">',
             LOGO_IMG=f"{A}/brand/logo_circle.png", BRAND_IMG=f"{A}/brand/brand_royalcanin.png",
             BAR1=esc(settings["footer"][0]), BAR2=esc(settings["footer"][1]), CART=CART, WRAP=WRAP)
    bag = f"{A}/products/{product['bag']}" if product else ""
    if cat == "product":
        v["LAYOUT"] = post.get("layout", "")
        sub = t.get("subtext") or ""
        for nm in sorted({product["key"], product["key"].replace("Regular ", ""), product["sheet_name"]}, key=len, reverse=True):
            sub = sub.replace(nm, "")
        sub = re.sub(r"\s{2,}", " ", sub).strip(" ,၊။—-")
        sub = re.sub(r"^(က|ဟာ|သည်)\s+", "", sub)
        v.update(HEADLINE=esc(t.get("headline")), SUBTEXT=esc(sub), TITLE_EN=esc(product["key"]),
                 BENEFITS="".join(f'<div class=b><div class=ic>{ICONS.get(f["icon"], ICONS["coat"])}</div><div class=t><b>{esc(f["en"])}</b><span data-t>{esc(f["mm"])}</span></div></div>' for f in product["facts"][:3]),
                 BAG_IMG=bag, BAG_LABEL="", PRICES=price_pills(sizes),
                 PACK=(f'<div class="pack"><img src="{A}/products/{product["pack"]}"><div>ခွဲထုပ် {esc(" / ".join(s["label"] for s in reversed(sizes[:2])))}</div></div>' if product.get("pack") else ""))
        return "product", v
    if cat == "catalog" and post.get("layout") in ("shelf", "board"):
        its = post.get("catalog", [])[:6]
        show = [it for it in its if it["key"] in ("Regular Fit 32", "Kitten", "Persian")]
        show = (show + [it for it in its if it not in show])[:3]
        show = [show[1], show[0], show[2]] if len(show) == 3 else show  # most popular in the middle
        bags = "".join(f'<img src="{A}/products/{it["bag"]}">' for it in show)

        def price(it, grams):
            z = next((z for z in it["sizes"] if z.get("grams", 0) >= 900) if grams == 1000 else
                     (z for z in it["sizes"] if z.get("grams", 0) < 900), None)
            return f'<b>{money(z["price"])}</b>' if z else "–"
        labels = "".join(f'<tr><td class=n><i>✓</i>{esc(SHORT.get(it["key"], it["key"]))}</td>'
                         f'<td class=p>{price(it, 1000)}</td><td class=p>{price(it, 400)}</td></tr>' for it in its)
        b = post.get("board")
        if post.get("layout") == "board" and b:
            b = refine_board(b, (T / scene_path).resolve())
            # the image is 1080 wide and shown from the top, so image fractions map straight to page pixels
            x0, y0, x1, y1 = b[0] * 1080, b[1] * 1620, b[2] * 1080, min(b[3] * 1620, 1228)
            h = y1 - y0
            top = max(y0 + 60, y0 + h * 0.09)  # leave room for the cat's paws on the top edge
            liststyle = (f"left:{x0 + 16:.0f}px;top:{top:.0f}px;width:{x1 - x0 - 32:.0f}px;height:{y1 - top - 8:.0f}px;"
                         "background:transparent;border:0;box-shadow:none;padding:0")
            room = 1070 - (x1 + 10)
            if room < 440:  # keep the bags off the board
                threestyle = f"transform:scale({max(room, 300) / 440:.3f});transform-origin:right bottom"
        else:
            liststyle = ""
        v.update(THREESTYLE=locals().get("threestyle", ""), HEADLINE=esc(t.get("headline")), SUBTEXT=esc(t.get("subtext")), BAGS=bags, LABELS=labels, LISTSTYLE=liststyle)
        return "catalog_shelf", v
    if cat == "catalog":
        items = []
        for it in post.get("catalog", []):
            pr = "".join(f'<div>{esc(z["label"])} <b>{money(z["price"])}</b> <small>ကျပ်</small></div>'
                         for z in sorted(it["sizes"][:2], key=lambda z: -z.get("grams", 0)))
            items.append(f'<div class=it><img src="{A}/products/{it["bag"]}"><div class=nm>{esc(it["key"])}</div><div class=fr>{esc(it.get("short", ""))}</div><div class=pr>{pr}</div></div>')
        v.update(HEADLINE=esc(t.get("headline")), SUBTEXT=esc(t.get("subtext")), ITEMS="".join(items))
        return "catalog", v
    if cat == "sale":
        d = int(post.get("discount") or 0)
        pts = []
        import math
        for i in range(32):
            r = 50 if i % 2 == 0 else 41
            a = math.pi * 2 * i / 32
            pts.append(f"{50+r*math.cos(a):.1f},{50+r*math.sin(a):.1f}")
        v.update(PAWS=paws("#F5B321", [(900, 1120, 60, 20)]), CONF="", RIBBON=esc(t.get("headline") or "အထူး လျှော့ဈေး"),
                 WHEN=esc(t.get("until") or ""), STAR=f'<polygon points="{" ".join(pts)}" fill="#F5B321"/><circle cx="50" cy="50" r="37" fill="none" stroke="#fff" stroke-width="1.6" stroke-dasharray="3 3"/>',
                 OFF_TOP="&nbsp;", OFF=f"{d}%", BAG_IMG=bag, PRICES=price_pills(sizes, d), BUTTON="Messenger မှာ မှာယူလိုက်ပါ")
        return "sale", v
    if cat == "education":
        tips = t.get("tips") or []
        v.update(PAWS=paws("#9CC3F0", [(980, 40, 56, 20), (720, 1240, 60, 15)]), BULB=BULB, SW=SWOOSH.format(c="#F5B321"),
                 HEART=HEART.format(c="#E8792B"), HEART_NAVY=HEART.format(c="#1D3A6E"), HEADLINE=esc(t.get("headline")),
                 SUBLINE=esc(t.get("subtext")), TIPS=chk(tips[:4]), PAW_W=PAWP.format(c="#fff"),
                 TAG="Mi Mee ရဲ့<br>အကြံပြုချက်")
        return "education", v
    if cat == "new_arrival":
        v.update(PAWS=paws("#B9A6EE", [(60, 1180, 70, -20), (960, 560, 50, 20)]), DASHES=DASHES.format(c="#6E56CF"),
                 HEART=HEART.format(c="#6E56CF"), SW=SWOOSH.format(c="#F5B321"), HEADLINE=esc(t.get("headline") or "ပစ္စည်းအသစ် *ရောက်ပြီ!*"),
                 TITLE_EN=esc(product["key"]), SUBTEXT=esc(t.get("subtext")), FACTS=chk([f["mm"] for f in product["facts"][:3]]),
                 PRICES=price_pills(sizes), BAG_IMG=bag, BUTTON="အရင်ဆုံး စမ်းကြည့်လိုက်ပါ")
        return "new_arrival", v
    if cat == "announcement":
        lines = t.get("lines") or []
        v.update(PAWS=paws("#F5C65A", [(960, 320, 56, 20)]), DASHES=DASHES.format(c="#F5B321"), MEGA=MEGA, CAL=CAL,
                 HEART=HEART.format(c="#E8792B"), KICKER="ကြေညာချက်", HEADLINE=esc(t.get("headline")),
                 BODY="".join(f"<div class=ln>{esc(x)}</div>" for x in lines[:3]), THANKS="အားပေးမှုအတွက် ကျေးဇူးတင်ပါတယ်")
        return "announcement", v
    # meme / cute
    v.update(PAWS=paws("#1D3A6E", [(940, 1080, 60, 20)]), DASHES=DASHES.format(c="#1D3A6E"),
             CAPTION=esc(t.get("headline")), BOTTOM=esc(t.get("bubble")))
    return "meme", v


ACCENTS = {"red": (215, 38, 46), "orange": (232, 121, 43), "teal": (14, 124, 138), "purple": (110, 86, 207)}
ACCENT_CHOICES = {"product": ["red", "orange", "teal"], "education": ["orange", "teal", "red"], "meme": ["orange", "red", "teal"],
                  "cute": ["orange", "red", "teal"], "sale": ["orange", "red"], "new_arrival": ["purple", "orange"],
                  "announcement": ["orange", "teal", "red"]}


def pick_accent(category, scene_file):
    """Pick the accent colour that stands out best against the picture behind the headline."""
    try:
        from PIL import Image
        im = Image.open(scene_file).convert("RGB")
        w, h = im.size
        r, g, b = im.crop((0, 0, w, int(h * 0.4))).resize((1, 1)).getpixel((0, 0))
    except Exception:
        return None
    choices = ACCENT_CHOICES.get(category, ["orange"])
    dist = lambda n: sum((a - c) ** 2 for a, c in zip(ACCENTS[n], (r, g, b)))
    # keep the category's theme colour when it is clearly visible; otherwise use the one that stands out most
    best = choices[0] if dist(choices[0]) >= 15000 else max(choices, key=dist)
    return "#%02x%02x%02x" % ACCENTS[best]


def _lum(rgb):
    def ch(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def pick_text_colour(scene_file):
    """Headline colour with the best contrast against the wall behind it (navy, dark brown or white)."""
    try:
        from PIL import Image
        im = Image.open(scene_file).convert("RGB")
        w, h = im.size
        bg = im.crop((0, int(h * 0.05), w, int(h * 0.42))).resize((1, 1)).getpixel((0, 0))
    except Exception:
        return None
    cands = {"#1D3A6E": (29, 58, 110), "#3A2418": (58, 36, 24), "#FFFFFF": (255, 255, 255)}
    if bg[2] > bg[0] + 25:      # bluish wall: navy blends in, use charcoal
        return "#262626" if _lum(bg) > 0.25 else "#FFFFFF"
    lb = _lum(bg)
    ratio = lambda c: (max(lb, _lum(c)) + 0.05) / (min(lb, _lum(c)) + 0.05)
    if ratio(cands["#1D3A6E"]) >= 5.5:
        return "#1D3A6E"
    return max(cands, key=lambda k: ratio(cands[k]))


MEASURE = """(face) => {
  const img = document.querySelector('.bgimg') || document.querySelector('.scene');
  if (!img || !face) return 0;
  const r = img.getBoundingClientRect(), st = getComputedStyle(img);
  const nw = img.naturalWidth, nh = img.naturalHeight, s = Math.max(r.width / nw, r.height / nh);
  const pos = st.objectPosition.split(' ').map(v => v.endsWith('%') ? parseFloat(v) / 100 : (v == 'center' ? .5 : (v == 'top' || v == 'left') ? 0 : 1));
  const ox = r.left + (r.width - nw * s) * pos[0], oy = r.top + (r.height - nh * s) * (pos[1] ?? .5);
  let x0 = face[0], x1 = face[2];
  if (document.body.classList.contains('mirror')) { x0 = 1 - face[2]; x1 = 1 - face[0]; }
  const f = {l: ox + x0 * nw * s, t: oy + face[1] * nh * s, r: ox + x1 * nw * s, b: oy + face[3] * nh * s};
  const fa = Math.max(1, (f.r - f.l) * (f.b - f.t));
  let worst = 0;
  document.querySelectorAll('h1,.sub,.top,.ben .b,.prices .pill,.bag,.pack,.bub,.card,.chk,.tips,.ban,.body,.annbox,.ribbon,.star,.btn,.bags img,.lab,.three img,.list table').forEach(el => {
    const e = el.getBoundingClientRect();
    if (!e.width || !e.height) return;
    const w = Math.min(f.r, e.right) - Math.max(f.l, e.left), h = Math.min(f.b, e.bottom) - Math.max(f.t, e.top);
    if (w > 0 && h > 0) worst = Math.max(worst, w * h / fa);
  });
  return worst;
}"""

EXTRA_CSS = """<style>.mirror .bgimg,.mirror .scene{transform:scaleX(-1)}
.bubl .bub{left:30px;right:auto}.bubl .bub svg{left:auto;right:30px;transform:scaleX(-1)}
.bubt .bub{top:420px}.bubb .bub{top:900px}</style>"""


def refine_board(b, path):
    """The AI's board box is rough: walk over the white surface to find its real top and bottom edges."""
    try:
        from PIL import Image
        im = Image.open(path).convert("RGB")
        W, H = im.size
        px = im.load()
        white = lambda x, y: min(px[x, y]) > 215 and max(px[x, y]) - min(px[x, y]) < 30
        tops, bots = [], []
        for fx in (0.18, 0.5, 0.82):
            x = int((b[0] + (b[2] - b[0]) * fx) * W)
            y = int((b[1] + (b[3] - b[1]) * 0.5) * H)
            if not (0 <= x < W and 0 <= y < H) or not white(x, y):
                continue
            t = y
            while t > 0 and white(x, t - 1):
                t -= 1
            d = y
            while d < H - 1 and white(x, d + 1):
                d += 1
            tops.append(t / H)
            bots.append(d / H)
        if tops:
            b = [b[0], min(tops), b[2], max(bots)]
        lefts, rights = [], []
        for fy in (0.6, 0.75, 0.9):
            y = int((b[1] + (b[3] - b[1]) * fy) * H)
            x = int((b[0] + b[2]) / 2 * W)
            if not (0 <= y < H) or not white(x, y):
                continue
            l = x
            while l > 0 and white(l - 1, y):
                l -= 1
            r = x
            while r < W - 1 and white(r + 1, y):
                r += 1
            lefts.append(l / W)
            rights.append(r / W)
        if lefts:
            b = [max(lefts), b[1], min(rights), b[3]]
    except Exception as e:
        print("board refine failed:", e)
    return b


SHORT = {"Regular Fit 32": "Fit 32", "Hair & Skin Care": "Hair & Skin", "Urinary Care": "Urinary"}


def variants(post):
    """Layout options to try, so the text never covers the cat's face."""
    if post["category"] == "product":
        first = post.get("layout", "")
        lays = [first] + [l for l in ("", "lb", "lc") if l != first]
        return [(l, m) for m in ("", "mirror") for l in lays]
    if post["category"] in ("meme", "cute"):
        return [(b, m) for m in ("", "mirror") for b in ("", "bubl", "bubt", "bubb")]
    if post["category"] == "catalog" and post.get("layout") in ("shelf", "board"):
        return [("", "")]  # the cat must stay on the left, the title is on the right
    return [("", ""), ("", "mirror")]


def render(post, product, scene_path, settings, out_path):
    from playwright.sync_api import sync_playwright
    import os
    face = post.get("face")
    if face is None:
        from app import ai
        face = ai.find_face((T / scene_path).resolve(), settings)
        if face:
            post["face"] = face
    tmp = T / f"_tmp_{post['id']}.html"
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None, args=["--no-sandbox", "--allow-file-access-from-files"])
            pg = b.new_page(viewport={"width": 1080, "height": 1350})
            best = None
            for lay, mir in (variants(post) if face else [(post.get("layout", ""), post.get("mirror", ""))]):
                trial = dict(post)
                if post["category"] == "product":
                    trial["layout"] = lay
                name, vals = build(trial, product, scene_path, settings)
                page_html = (T / f"{name}.html").read_text()
                for k, x in vals.items():
                    page_html = page_html.replace("{{" + k + "}}", str(x))
                acc = pick_accent(post["category"], (T / scene_path).resolve())
                txt = pick_text_colour((T / scene_path).resolve())
                extra = EXTRA_CSS
                if txt:
                    extra += f"<style>h1,.sub,.name,.mm{{color:{txt} !important}}</style>"
                if acc:
                    extra += f"<style>.hl{{color:{acc} !important}}</style>"
                page_html = page_html.replace("</head>", extra + "</head>", 1)
                cls = " ".join(c for c in (mir, lay if post["category"] != "product" else "") if c)
                if cls:
                    page_html = page_html.replace("<body", f'<body data-x="1"', 1)
                    page_html += f"<script>document.body.classList.add(...{cls.split()!r})</script>"
                tmp.write_text(page_html)
                pg.goto(tmp.as_uri())
                pg.wait_for_timeout(800)
                cover = pg.evaluate(MEASURE, face) if face else 0
                print(f"layout {lay or '-'} {mir or '-'}: face covered {cover:.0%}")
                if best is None or cover < best[0]:
                    best = (cover, lay, mir)
                    pg.screenshot(path=str(out_path), type="jpeg", quality=90)
                if cover <= 0.03:
                    break
            b.close()
        if best and post["category"] == "product":
            post["layout"] = best[1]
        if best:
            post["mirror"] = best[2]
            post["face_cover"] = round(best[0], 3)
    finally:
        tmp.unlink(missing_ok=True)
    return out_path

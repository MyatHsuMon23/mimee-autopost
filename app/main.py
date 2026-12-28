"""Mi Mee Store auto-poster.

python -m app.main plan    -> make next week's posts, send previews to Telegram
python -m app.main poll    -> read Telegram buttons/messages, publish approved posts when their time comes
python -m app.main demo    -> render a sample without calling any API (for testing templates)
"""
import datetime as dt
import io
import json
import os
import pathlib
import random
import re
import sys
import time
import traceback

import requests

from . import ai, render, tg

ROOT = pathlib.Path(__file__).resolve().parent.parent
CFG = ROOT / "config"
DATA = ROOT / "data"
POSTS = DATA / "posts"
OUT = ROOT / "out"
POSTS.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)
SETTINGS = json.loads((CFG / "settings.json").read_text())
PRODUCTS = json.loads((CFG / "products.json").read_text())
CHARS = json.loads((CFG / "characters.json").read_text())
TZ = dt.timezone(dt.timedelta(minutes=SETTINGS["timezone_offset_minutes"]))
MM_DIGITS = str.maketrans("0123456789", "၀၁၂၃၄၅၆၇၈၉")
DAYS_MM = ["တနင်္လာ", "အင်္ဂါ", "ဗုဒ္ဓဟူး", "ကြာသပတေး", "သောကြာ", "စနေ", "တနင်္ဂနွေ"]


def now():
    return dt.datetime.now(TZ)


def load_json(p, default):
    try:
        return json.loads(pathlib.Path(p).read_text())
    except Exception:
        return default


def save_json(p, d):
    pathlib.Path(p).write_text(json.dumps(d, ensure_ascii=False, indent=1))


def all_posts():
    return [load_json(f, {}) for f in sorted(POSTS.glob("*.json"))]


def remove_images(post, keep_final=False):
    """Delete a post's picture files to keep the repository small (the small post record stays)."""
    names = [f"{post['id']}_bg.jpg"] + ([] if keep_final else [f"{post['id']}.jpg"])
    for n in names:
        (OUT / n).unlink(missing_ok=True)


def save_post(p):
    save_json(POSTS / f"{p['id']}.json", p)


def get_post(pid):
    return load_json(POSTS / f"{pid}.json", None)


def product_by_key(key):
    for p in PRODUCTS:
        if key and key.lower() in (p["key"].lower(), p["sheet_name"].lower()):
            return p
    return None


def when_text(iso):
    t = dt.datetime.fromisoformat(iso)
    h = t.hour % 12 or 12
    part = "ညနေ" if 12 <= t.hour < 18 else ("ည" if t.hour >= 18 else "မနက်")
    return f"{DAYS_MM[t.weekday()]} ({t.day}.{t.month}) {part} {h}:{t.minute:02d}"


# ---------- prices & stock from OneDrive (through the Make "MiMee Prices" webhook) ----------
def size_label(s):
    s = str(s).strip().lower().replace(" ", "")
    m = re.match(r"([\d.]+)(kg|g)", s)
    if not m:
        return s
    v, u = float(m.group(1)), m.group(2)
    grams = v * 1000 if u == "kg" else v
    if grams >= 950:
        return f"{round(grams / 1000)}kg" if abs(grams / 1000 - round(grams / 1000)) < 0.05 else f"{grams/1000:g}kg"
    return f"{int(grams)}g"


def load_prices():
    """Returns {sheet_name: [{"label","price","grams","packs"}]} for sizes that have a price and stock."""
    url = os.environ.get("MAKE_PRICES_URL", "").strip()
    if not url:
        return load_json(CFG / "prices_fallback.json", {})
    import openpyxl
    r = requests.post(url, json={"key": os.environ.get("MAKE_KEY", "")}, timeout=120)
    r.raise_for_status()
    wb = openpyxl.load_workbook(io.BytesIO(r.content), data_only=True, read_only=True)
    today = now().date()

    def rows(name):
        if name not in wb.sheetnames:
            return []
        it = wb[name].iter_rows(values_only=True)
        head = [str(h or "").strip() for h in next(it)]
        return [dict(zip(head, row)) for row in it]

    stock = {}
    for row in rows("Stock"):
        if row.get("Product") and row.get("Size"):
            stock[(str(row["Product"]).strip(), size_label(row["Size"]))] = row.get("Packs left")
    out = {}
    for row in rows("Prices"):
        prod, size, price = row.get("Product"), row.get("Size"), row.get("Price (MMK)")
        if not prod or not size or not isinstance(price, (int, float)) or price <= 0:
            continue
        fr, un = row.get("Price from"), row.get("Price until")
        if isinstance(fr, dt.datetime) and fr.date() > today:
            continue
        if isinstance(un, dt.datetime) and un.date() < today:
            continue
        lab = size_label(size)
        packs = stock.get((str(prod).strip(), lab))
        if isinstance(packs, (int, float)) and packs <= 0:
            continue
        grams = float(re.sub(r"[^\d.]", "", lab)) * (1000 if lab.endswith("kg") else 1)
        lst = out.setdefault(str(prod).strip(), [])
        lst[:] = [x for x in lst if x["label"] != lab] + [{"label": lab, "price": float(price), "grams": grams}]
    for v in out.values():
        v.sort(key=lambda x: x["grams"])
    return out


# ---------- writing the post ----------
WRITE_RULES = """You write Facebook posts for "Mi Mee Store", a small shop in Yangon, Myanmar that sells ORIGINAL Royal Canin cat food,
repacked by Mi Mee Store from original 10kg bags into smaller packs, delivered inside Yangon, paid by COD or KPay.
Write natural, warm, everyday spoken Burmese (Unicode) the way Yangon cat owners talk. Short, clear, friendly. No odd or bookish words.
Write the cat names in English letters: Mango, Luna, Snowy, Bobo (never transliterate Luna).
Mark ONE short key phrase in the headline with *asterisks* (it becomes the accent colour).
Talk to the cat OWNER (the reader), not to the cat. Never use "<cat name> ရေ" anywhere (it sounds unnatural). In product, sale, new arrival, education and announcement posts do NOT use the
cat character's name (no "Mango ရေ", "Luna လို"); talk about "ကြောင်လေး" in general. In meme and cute posts the cat's name is fine.
Do NOT open with a greeting that mentions the city (no "ရန်ကုန်မြို့က/ရှိ ... တို့ရေ"); do not mention Yangon, delivery or payment in your text.
Word rules: a food pack is "အစာထုပ်" (NEVER "စာအုပ်", which means book); say "ငွေချေ" not "ငွေချေရာမှာ ငွေသား".
Headlines must be SHORT (max 6 words, fits in 2 lines). Use simple correct Burmese spelling; no English mixed into Burmese words,
no symbols or numbers inside words. Before answering, re-read every Burmese line and fix anything unnatural or misspelled.
Product claims: use ONLY the facts given below, never add other health claims, never say it treats/cures/prevents a disease,
never say the repacks are packed by Royal Canin. For any health problem tell owners to see a vet.
Do not invent prices, discounts, dates or stock: use only what is given.
Use ONLY Burmese and English (mostly Burmese). NEVER use any other language or script (no Korean, Chinese, Japanese, Thai, Hindi, etc.).
Mention seeing a vet only in health-related education posts, not in memes or cute posts.
FACTS: never state any health, nutrition or product fact that is not in the allowed product facts or verified education points given here.
Memes and cute posts must not contain health or product claims at all.
Every sentence must make clear sense and fit this post's topic and picture; no random, poetic or confusing lines.
Return ONLY valid JSON."""

FIELDS = {
    "product": '"headline": hook question or line about the cat owner\'s worry (max 8 words), "subtext": short line saying what the food does and who it is for (max 9 words; do NOT write the product name, it is added after your text automatically)',
    "education": '"headline": title for the given topic (max 6 words), "subtext": one short friendly line (max 7 words), "tips": exactly 4 tips (each one clear, helpful sentence, max 14 words) that say ONLY what the given verified points say, in natural Burmese. Do not add any other advice, numbers or claims',
    "meme": '"headline": the set-up: a REAL, funny everyday moment every Burmese cat owner has lived (max 9 words), "bubble": the cat\'s punchline (max 6 words). Write like a witty Yangon friend posting on Facebook, natural spoken Burmese with slang if it fits, never stiff or robotic, never explain the joke. Good examples (do not copy, write new ones): headline "၅ မိနစ်လောက်ပဲ အပြင်ထွက်သွားတာ…" bubble "၃ နှစ်လောက် ပျောက်သွားတယ်ထင်နေပြီ 😿"; headline "ဗိုက်ကို ပွတ်ခွင့်ပေးတယ်ထင်ပြီး လက်လှမ်းလိုက်တာ…" bubble "ထောင်ချောက်ပါ 😼"; headline "ဈေးကြီးတဲ့ ကြောင်အိပ်ရာ ဝယ်ပေးလိုက်တယ်" bubble "သေတ္တာခွံက ပိုကောင်းတယ် 📦"',
    "cute": '"headline": a sweet warm line about life with a cat (max 9 words), "bubble": what the cat "says" (max 6 words)',
    "catalog": '"headline": catchy line inviting owners to choose the right Royal Canin for their cat (max 8 words), "subtext": ONE useful line for customers, e.g. that the original 10kg bags are repacked into 1kg and 400g, or that there is a food for every cat (max 9 words). Never repeat the owner\'s request words (such as "in one picture/post"); speak to the customer',
    "sale": '"headline": short ribbon text for the sale (max 4 words), "until": the end date in Burmese as given (or empty)',
    "new_arrival": '"headline": "ပစ္စည်းအသစ် *ရောက်ပြီ!*" or similar (max 4 words), "subtext": what it is for (max 7 words)',
    "announcement": '"headline": announcement title (max 5 words), "lines": 2-3 short lines with the exact details given',
}


FOREIGN = re.compile(r"[\uAC00-\uD7AF\u1100-\u11FF\u3040-\u30FF\u3400-\u9FFF\u0E00-\u0E7F\u0900-\u097F]")


def has_foreign(obj):
    return bool(FOREIGN.search(json.dumps(obj, ensure_ascii=False)))


def strip_foreign(obj):
    if isinstance(obj, str):
        return re.sub(r"\s{2,}", " ", FOREIGN.sub("", obj))
    if isinstance(obj, list):
        return [strip_foreign(x) for x in obj]
    if isinstance(obj, dict):
        return {k: strip_foreign(v) for k, v in obj.items()}
    return obj


def gemini_clean(prompt):
    """Ask Gemini; if it slips in Korean/Chinese/Thai etc., ask again, and remove any that remain."""
    out = ai.write_json(prompt, SETTINGS)
    for _ in range(2):
        if not has_foreign(out):
            break
        out = ai.write_json(prompt + "\n\nIMPORTANT: your last answer contained Korean/Chinese/Thai characters. Use ONLY Burmese and English.",
                            SETTINGS)
    return strip_foreign(out)


NAME_RE = re.compile(r"(Mango|Luna|Snowy|Bobo)\s*(ရေ|လို|လေးက|လေး|ရဲ့|က)?[\s,၊]*")


VOC_RE = re.compile(r"(Mango|Luna|Snowy|Bobo)\s*ရေ[\s,၊]*")


def strip_vocative(obj):
    if isinstance(obj, str):
        return VOC_RE.sub("", obj).strip()
    if isinstance(obj, list):
        return [strip_vocative(x) for x in obj]
    if isinstance(obj, dict):
        return {k: strip_vocative(v) for k, v in obj.items()}
    return obj


def strip_names(obj):
    if isinstance(obj, str):
        return NAME_RE.sub("", obj).strip()
    if isinstance(obj, list):
        return [strip_names(x) for x in obj]
    if isinstance(obj, dict):
        return {k: strip_names(v) for k, v in obj.items()}
    return obj


def owner_rules():
    rules = load_json(DATA / "rules.json", [])
    if not rules:
        return ""
    return "\nThe shop OWNER's own rules (always follow them exactly; they override anything above):\n" + \
        "\n".join(f"- {r}" for r in rules)


def write_post(post, product, recent, extra=""):
    facts = "; ".join(f'{f["en"]} ({f["mm"]})' for f in product["facts"]) if product else ""
    sizes = ", ".join(f'{s["label"]} = {render.money(s["price"])} ကျပ်' for s in post.get("sizes", []))
    prompt = f"""{WRITE_RULES}{owner_rules()}

Category: {post['category']}
Cat in the picture: {post['character'] if post['character'] in CHARS else 'a funny cat (not one of the shop cats; do not give it a name)'} - pose: {post.get('pose','')}
Product: {product['key'] + ' – for ' + product['for'] if product else ('ALL these Royal Canin foods together: ' + ', '.join(p['key'] + ' (' + p['for'] + ')' for p in PRODUCTS) if post['category'] == 'catalog' else 'none (do not sell in this post)')}
Allowed product facts: {facts or 'none'}
Sizes and prices: {sizes or 'none'}
Discount: {post.get('discount') or 'none'}
Verified education points (use ONLY these facts): {post.get('edu') or 'none'}
Owner's instructions: {extra or 'none'}
Recent headlines (do not repeat): {recent}

Return JSON with: {FIELDS[post['category']]},
"caption": the Facebook caption body in Burmese (40-90 words) in 2-4 short paragraphs. Make it cute and eye-catching with 5-8 fitting emojis
 (e.g. 🐱😻🐾💕✨💧🎉😺; never use 🍽️), put an emoji at the start of most lines. Do NOT write prices, delivery, payment or how-to-order lines:
 they are added automatically after your text.
"pose": one natural happy cat pose in English that fits the picture (real cat behaviour only, e.g. slow blink while purring, kneading a blanket, peeking over a table edge)."""
    out = gemini_clean(prompt)
    if post["category"] != "cute":
        out = strip_names(out)
    else:
        out = strip_vocative(out)
    post["text"] = {k: v for k, v in out.items() if k not in ("caption", "pose")}
    post["caption_body"] = out.get("caption", "").replace("🍽️", "").replace("🍽", "")
    post["caption"] = build_caption(post)
    post.setdefault("pose", pick_pose(post["category"]))


POSES = {
    "product": ["sitting up happily beside the empty space, ears forward, bright cheerful expression, tail curled around its paws",
                "playful crouch on a rug, about to pounce on a small toy, lively and excited",
                "trotting happily toward the camera with tail held high",
                "stretching up with both front paws on the edge of a table, curious and excited, tail up",
                "rubbing its cheek happily against a cushion with tail up, very affectionate"],
    "education": ["drinking water from a wide shallow bowl, tongue just touching the water",
                  "sitting calmly by a sunny window, calm and relaxed",
                  "stretching on a soft rug with front legs forward",
                  "lying on its side relaxed, soft relaxed face",
                  "sitting in a cardboard box, peeking out with curious eyes"],
    "meme": ["extreme wide-angle close-up of the face, nose almost touching the lens, huge round eyes",
             "soaking wet after a bath, fur flat, deeply unimpressed face",
             "smug face with half-closed eyes, judging the camera",
             "shocked face, ears back, mouth slightly open, eyes wide",
             "proudly squeezed into a box that is far too small, looking very satisfied",
             "side-eye glare over its shoulder, extremely suspicious",
             "caught mid-yawn, mouth wide open, looking like it is screaming"],
    "cute": ["kneading a soft blanket, eyes half-closed and content",
             "curled up asleep in a sunny spot",
             "playing with a feather toy, reaching up with one front paw, eyes wide",
             "head tilt with ears perked, ears perked, curious",
             "rolling on its back on a rug, paws curled, playful"],
}
POSES["sale"] = POSES["product"]
POSES["catalog_board"] = ["leaning over the board with both front paws on its top edge, head tilted sweetly, soft happy half-closed eyes",
                         "leaning over the board, paws on top, playful curious look with ears perked, a little head tilt",
                         "resting its chin near its paws on top of the board, gentle slow blink, very cuddly and content"]
POSES["catalog_shelf"] = ["leaning forward over the ledge with both front paws on it, curious happy face", "leaning over the ledge, head tilted, soft loving eyes", "peeking over the ledge, paws resting on it, gentle slow blink"]
POSES["catalog"] = ["sitting proudly, tail curled around its paws, slow blink", "lying in a relaxed loaf, content", "sitting upright, head tilted, curious and happy"]
POSES["new_arrival"] = POSES["product"]
POSES["announcement"] = ["curled up asleep in a cosy bed", "sitting calmly, relaxed", "loaf position on a blanket, content"]


def pick_pose(category):
    used = [p.get("pose") for p in all_posts()[-12:]]
    opts = POSES.get(category, POSES["cute"])
    return min(opts, key=lambda x: (used.count(x), random.random()))


def build_caption(post):
    parts = [post.get("caption_body", "").strip()]
    own = post.get("caption_body", "")
    has_repack = "10kg" in own.replace(" ", "") and "ခွဲထုပ်" in own
    has_msgr = "Messenger" in own

    sizes = post.get("sizes") or []
    if post["category"] in ("product", "sale", "new_arrival") and sizes:
        d = int(post.get("discount") or 0)
        lines = ["💰 ဈေးနှုန်း"]
        for sz in sizes[:2]:
            if d:
                new = round(sz["price"] * (100 - d) / 100 / 100) * 100
                lines.append(f"▫️ {sz['label']} – {render.money(new)} ကျပ် (မူလ {render.money(sz['price'])} ကျပ်)")
            else:
                lines.append(f"▫️ {sz['label']} – {render.money(sz['price'])} ကျပ်")
        parts.append("\n".join(lines))
        labels = " နဲ့ ".join(sz["label"] for sz in sorted(sizes[:2], key=lambda x: -x["grams"]))
        if not has_repack:
            parts.append(f"📦 မူရင်း Royal Canin 10kg အထုပ်ကြီးတွေကို ဝယ်ပြီး {labels} အဖြစ် ခွဲထုပ်ရောင်းတာပါရှင့်")
        parts.append("🚚 ရန်ကုန်မြို့တွင်း အိမ်အရောက် ပို့ပေးပါတယ်\n💳 COD / KPay နဲ့ ငွေချေနိုင်ပါတယ်" + ("" if has_msgr else "\n📩 Page Messenger ကနေ မှာယူနိုင်ပါတယ်"))
    if post["category"] == "catalog":
        lines = ["💰 ဈေးနှုန်းများ"]
        for it in post.get("catalog", []):
            lines.append(f"▫️ {it['key']} – " + " / ".join(f"{z['label']} {render.money(z['price'])}" for z in it["sizes"][:2]) + " ကျပ်")
        parts.append("\n".join(lines))
        if not has_repack:
            parts.append("📦 မူရင်း Royal Canin 10kg အထုပ်ကြီးတွေကို ဝယ်ပြီး 1kg နဲ့ 400g အဖြစ် ခွဲထုပ်ရောင်းတာပါရှင့်")
        parts.append("🚚 ရန်ကုန်မြို့တွင်း အိမ်အရောက် ပို့ပေးပါတယ်\n💳 COD / KPay နဲ့ ငွေချေနိုင်ပါတယ်" + ("" if has_msgr else "\n📩 Page Messenger ကနေ မှာယူနိုင်ပါတယ်"))
    first = parts[0].split("\n") if parts and parts[0] else []
    last = [l for l in first if "Messenger" in l]
    if last and len(parts) > 1:  # her "contact us on Messenger" line goes at the very end
        parts[0] = "\n".join(l for l in first if "Messenger" not in l).strip()
        parts.append("\n".join(last))
    tags = list(SETTINGS["hashtags"])
    if post.get("product") and post["category"] in ("product", "sale", "new_arrival"):
        tags.insert(1, "#RoyalCanin" + re.sub(r"[^A-Za-z0-9]", "", post["product"]))
    parts.append(" ".join(tags))
    return "\n\n".join(x for x in parts if x)


def pick_character(product, category):
    if category == "meme":
        return "MemeCat"
    if product:
        return random.choice(product["character"])
    used = [p.get("character") for p in all_posts()[-6:]]
    return min(CHARS, key=lambda c: (used.count(c), random.random()))


def make_post(category, when, product_key=None, discount=None, extra="", prices=None, refs=None):
    prices = prices if prices is not None else load_prices()
    product = product_by_key(product_key) if product_key else None
    if category in ("product", "sale", "new_arrival") and not product:
        raise ValueError("product missing")
    sizes = prices.get(product["sheet_name"], []) if product else []
    if category in ("product", "sale", "new_arrival") and not sizes:
        raise ValueError(f"{product['key']}: no price or no stock in OneDrive")
    pid = now().strftime("%y%m%d%H%M%S") + f"{random.randint(10, 99)}"
    post = {"id": pid, "category": category, "product": product["key"] if product else None, "when": when,
            "status": "pending", "sizes": sizes[:2], "discount": discount, "extra": extra,
            "character": pick_character(product, category), "pose": pick_pose(category)}
    if category == "catalog":
        post["catalog"] = [{"key": p["key"], "bag": p["bag"], "short": p.get("short_mm", ""), "sizes": prices[p["sheet_name"]][:2]}
                           for p in PRODUCTS if prices.get(p["sheet_name"])]
        if not post["catalog"]:
            raise ValueError("no products in stock in OneDrive")
        post["layout"] = "board"
        post["pose"] = random.choice(POSES["catalog_board"])
    if category == "product":
        used = [p.get("layout", "") for p in all_posts() if p.get("category") == "product"][-2:]
        post["layout"] = min(["", "lb", "lc"], key=lambda l: (used.count(l), random.random()))
    if category == "education" and not extra:
        topics = json.loads((CFG / "education_topics.json").read_text())
        used = [p.get("edu_topic") for p in all_posts()]
        t = min(topics, key=lambda t: (used.count(t["topic"]), random.random()))
        post["edu_topic"] = t["topic"]
        if t.get("character"):
            post["character"] = t["character"]
        if t.get("pose"):
            post["pose"] = t["pose"]
        post["edu"] = f"Topic: {t['topic']}. Points: " + " | ".join(t["points"])
    recent = [p.get("text", {}).get("headline") for p in all_posts()[-12:]]
    design = ai.describe_refs(refs, SETTINGS) if refs else ""
    if design:
        post["design"] = design
    write_post(post, product, recent, extra + (f"\nThe owner sent example pictures; their style: {design}" if design else ""))
    draw_and_render(post, product, image_note=(f"Style like the owner's examples: {design}" if design else ""), refs=refs)
    save_post(post)
    preview(post)
    return post


FACE_NOTE = {
    "product": "The cat sits upright (not lying or stretched out), compact, in the exact centre: its head between 38% and 62% of the width.",
    "product_lb": "The cat sits upright (not lying or stretched out), compact, in the exact centre: its head between 38% and 62% of the width.",
    "product_lc": "The cat is lower in the picture: its head below 60% of the image height, on the left half.",
    "meme": "The cat's head is in the middle of the picture, between 30% and 60% of the height.",
    "cute": "The cat's head is in the middle of the picture, between 30% and 60% of the height.",
}


def draw_and_render(post, product, image_note="", refs=None):
    scene = OUT / f"{post['id']}_bg.jpg"
    if image_note or not scene.exists():
        post.pop("face", None)  # new picture: find the face again
        ai.draw_scene(post["category"] + ("_" + post["layout"] if post.get("layout") else ""), post["character"], CHARS.get(post["character"], {}).get("desc", ""), post["pose"],
                      SETTINGS, scene, note=image_note, refs=refs)
    if post.get("layout") == "board" and (image_note or not post.get("board")):
        post["board"] = ai.find_board(scene, SETTINGS)
    render.render(post, product, f"../out/{scene.name}", SETTINGS, OUT / f"{post['id']}.jpg")
    if post.get("face_cover", 0) > 0.10 and not post.get("_redrawn"):
        # no layout keeps the cat's face clear: draw the picture once more with the face clearly placed
        post["_redrawn"] = True
        post.pop("face", None)
        ai.draw_scene(post["category"] + ("_" + post["layout"] if post.get("layout") else ""), post["character"],
                      CHARS.get(post["character"], {}).get("desc", ""), post["pose"], SETTINGS, scene,
                      note=(image_note + " " if image_note else "") +
                      "The cat's whole face must be clearly visible and looking toward the camera, placed exactly where the scene description says, "
                      "never in the areas kept free for text. " + FACE_NOTE.get(post["category"] + ("_" + post["layout"] if post.get("layout") else ""), ""),
                      refs=refs)
        render.render(post, product, f"../out/{scene.name}", SETTINGS, OUT / f"{post['id']}.jpg")
        if post.get("layout") == "board":
            post["board"] = ai.find_board(scene, SETTINGS)
            render.render(post, product, f"../out/{scene.name}", SETTINGS, OUT / f"{post['id']}.jpg")
    post.pop("_redrawn", None)
    post["image"] = f"out/{post['id']}.jpg"


def preview(post):
    head = f"📝 {post['category'].upper()} • {when_text(post['when'])}\nID: {post['id']}\n\n"
    if post.get("tg_message_id"):
        tg.delete(post["tg_message_id"])
    r = tg.send_photo(OUT / f"{post['id']}.jpg", head + post["caption"], tg.post_buttons(post["id"]))
    post["tg_message_id"] = (r.get("result") or {}).get("message_id")
    save_post(post)


# ---------- weekly plan ----------
def plan():
    prices = load_prices()
    today = now().date()
    week_idx = today.isocalendar()[1] % len(SETTINGS["week_plans"])
    cats = SETTINGS["week_plans"][week_idx]
    days_to_monday = (7 - today.weekday()) % 7 or 7
    monday = today + dt.timedelta(days=days_to_monday)
    featured = [p.get("product") for p in all_posts() if p.get("product")]
    in_stock = [p for p in PRODUCTS if prices.get(p["sheet_name"])]
    tg.send("🗓 နောက်တစ်ပတ်အတွက် post တွေ ပြင်ဆင်နေပါပြီ… ခဏစောင့်ပေးပါ 🐾")
    taken = {p["when"][:10] for p in all_posts() if p.get("status") in ("pending", "approved", "scheduled", "posted")}
    for slot, cat in zip(SETTINGS["post_slots"], cats):
        h, m = map(int, slot["time"].split(":"))
        when = dt.datetime.combine(monday + dt.timedelta(days=slot["weekday"]), dt.time(h, m), TZ).isoformat()
        if when[:10] in taken:
            print("day already has a post, skipping", when[:10])
            continue  # never two posts on one day
        key = None
        if cat == "product":
            if not in_stock:
                cat = "cute"
            else:
                key = min(in_stock, key=lambda p: (featured.count(p["key"]), random.random()))["key"]
                featured.append(key)
        try:
            make_post(cat, when, key, prices=prices)
        except Exception as e:
            traceback.print_exc()
            tg.send(f"⚠️ {cat} post လုပ်လို့ မရပါ: {str(e)[:200]}")
    tg.send("✅ ပြီးပါပြီ။ ပုံတစ်ပုံချင်းစီအောက်က ✅ Approve / ✏️ Revise / ❌ Reject ကို နှိပ်ပေးပါ။")


# ---------- Telegram handling ----------
HELP = """🐾 Mi Mee bot အသုံးပြုနည်း
• ပုံအောက်က ✅ Approve နှိပ်ရင် သတ်မှတ်ချိန်မှာ Facebook ပေါ် တင်ပါမယ်
• ✏️ Revise နှိပ်ပြီး ဘာပြင်ချင်လဲ ရေးပို့ပါ
• Post အသစ်လိုရင် စာရိုက်ပို့ရုံပါ၊ ဥပမာ
  "Kitten 10% လျှော့ဈေး ဒီဇင်ဘာ ၃၁ ထိ"
  "Hair & Skin ပစ္စည်းအသစ် ရောက်ပြီ ဒီနေ့ညတင်"
  "ဇန်နဝါရီ ၁ ဆိုင်ပိတ်မယ် ကြေညာပေး"
• /list – တင်ဖို့ စောင့်နေတဲ့ post များ
• /rule စာ – အမြဲလိုက်နာရမယ့် စည်းမျဉ်း ထည့်ရန် (ဥပမာ "/rule caption ကို စာကြောင်း ၅ ကြောင်းထက် မပိုစေနဲ့")
• /rules – စည်းမျဉ်းများ ကြည့်ရန် · /delrule 2 – ဖျက်ရန်"""


def parse_request(text):
    names = ", ".join(p["key"] for p in PRODUCTS)
    prompt = f"""A shop owner sent this message to her posting bot (Burmese or English): "{text}"
Today is {now().strftime('%Y-%m-%d %A %H:%M')} (Yangon). Products: {names}.
Decide what post she wants. Return JSON:
{{"category": one of "product","catalog","sale","new_arrival","announcement","education","meme","cute" or "none" if it is not a post request ("catalog" = one post showing ALL products together),
 "product": exact product name from the list or null, "discount": integer percent or null,
 "when": "YYYY-MM-DD HH:MM" Yangon time she wants it posted, or "now" if soon/today/not said,
 "details": her details in short Burmese (dates, what to announce, sale end date) }}"""
    return ai.write_json(prompt, SETTINGS)


def looks_like_caption(text):
    """A long message with several lines and no request words is a caption she wrote herself."""
    asks = ("ပြင်", "ပေးပါ", "ချင်", "change", "make", "ထည့်", "ဖြုတ်", "ပြောင်း", "?")
    return len(text) > 150 and text.count("\n") >= 2 and not any(a in text[:60] for a in asks)


def revise(post, note, refs=None):
    product = product_by_key(post.get("product"))
    design = ai.describe_refs(refs, SETTINGS) if refs else ""
    if design:
        post["design"] = design
        note = f"{note}\n(She sent example pictures. Their design: {design})"
    prompt = f"""{WRITE_RULES}{owner_rules()}
Here is a post (JSON): {json.dumps({'category': post['category'], 'text': post['text'], 'caption': post.get('caption_body', post['caption']), 'pose': post['pose']}, ensure_ascii=False)}
Allowed product facts: {'; '.join(f['en'] for f in product['facts']) if product else 'none'}
The owner asked for this change: "{note}"
(Her message may be a voice transcription with English words written in Burmese letters. Glossary:
 တိုင်းတယ်/တိုက်တယ်/တိုင်တယ်/ခေါင်းစဉ် = TITLE = text.headline; ဆပ်တိုင်းတယ်/ဆပ်တိုင်တယ် = SUBTITLE = text.subtext;
 ကက်ပ်ရှင်/caption = caption; ဖောင့် = font; ကာလာ = colour; စပေ့/စပေ့စ် = empty space; ပုံ/အင်မေ့ချ် = image.
 If she asks to change the title or subtitle, you MUST write a clearly different, better one.)
CHANGE ONLY WHAT SHE ASKED FOR. Everything she did not mention (title, subtitle, caption, picture) must stay EXACTLY the same, word for word.
Now is {now().strftime("%Y-%m-%d %H:%M")} Yangon time (Thailand time is Yangon + 30 minutes).
Return JSON: {{"text": text object (unchanged unless she asked), "caption": caption (unchanged unless she asked),
 "owner_caption_text": if she wrote caption wording herself: HER text copied EXACTLY (same words, emojis and spelling, never reworded),
   only arranged the way she asks (for example one point per line, a sentence moved to the end), with her instructions to us removed; else "",
 "when": "YYYY-MM-DD HH:MM" in YANGON time if she asked for a new posting date or time (convert Thai time to Yangon by subtracting 30 minutes), else "",
 "redraw_image": true only if she wants the picture/cat/pose/colour changed, "pose": pose for the new picture,
 "character": one of Mango, Luna, Snowy, Bobo if she asked for a different cat else the same,
 "image_note": short English instruction for the picture change or ""}}"""
    out = gemini_clean(prompt)
    post["text"] = out.get("text") or post["text"]
    if (out.get("owner_caption_text") or "").strip():
        post["caption_body"] = out["owner_caption_text"].strip()  # her own words, only re-arranged
    else:
        post["caption_body"] = out.get("caption") or post.get("caption_body", "")
    if out.get("when"):
        try:
            post["when"] = dt.datetime.strptime(out["when"], "%Y-%m-%d %H:%M").replace(tzinfo=TZ).isoformat()
        except ValueError:
            pass
    post["caption"] = build_caption(post)
    if out.get("character") in CHARS:
        post["character"] = out["character"]
    note_img = ""
    if out.get("redraw_image") or design:
        post["pose"] = out.get("pose") or post["pose"]
        note_img = (out.get("image_note") or note) + (f" Style like the owner's examples: {design}" if design else "")
    if design and post["category"] == "catalog":
        post["layout"] = "board"
        post["pose"] = random.choice(POSES["catalog_board"])
    post.setdefault("notes", []).append(note)
    draw_and_render(post, product, image_note=note_img, refs=refs)
    post["status"] = "pending"
    save_post(post)
    preview(post)


def handle(update, state):
    cid = tg.chat_id()
    if "callback_query" in update:
        cq = update["callback_query"]
        if str(cq["message"]["chat"]["id"]) != cid:
            return
        act, pid = cq["data"].split(":", 1)
        post = get_post(pid)
        if not post:
            tg.answer(cq["id"], "မတွေ့ပါ")
            return
        mid = cq["message"]["message_id"]
        if post.get("status") not in ("pending",):
            tg.answer(cq["id"], "ဒီ post ကို ဆုံးဖြတ်ပြီးသားပါ")
            tg.remove_buttons(mid)
            return
        if act == "ok":
            post["status"] = "approved"
            save_post(post)
            tg.answer(cq["id"], "Approved ✅")
            tg.edit_caption(mid, f"✅ APPROVED – {when_text(post['when'])} မှာ Facebook ပေါ် တင်ပါမယ်\nID: {pid}\n\n" + post["caption"])
            publish_one(post)  # schedules it on Facebook now (Facebook posts it on time)
        elif act == "no":
            post["status"] = "rejected"
            remove_images(post)
            save_post(post)
            tg.answer(cq["id"], "Rejected")
            tg.delete(mid)
        elif act == "rv":
            state["awaiting_revision"] = pid
            tg.answer(cq["id"])
            tg.edit_caption(mid, f"✏️ ပြင်ဖို့ စောင့်နေပါတယ် – ဘာပြင်ချင်လဲ စာရိုက်ပို့ပေးပါ\nID: {pid}\n\n" + post["caption"])
            tg.send(f"✏️ ဘာပြင်ချင်လဲ ရေးပို့ပေးပါ (ID {pid})\nဥပမာ – ခေါင်းစဉ်ကို ပိုတိုစေချင်တယ် / ကြောင်ကို Luna ပြောင်းပါ / ကြောင်က အိပ်နေတဲ့ပုံ လုပ်ပါ")
        return
    msg = update.get("message") or {}
    text = (msg.get("text") or msg.get("caption") or "").strip()  # a photo with a caption counts too
    refs = []
    if msg.get("_ref_key"):
        refs = state.get("refs", {}).pop(msg["_ref_key"], [])
        if refs and not text:
            state["last_refs"] = {"paths": refs, "t": time.time()}
            if not msg.get("media_group_id") or msg.get("_first_in_group"):
                tg.send("📷 ပုံ ရပါပြီ။ ဒီပုံလိုမျိုး ဘာလုပ်ချင်လဲ စာ (သို့) အသံနဲ့ ပြောပေးပါ")
            return
    if text and not refs and state.get("last_refs") and time.time() - state["last_refs"]["t"] < 900:
        refs = state.pop("last_refs")["paths"]  # pictures sent just before this message
    if refs:
        state.pop("last_refs", None)
    voice = msg.get("voice") or msg.get("audio")
    if not text and voice and str(msg["chat"]["id"]) == cid:
        try:
            audio = tg.download_file(voice["file_id"])
            text = ai.transcribe(audio, voice.get("mime_type") or "audio/ogg", SETTINGS)
            tg.send(f"🎙️ ကြားရတာ: {text}")
        except Exception as e:
            tg.send(f"⚠️ အသံကို နားမလည်ပါ၊ စာရိုက်ပို့ပေးပါ ({str(e)[:100]})")
            return
    if not text:
        return
    if not cid:
        tg.send(f"👋 သင့် Chat ID က {msg['chat']['id']} ပါ။ GitHub → Settings → Secrets မှာ TELEGRAM_CHAT_ID အဖြစ် ထည့်ပေးပါ။", cid=msg["chat"]["id"])
        return
    if str(msg["chat"]["id"]) != cid:
        return
    if text.startswith("/start") or text.startswith("/help"):
        tg.send(HELP)
        return
    if text.startswith("/rule "):
        rules = load_json(DATA / "rules.json", [])
        rules.append(text[6:].strip())
        save_json(DATA / "rules.json", rules)
        tg.send(f"📌 စည်းမျဉ်း #{len(rules)} မှတ်ထားပါပြီ။ နောက် post တိုင်းမှာ လိုက်နာပါမယ်:\n{rules[-1]}")
        return
    if text.startswith("/rules"):
        rules = load_json(DATA / "rules.json", [])
        tg.send("📋 သင့်စည်းမျဉ်းများ\n" + ("\n".join(f"{i+1}. {r}" for i, r in enumerate(rules)) or "မရှိသေးပါ") +
                "\n\nဖျက်ချင်ရင်: /delrule နံပါတ်")
        return
    if text.startswith("/delrule"):
        rules = load_json(DATA / "rules.json", [])
        try:
            r = rules.pop(int(text.split()[1]) - 1)
            save_json(DATA / "rules.json", rules)
            tg.send(f"🗑️ ဖျက်ပြီးပါပြီ: {r}")
        except Exception:
            tg.send("ဥပမာ: /delrule 2")
        return
    if text.startswith("/list"):
        rows = [f"• {p['id']} {p['category']} – {when_text(p['when'])} – {p['status']}" for p in all_posts()
                if p.get("status") in ("pending", "approved")]
        tg.send("\n".join(rows) or "စောင့်နေတဲ့ post မရှိပါ")
        return
    if state.get("awaiting_revision"):
        pid = state.pop("awaiting_revision")
        post = get_post(pid)
        if post:
            tg.send("🔁 ပြင်နေပါတယ်… ပုံအသစ် ၂–၃ မိနစ်အတွင်း ရောက်လာပါမယ်" + (f"\n📷 ပို့ထားတဲ့ ပုံ {len(refs)} ပုံကို နမူနာအဖြစ် ကြည့်ပါမယ်" if refs else ""))
            revise(post, text, refs)
            return
    req = parse_request(text)
    if req.get("category") in (None, "none"):
        tg.send(HELP)
        return
    when = req.get("when") or "now"
    if when == "now":
        t = now() + dt.timedelta(minutes=20)
    else:
        try:
            t = dt.datetime.strptime(when, "%Y-%m-%d %H:%M").replace(tzinfo=TZ)
        except ValueError:
            t = now() + dt.timedelta(minutes=20)
    tg.send("🎨 Post အသစ် လုပ်နေပါတယ်… ၁–၂ မိနစ်လောက် စောင့်ပေးပါ")
    make_post(req["category"], t.isoformat(), req.get("product"), req.get("discount"), extra=req.get("details") or text, refs=refs)


def publish_one(post):
    """Send an approved post to Facebook via Make. If its time is 12+ minutes away,
    Facebook schedules it (visible in Meta Business Suite > Planner) and posts it on the minute."""
    url = os.environ.get("MAKE_FB_URL", "").strip()
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    img = f"https://raw.githubusercontent.com/{repo}/main/{post['image']}"
    when = dt.datetime.fromisoformat(post["when"])
    scheduled = when > now() + dt.timedelta(minutes=12)
    try:
        r = requests.post(url, json={"key": os.environ.get("MAKE_KEY", ""), "image_url": img,
                                     "message": post["caption"],
                                     "publish_time": when.isoformat() if scheduled else ""}, timeout=180)
        r.raise_for_status()
        post["status"] = "scheduled" if scheduled else "posted"
        post["sent_at"] = now().isoformat()
        if scheduled:
            tg.send(f"📅 Facebook မှာ {when_text(post['when'])} အတွက် schedule လုပ်ပြီးပါပြီ (ID {post['id']})\n"
                    "Meta Business Suite → Planner မှာ ကြည့်/အချိန်ပြောင်း/ဖျက် လို့ရပါတယ်\n"
                    "Group တွေမှာ share လုပ်ဖို့ caption 👇")
        else:
            tg.send(f"🎉 Facebook ပေါ် တင်ပြီးပါပြီ (ID {post['id']})\nGroup တွေမှာ share လုပ်ဖို့ caption 👇")
        tg.send(post["caption"])
        remove_images(post)  # Facebook keeps its own copy
    except Exception as e:
        post["status"] = "error"
        tg.send(f"⚠️ Facebook ကို ပို့လို့ မရပါ (ID {post['id']}): {str(e)[:200]}\nကျွန်မကို ပြောပေးပါ")
    save_post(post)


def publish_due(min_late=0):
    """Hand every approved post to Facebook (scheduled there if its time is still ahead)."""
    for post in all_posts():
        if post.get("status") == "approved":
            publish_one(post)


def git_refresh():
    """Get the latest post statuses (approve/reject made by other runs) before publishing."""
    import subprocess
    if os.environ.get("GITHUB_ACTIONS"):
        subprocess.run("git config http.version HTTP/1.1 && git stash -q; git pull -q --rebase; git stash pop -q",
                       shell=True, cwd=ROOT)


def start_timer():
    """Restart the publish timer (it re-reads all approved posts)."""
    import subprocess
    if os.environ.get("GITHUB_ACTIONS") and os.environ.get("GH_TOKEN"):
        subprocess.run("gh workflow run publish.yml", shell=True, cwd=ROOT)


def publish_on_time():
    """Safety net (runs a few times a day): sends any approved post that was not handed to Facebook yet."""
    git_refresh()
    publish_due()
    git_save("published")


def git_save(msg="bot update"):
    """Save the bot's changes to GitHub right away (only inside GitHub Actions)."""
    import subprocess
    import time
    if not os.environ.get("GITHUB_ACTIONS"):
        return
    cmd = ('git config user.name "mimee-bot" && git config user.email "bot@users.noreply.github.com" && '
           'git config http.version HTTP/1.1 && '
           f'git add data out && (git commit -qm "{msg}" || true) && git pull -q --rebase && git push -q')
    for attempt in range(4):
        if subprocess.run(cmd, shell=True, cwd=ROOT).returncode == 0:
            return
        time.sleep(10)


def save_ref_photos(ups, state):
    """Download photos the owner sends (example pictures) and group the photos of one album together."""
    groups = {}
    for u in ups:
        m = u.get("message") or {}
        if not m.get("photo") or str(m.get("chat", {}).get("id")) != tg.chat_id():
            continue
        key = m.get("media_group_id") or str(m["message_id"])
        try:
            path = DATA / "refs" / f"{u['update_id']}.jpg"
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(tg.download_file(m["photo"][-1]["file_id"]))
        except Exception as e:
            print("photo download failed:", e)
            continue
        groups.setdefault(key, []).append(str(path))
        m["_ref_key"] = key
    for key, paths in groups.items():
        state.setdefault("refs", {}).setdefault(key, []).extend(paths)
    # in an album, give all photos to the message that has the text (or the first one)
    for key in groups:
        msgs = [u["message"] for u in ups if (u.get("message") or {}).get("_ref_key") == key]
        main = next((m for m in msgs if m.get("caption")), msgs[0])
        main["_first_in_group"] = True
        for m in msgs:
            if m is not main:
                m.pop("_ref_key", None)


def poll():
    """Stay online for a while and answer Telegram instantly (long polling)."""
    import time
    minutes = float(os.environ.get("POLL_MINUTES", "0"))
    end = time.time() + minutes * 60
    state = load_json(DATA / "state.json", {"tg_offset": 0})
    last_publish_check = 0
    jobs = load_json(DATA / "jobs.json", [])
    for job in jobs:  # one-off jobs left by the developer (redo a picture without sending it yet)
        try:
            post = get_post(job["id"])
            if job.get("layout"):
                post["layout"] = job["layout"]
            if job.get("pose"):
                post["pose"] = job["pose"]
            refs = [str(ROOT / x) for x in job.get("refs", [])]
            design = ai.describe_refs(refs, SETTINGS) if refs else ""
            if design:
                post["design"] = design
            if job.get("rewrite"):
                write_post(post, product_by_key(post.get("product")), [], job.get("extra", ""))
            draw_and_render(post, product_by_key(post.get("product")), image_note=job.get("note", "") +
                            (f" Style like the owner's examples: {design}" if design else ""), refs=refs)
            post["held"] = True
            save_post(post)
        except Exception:
            traceback.print_exc()
    if jobs:
        save_json(DATA / "jobs.json", [])
        git_save("job done")
    moved = [p for p in all_posts() if p.get("repreview") or p.get("rerender")]
    for p in moved:  # posts whose date or layout was changed: show them again
        if p.pop("rerender", None):
            draw_and_render(p, product_by_key(p.get("product")) if p.get("product") else None)
        p.pop("repreview", None)
        preview(p)
    if moved:
        git_save()
    while True:
        wait = 0 if minutes <= 0 else int(max(0, min(50, end - time.time())))
        ups = tg.updates(state.get("tg_offset", 0), wait)
        save_ref_photos(ups, state)
        for u in ups:
            state["tg_offset"] = u["update_id"] + 1
            save_json(DATA / "state.json", state)
            try:
                handle(u, state)
            except Exception as e:
                traceback.print_exc()
                tg.send(f"⚠️ အမှားတစ်ခု ဖြစ်သွားပါတယ်: {str(e)[:200]}")
            save_json(DATA / "state.json", state)
        if ups:
            git_save()
        if tg.chat_id() and time.time() - last_publish_check > 300:
            publish_due()  # safety net: approved posts not yet sent to Facebook
            last_publish_check = time.time()
        if time.time() >= end:
            break
    # stay online: hand over to a fresh run (07:00-24:00 Myanmar time); overnight clicks wait until morning
    if minutes > 0 and 7 <= now().hour <= 23 and os.environ.get("GH_TOKEN"):
        import subprocess
        subprocess.run("gh workflow run poll.yml --ref main", shell=True, cwd=ROOT)


def demo():
    """Render each template with a sample background (no API calls)."""
    sample = ROOT / "out" / "_demo_bg.jpg"
    if not sample.exists():
        print("put any picture at out/_demo_bg.jpg first")
        return
    prices = load_json(CFG / "prices_fallback.json", {})
    fit = product_by_key("Regular Fit 32")
    kit = product_by_key("Kitten")
    hs = product_by_key("Hair & Skin Care")
    posts = [
        ({"id": "demo_product", "category": "product", "character": "Mango", "sizes": prices["Fit"],
          "text": {"headline": "ကြောင်လေး *ဝလာမှာ* စိုးရိမ်နေလား?", "subtext": "ကိုယ်အလေးချိန် မျှတအောင် ထိန်းပေးတဲ့ အစာ"}}, fit),
        ({"id": "demo_sale", "category": "sale", "character": "Bobo", "sizes": prices["Kitten"], "discount": 10,
          "text": {"headline": "အထူး လျှော့ဈေး", "until": "ဒီဇင်ဘာ ၃၁ ထိသာ"}}, kit),
        ({"id": "demo_education", "category": "education", "character": "Luna",
          "text": {"headline": "ကြောင်လေး *ရေများများ* သောက်အောင်", "subtext": "ကျန်းမာတဲ့ ကြောင်လေး၊ ပျော်ရွှင်တဲ့ အိမ်",
                   "tips": ["ရေခွက်ကို အစာခွက်နဲ့ ဝေးဝေး ထားပါ", "ရေကို နေ့တိုင်း လဲပေးပါ", "ရေခွက် ၂–၃ ခု ခွဲထားပါ", "ကျယ်ပြီး တိမ်တဲ့ ခွက်ကို သုံးပါ"]}}, None),
        ({"id": "demo_new", "category": "new_arrival", "character": "Snowy", "sizes": prices["Hair & Skin"],
          "text": {"headline": "ပစ္စည်းအသစ် *ရောက်ပြီ!*", "subtext": "အမွေးနဲ့ အရေပြား ကျန်းမာစေ"}}, hs),
        ({"id": "demo_announce", "category": "announcement", "character": "Mango",
          "text": {"headline": "နှစ်သစ်ကူး *ပိတ်ရက်*", "lines": ["ဆိုင်ပိတ်ရက် – ဒီဇင်ဘာ ၃၁ နဲ့ ဇန်နဝါရီ ၁", "ပြန်ပို့မယ့်ရက် – ဇန်နဝါရီ ၂"]}}, None),
        ({"id": "demo_meme", "category": "meme", "character": "Mango",
          "text": {"headline": "အစာခွက် ဗလာ ဖြစ်နေတာ *၅ မိနစ်* ရှိပြီ…", "bubble": "ငါ့ကို *ဘယ်သူမှ* မချစ်ကြတော့ဘူး"}}, None),
    ]
    for post, prod in posts:
        render.render(post, prod, "../out/_demo_bg.jpg", SETTINGS, OUT / f"{post['id']}.jpg")
        print("rendered", post["id"])


if __name__ == "__main__":
    {"plan": plan, "poll": poll, "demo": demo, "publish": publish_on_time}[sys.argv[1]]()

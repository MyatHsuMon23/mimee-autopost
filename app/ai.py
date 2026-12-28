"""Gemini writes the Burmese text. GPT Image draws the background and the cat."""
import base64
import json
import os
import pathlib
import time

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent

STYLE = {
    "product": "cosy bright living room with a smooth WARM painted wall (cream, soft peach or soft butter-yellow; NOT blue, NOT grey), plants and window light. The top 28% of the image is ONLY that empty plain wall (headline goes there). The cat is LARGE and the main subject: it fills the CENTRE of the picture, its face clearly visible at about 40-45% of the image height, body down to the bottom edge, roughly between 30% and 70% of the width. Keep the left 28% and the right 30% (from the middle down) simple (facts and the real product bag are added there).",
    "product_lb": "cosy bright living room with a smooth WARM painted wall (cream, soft peach or soft butter-yellow; NOT blue, NOT grey), plants and window light. The top 28% of the image is ONLY that empty plain wall. The cat is LARGE and the main subject in the CENTRE, its face clearly visible at about 40-45% of the image height. Keep the left 30% and the right 28% (from the middle down) simple (the bag goes on the left, facts on the right).",
    "product_lc": "cosy bright room with a smooth WARM painted wall (cream, peach or butter-yellow; NOT blue, NOT grey). The top 45% of the image is ONLY empty plain wall (title and a row of facts go there). The cat is in the LOWER LEFT and centre, lying or sitting happily, face clearly visible at about 62% of the image height. Keep the lower right 35% simple (the bag goes there).",
    "sale": "cheerful bright room with a smooth sunny-yellow or orange painted wall and a few confetti pieces near the edges. The top 40% is ONLY empty plain wall. Cat in the LOWER LEFT. Keep the lower right 45% free and simple (bag and prices go there).",
    "education": "airy bright room with a smooth light sky-blue painted wall, plants and soft window light. The top 30% is ONLY empty plain wall (title goes there). The whole cat is inside the RIGHT 40% of the image, lower 60%. The LEFT 55% below the title must contain NO part of the cat (tips go there).",
    "new_arrival": "bright room with a smooth soft lavender painted wall and plants. The top 35% is ONLY empty plain wall. Cat on the RIGHT side, from the middle down. Keep the left 50% simple (product info goes there).",
    "announcement": "bright cosy room with a smooth cream or soft yellow painted wall. The top 65% is ONLY empty plain wall (announcement text goes there). Cat small at the BOTTOM CENTRE, cosy.",
    "meme": "bright room with a smooth sunny yellow painted wall. The top 30% is ONLY empty plain wall (caption goes there). Cat large in the CENTRE-LEFT, lower 65%. Keep a little space on the right side for a speech bubble.",
    "catalog_board": "bright, sunny, vivid and colourful cosy living room with warm sunlight, rich colours and good contrast (cream-peach wall, green plants, soft rug). In the LOWER LEFT stands a large, upright, completely BLANK white board (a clean white sign board with a thin light-wood frame), from about 50% to 93% of the image height and from 2% to 58% of the width; its white surface is empty, with nothing written or drawn on it. The cat is BEHIND the board and leans over its top edge, both front paws resting on top of the board, so the paws hang a little over the top edge; the cat's head is above the board, between 22% and 48% of the image height and between 10% and 50% of the width. The UPPER RIGHT is plain bright wall (title goes there). The LOWER RIGHT (right 40%, below 55% height) is a plain light shelf or floor surface with nothing on it (real product bags are added there). NO bags, packages, boxes, text or letters anywhere.",
    "catalog_shelf": "bright, airy, soft-focus living room: cream or warm white wall, soft daylight from a window, blurred green plants. A long plain WHITE display ledge (like a clean white shelf or podium top) runs straight across the whole width; its top edge is at about 44% of the image height. Below the ledge the picture is simple and plain (white podium front, light floor): absolutely NO bags, packages, boxes or products anywhere in the picture (real product photos are added later). The cat is BEHIND the ledge in the LEFT half: leaning forward over it, both front paws resting on top of the ledge, face clearly visible and looking at the camera, its head between 10% and 36% of the image height and between 10% and 50% of the width. The RIGHT half above the ledge is plain bright wall with nothing in it (title goes there).",
    "catalog": "cosy bright living room with a smooth WARM painted wall (cream, soft peach or butter-yellow; NOT blue, NOT grey). The cat is in the UPPER RIGHT part of the image (inside the top 42%, right 40%), whole cat visible. The top-left area is ONLY empty plain wall (title goes there). The lower 55% of the image is a simple plain floor or rug with nothing on it (a product card covers it).",
    "cute": "bright colourful cosy home with a smooth bright painted wall (aqua, peach or mint). The top 30% is ONLY empty plain wall. Cat large in the CENTRE, lower 65%.",
}

REALISM = ("Follow the given pose exactly. The cat looks happy, relaxed and loving, using only natural behaviour a real cat can do. "
           "Happy cats keep the mouth closed or only slightly parted, never showing teeth (an open mouth with teeth looks scary). "
           "NOT allowed: human grins with teeth, wide-open mouths, winking, thumbs-up, human waving, standing on two legs, holding objects, "
           "clothes, sunglasses, cartoon faces, extra or impossible limbs.")

RULES = ("Bright, cheerful, colourful lifestyle photo of a cosy home (plants, window light, soft rug), photorealistic, sunny and vivid, no grey or dark backgrounds. "
         "IMPORTANT: leave a large CLEAN, PLAIN area (an empty smooth wall in one bright colour) where the text will go, as described in the scene, with nothing in it. "
         "Do NOT draw any text, letters, numbers, logos, price tags, pet-food bags or packaging, bowls with brand marks. "
         "Keep the top-left corner plain (round logo goes there). Small cute stickers at the edges are fine (paw prints, hearts, sparkles). "
         "Portrait composition for a 4:5 Facebook post.")


def gemini_json(prompt, model):
    key = os.environ["GEMINI_API_KEY"]
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.9}}
    for attempt in range(3):
        r = requests.post(url, json=body, timeout=120)
        if r.status_code == 200:
            txt = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(txt)
        time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"Gemini error {r.status_code}: {r.text[:300]}")


def openai_json(prompt, model):
    key = os.environ["OPENAI_API_KEY"]
    body = {"model": model, "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": "You are a native Burmese (Myanmar) copywriter from Yangon. Reply with JSON only."},
                         {"role": "user", "content": prompt}]}
    r = requests.post("https://api.openai.com/v1/chat/completions", headers={"Authorization": f"Bearer {key}"},
                      json=body, timeout=180)
    if r.status_code != 200:
        raise RuntimeError(f"OpenAI text {model}: {r.status_code} {r.text[:200]}")
    return json.loads(r.json()["choices"][0]["message"]["content"])


def write_json(prompt, settings):
    """Write text with the best available model: OpenAI text models first, Gemini as a backup."""
    errors = []
    for model in settings.get("text_models", []):
        try:
            out = openai_json(prompt, model)
            print("text model used:", model)
            return out
        except Exception as e:
            errors.append(str(e)[:150])
            print(errors[-1])
    try:
        return gemini_json(prompt, settings["gemini_model"])
    except Exception as e:
        errors.append(str(e)[:150])
    raise RuntimeError(" | ".join(errors))


def transcribe(audio_bytes, mime, settings):
    """Turn a Burmese (or English) voice message into text with Gemini."""
    key = os.environ["GEMINI_API_KEY"]
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings['gemini_model']}:generateContent?key={key}"
    body = {"contents": [{"role": "user", "parts": [
        {"inline_data": {"mime_type": mime, "data": base64.b64encode(audio_bytes).decode()}},
        {"text": "Transcribe this voice message exactly, in the language spoken (usually Burmese, in Burmese Unicode). "
                 "When she says English words (title, subtitle, caption, font, colour, space, image, post...), write them in English letters, not Burmese letters. "
                 "Return only the transcribed text, nothing else."}]}]}
    r = requests.post(url, json=body, timeout=120)
    r.raise_for_status()
    return r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()


def _box(obj):
    """Pull [ymin, xmin, ymax, xmax] (0-1000) out of whatever JSON shape the model returned."""
    if isinstance(obj, list):
        if len(obj) == 4 and all(isinstance(v, (int, float)) for v in obj):
            return obj
        for x in obj:
            b = _box(x)
            if b:
                return b
    if isinstance(obj, dict):
        for k in ("box_2d", "box", "face", "bbox"):
            if k in obj:
                return _box(obj[k])
    return None


FACE_Q = ('Find the cat\'s head (face with eyes, nose, mouth and ears) in this image. Return JSON {"box_2d": [ymin, xmin, ymax, xmax]} '
          'with values from 0 to 1000 relative to the image size. If there is no cat, return {"box_2d": null}.')


def find_board(image_path, settings):
    """Where is the blank white board in the picture? [x0, y0, x1, y1] as 0-1 fractions, or None."""
    return find_face(image_path, settings, q=('Find the large blank white board (sign board) in this image: its flat white writing surface. '
                                              'Return JSON {"box_2d": [ymin, xmin, ymax, xmax]} with values from 0 to 1000. If there is none, return {"box_2d": null}.'))


def find_face(image_path, settings, q=None):
    """Where is the cat's face? Returns [x0, y0, x1, y1] as 0-1 fractions of the image, or None."""
    data = base64.b64encode(pathlib.Path(image_path).read_bytes()).decode()
    b = None
    try:
        key = os.environ["GEMINI_API_KEY"]
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings['gemini_model']}:generateContent?key={key}"
        body = {"contents": [{"role": "user", "parts": [{"inline_data": {"mime_type": "image/jpeg", "data": data}}, {"text": q or FACE_Q}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0}}
        r = requests.post(url, json=body, timeout=90)
        print("gemini face:", r.status_code, r.text[:300])
        r.raise_for_status()
        b = _box(json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"]))
    except Exception as e:
        print("gemini face check failed:", e)
    if not b:
        for model in reversed(settings.get("text_models", [])):
            try:
                r = requests.post("https://api.openai.com/v1/chat/completions",
                                  headers={"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"},
                                  json={"model": model, "response_format": {"type": "json_object"},
                                        "messages": [{"role": "user", "content": [
                                            {"type": "text", "text": q or FACE_Q},
                                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{data}"}}]}]}, timeout=120)
                print("openai face:", model, r.status_code, r.text[:200])
                if r.status_code == 200:
                    b = _box(json.loads(r.json()["choices"][0]["message"]["content"]))
                    if b:
                        break
            except Exception as e:
                print("openai face check failed:", e)
    if not b:
        return None
    y0, x0, y1, x1 = [float(v) / 1000 for v in b]
    return [x0, y0, x1, y1]


def describe_refs(paths, settings):
    """Look at the owner's example pictures and describe their design in English (for the image and text writers)."""
    paths = [x for x in (paths or []) if pathlib.Path(x).exists()]
    if not paths:
        return ""
    parts = [{"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(pathlib.Path(x).read_bytes()).decode()}} for x in paths[:4]]
    parts.append({"text": "These are example posters the owner of a small cat-food shop likes. Describe their DESIGN so a designer can make "
                          "something in the same style: overall mood and colours, background, where the cat is and what pose it has, how products are "
                          "arranged, decorations (hearts, sparkles, badges), where and how the title sits. English, max 110 words. "
                          'Return JSON {"design": "..."}'})
    try:
        key = os.environ["GEMINI_API_KEY"]
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings['gemini_model']}:generateContent?key={key}"
        r = requests.post(url, json={"contents": [{"role": "user", "parts": parts}],
                                     "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2}}, timeout=120)
        r.raise_for_status()
        return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"]).get("design", "")
    except Exception as e:
        print("reference check failed:", e)
        return ""


def draw_scene(category, character, char_desc, pose, settings, out_path, note="", refs=None):
    key = os.environ["OPENAI_API_KEY"]
    prompt = (f"The reference image is a character sheet of ONE specific cat named {character}. Draw exactly this same cat: "
              f"{char_desc}. Match the reference exactly: same body shape and size, fur length, colours, markings, face shape, eye colour and collar. "
              f"Do not make the cat fluffier, rounder or a different breed. Eyes as a real cat would have them in this moment: open, half-closed, a slow blink or closed when content or asleep; natural, not posed or staring. "
              f"Only this one cat, no other animals. Pose: {pose}. Scene: {STYLE.get(category, STYLE.get(category.split('_')[0], STYLE['cute']))} "
              f"{REALISM} {RULES} {note}")
    if character == "MemeCat":
        prompt = (f"Funny viral cat meme photo, totally original (not a copy of any existing meme or photo). "
                  f"A real-looking cat of any common breed with a hilarious, very expressive face: {pose}. "
                  f"Photorealistic, like a smartphone photo, bright colours. Scene: {STYLE.get(category, STYLE.get(category.split('_')[0], STYLE['cute']))} "
                  f"No text, letters, logos or watermarks. Keep the top-left corner plain. Only one cat. {note}")
    # example pictures are used only through their written description (attached directly, the model copies their fake product bags)
    refs = []
    if refs:
        prompt += (" The first image shows the cat to draw. The OTHER attached images are STYLE EXAMPLES from the shop owner: follow their mood, "
                   "lighting, colours, composition and the idea of the cat's pose and placement, but keep the layout rules above. "
                   "Never copy their text, logos, prices or product bags.")
    sheet = ROOT / "assets" / "characters" / f"{character}.jpg"
    models = [settings["image_model"]] + [m for m in settings.get("image_model_fallbacks", []) if m != settings["image_model"]]
    last = ""
    for model in models:
        data = {"model": model, "prompt": prompt, "size": "1024x1536", "n": "1"}
        if settings.get("image_quality"):
            data["quality"] = settings["image_quality"]
        data["input_fidelity"] = "high"
        for attempt in range(3):
            if character == "MemeCat" and not refs:
                body = {k: v for k, v in data.items() if k != "input_fidelity"}
                body["n"] = 1
                r = requests.post("https://api.openai.com/v1/images/generations", headers={"Authorization": f"Bearer {key}"},
                                  json=body, timeout=300)
            else:
                files = ([] if character == "MemeCat" else [("image[]", (sheet.name, sheet.read_bytes(), "image/jpeg"))]) + \
                        [("image[]", (x.name, x.read_bytes(), "image/jpeg")) for x in refs]
                r = requests.post("https://api.openai.com/v1/images/edits", headers={"Authorization": f"Bearer {key}"},
                                  files=files, data=data, timeout=300)
            if r.status_code == 200:
                d = r.json()["data"][0]
                img = base64.b64decode(d["b64_json"]) if d.get("b64_json") else requests.get(d["url"], timeout=120).content
                from PIL import Image
                import io
                im = Image.open(io.BytesIO(img)).convert("RGB")
                im.thumbnail((1080, 1620))
                im.save(out_path, "JPEG", quality=88)  # ~300 KB instead of ~2 MB
                print("image model used:", model)
                return out_path
            last = f"{model}: {r.status_code} {r.text[:300]}"
            print(last)
            txt = r.text.lower()
            if r.status_code == 400 and "input_fidelity" in txt and "input_fidelity" in data:
                data.pop("input_fidelity")
                continue
            if r.status_code == 400 and "quality" in txt and "quality" in data:
                data.pop("quality")
                continue
            if r.status_code in (400, 403, 404) and ("model" in txt or "does not exist" in txt or "not found" in txt):
                break  # try the next model
            if r.status_code in (400, 401):
                raise RuntimeError(f"OpenAI image error {last}")
            time.sleep(15 * (attempt + 1))
    raise RuntimeError(f"OpenAI image error {last}")

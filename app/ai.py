"""Gemini writes the Burmese text. GPT Image draws the background and the cat."""
import base64
import json
import os
import pathlib
import time

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent

STYLE = {
    "product": "warm bright cream living room with plants, soft sunlight, cosy and premium. Place the cat in the CENTRE of the image, lower half. Keep the left 30% and right 35% of the image calm and simple (text and the product bag go there). Keep the top 30% plain and light.",
    "sale": "soft cream background with light orange and sunny-yellow sunburst glow and a few orange/yellow confetti pieces. Place the cat in the LOWER LEFT area. Keep the top 45% and the lower right 50% calm and simple.",
    "education": "soft light sky-blue airy room, blurred, gentle and clean. Place the cat in the LOWER RIGHT area. Keep the top 40% and the left 60% calm and simple.",
    "new_arrival": "soft lavender pastel room, blurred background. Place the cat on the RIGHT side, from the middle down. Keep the top 30% and the left 50% calm and simple.",
    "announcement": "cream and soft-yellow cosy room, blurred. Place the cat at the BOTTOM CENTRE, small, cosy. Keep the top 70% calm and simple.",
    "meme": "bright sunny yellow background with soft lighter-yellow rays. Place the cat large in the CENTRE, lower 65% of the image. Keep the top 30% plain.",
    "cute": "bright warm cosy home scene with soft pastel colours. Place the cat large in the CENTRE, lower 65% of the image. Keep the top 30% plain and light.",
}

REALISM = ("Follow the given pose exactly. The cat looks happy, relaxed and loving, using only natural behaviour a real cat can do. "
           "NOT allowed: human grins with teeth, winking, thumbs-up, human waving, standing on two legs, holding objects, "
           "clothes, sunglasses, cartoon faces, extra or impossible limbs.")

RULES = ("Photorealistic, warm bright light, lovely bright pastel colours, no grey or black backgrounds, no red. "
         "Do NOT draw any text, letters, numbers, logos, price tags, pet-food bags or packaging, bowls with brand marks. "
         "Keep the top-left corner plain. Small cute stickers at the edges are fine (paw prints, hearts, sparkles). "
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


def draw_scene(category, character, char_desc, pose, settings, out_path, note=""):
    key = os.environ["OPENAI_API_KEY"]
    prompt = (f"The reference image is a character sheet of ONE specific cat named {character}. Draw exactly this same cat: "
              f"{char_desc}. Match the reference exactly: same body shape and size, fur length, colours, markings, face shape, eye colour and collar. "
              f"Do not make the cat fluffier, rounder or a different breed. Eyes as a real cat would have them in this moment: open, half-closed, a slow blink or closed when content or asleep; natural, not posed or staring. "
              f"Only this one cat, no other animals. Pose: {pose}. Scene: {STYLE.get(category, STYLE['cute'])} "
              f"{REALISM} {RULES} {note}")
    sheet = ROOT / "assets" / "characters" / f"{character}.jpg"
    models = [settings["image_model"]] + [m for m in settings.get("image_model_fallbacks", []) if m != settings["image_model"]]
    last = ""
    for model in models:
        data = {"model": model, "prompt": prompt, "size": "1024x1536", "n": "1"}
        if settings.get("image_quality"):
            data["quality"] = settings["image_quality"]
        data["input_fidelity"] = "high"
        for attempt in range(3):
            files = [("image[]", (sheet.name, sheet.read_bytes(), "image/jpeg"))]
            r = requests.post("https://api.openai.com/v1/images/edits", headers={"Authorization": f"Bearer {key}"},
                              files=files, data=data, timeout=300)
            if r.status_code == 200:
                d = r.json()["data"][0]
                img = base64.b64decode(d["b64_json"]) if d.get("b64_json") else requests.get(d["url"], timeout=120).content
                pathlib.Path(out_path).write_bytes(img)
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

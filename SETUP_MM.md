# Mi Mee Store – Auto Post စနစ် Setup လမ်းညွှန် 🐾

တစ်ကြိမ်ပဲ လုပ်ရပါတယ်။ စုစုပေါင်း မိနစ် ၄၀ လောက် ကြာပါမယ်။
Key နဲ့ password တွေကို **ဘယ်သူ့ကိုမှ (Claude ကိုလည်း) chat ထဲ မပို့ပါနဲ့**။ အောက်မှာ ပြောထားတဲ့ နေရာမှာပဲ ကိုယ်တိုင် ထည့်ပါ။

## စနစ် အလုပ်လုပ်ပုံ

```
တနင်္ဂနွေ မနက် ၉ နာရီ (အလိုအလျောက်)
  GitHub  →  Make "MiMee Prices"  →  OneDrive ထဲက ဈေး/stock ကို ဖတ်
  GitHub  →  Gemini (မြန်မာ caption) + GPT (ကြောင်ပုံ) + Template (စာ၊ logo၊ အိတ်အစစ်၊ ဈေး)
  GitHub  →  Telegram မှာ ပုံ ၃ ပုံ ပို့  →  သင်က ✅ / ✏️ / ❌ နှိပ်
သတ်မှတ်ချိန်ရောက်ရင် (၁၅ မိနစ်တစ်ခါ စစ်)
  GitHub  →  Make "MiMee Facebook"  →  Facebook Page ပေါ် တင်
```

လစဉ်ကုန်ကျစရိတ်: OpenAI ပုံဆွဲခ $1–3 လောက်သာ။ ကျန်တာ (GitHub, Make Free, Gemini, Telegram) အခမဲ့ပါ။

---

## အဆင့် ၁ – Telegram bot ဖွင့်ခြင်း (၃ မိနစ်)
1. Telegram မှာ **@BotFather** ကို ရှာပြီး `/newbot` ပို့ပါ။
2. နာမည်ပေးပါ (ဥပမာ `Mi Mee Helper`)၊ username ပေးပါ (ဥပမာ `mimee_helper_bot`)။
3. BotFather က ပေးတဲ့ **token** (`123456:ABC...` ပုံစံ) ကို မှတ်ထားပါ → `TELEGRAM_BOT_TOKEN`

## အဆင့် ၂ – OpenAI key (GPT ပုံဆွဲဖို့) (၅ မိနစ်)
1. https://platform.openai.com မှာ account ဖွင့်ပါ။
2. **Settings → Billing** မှာ credit **$5** ဖြည့်ပါ။
3. **Settings → Organization → Verify** လုပ်ခိုင်းရင် လုပ်ပေးပါ (GPT Image သုံးဖို့ လိုနိုင်ပါတယ်)။
4. **API keys → Create new secret key** → key ကို မှတ်ထားပါ → `OPENAI_API_KEY`

## အဆင့် ၃ – Gemini key (မြန်မာစာ ရေးဖို့၊ အခမဲ့) (၂ မိနစ်)
1. https://aistudio.google.com/apikey ကို ဖွင့်ပါ။
2. **Create API key** → မှတ်ထားပါ → `GEMINI_API_KEY`

## အဆင့် ၄ – Make မှာ scenario ၂ ခု ဆောက်ခြင်း (၁၅ မိနစ်)
https://www.make.com မှာ Free account ဖွင့်ပါ။

### Scenario A – "MiMee Prices" (OneDrive ဈေးဖတ်ဖို့)
1. **Create a new scenario** → **+** → **Webhooks → Custom webhook** → **Add** → နာမည် `mimee-prices` → **Save**။
   ပေါ်လာတဲ့ **URL** ကို copy ကူးပြီး မှတ်ထားပါ → `MAKE_PRICES_URL`
2. Webhook ဘေးက **+** → **OneDrive → Download a file**။ Microsoft account နဲ့ ချိတ်ပါ။
   File: `Cat food stock and orders.xlsx` ကို ရွေးပါ။
3. Webhook နဲ့ OneDrive ကြားက မျဉ်းကို နှိပ်ပြီး **Set up a filter**:
   Condition: `key` (Webhook ထဲက) **Equal to** (Claude ပေးထားတဲ့ MAKE_KEY)
   *(Webhook structure မပေါ်သေးရင် – Webhook ကို နှိပ် → **Redetermine data structure** → browser မှာ
   `MAKE_PRICES_URL?key=test` ကို ဖွင့်ပါ။ ဒါဆို `key` ပေါ်လာပါမယ်။)*
4. **+** → **Webhooks → Webhook response**: Status `200`၊ Body = OneDrive module ရဲ့ **Data** ကို ရွေးပါ။
5. ဘယ်ဘက်အောက် **Scheduling** ကို **Immediately** ထားပြီး scenario ကို **ON** လုပ်ပါ။

### Scenario B – "MiMee Facebook" (Facebook တင်ဖို့)
1. Scenario အသစ် → **Webhooks → Custom webhook** → နာမည် `mimee-facebook` → URL ကို မှတ်ထားပါ → `MAKE_FB_URL`
2. Webhook ကို နှိပ် → **Redetermine data structure** → browser မှာ ဒါကို ဖွင့်ပါ:
   `MAKE_FB_URL?key=test&image_url=https://example.com/a.jpg&message=hello`
   → `key`, `image_url`, `message` ပေါ်လာပါမယ်။
3. **+** → **Facebook Pages → Upload a Photo**။ Facebook နဲ့ ချိတ်ပြီး Page **Mi Mee Store** ကို ရွေးပါ။
   Photo: **Download photo from URL** → URL = `image_url`၊ Message/Caption = `message`
4. Filter (အပေါ်ကလိုပဲ): `key` **Equal to** (Claude ပေးထားတဲ့ MAKE_KEY)
5. **+** → **Webhooks → Webhook response** → Status `200`။
6. Scheduling **Immediately**၊ scenario **ON**။

## အဆင့် ၅ – GitHub (စနစ် အလုပ်လုပ်မယ့်နေရာ) (၁၀ မိနစ်)
1. https://github.com မှာ account ဖွင့်ပါ။
2. **New repository** → နာမည် `mimee-autopost` → **Public** → **Create**။
   *(Public ဖြစ်မှ GitHub က အခမဲ့ အမြဲ run ပေးပြီး Facebook က ပုံကို ယူနိုင်ပါတယ်။ Key တွေကတော့ Secrets ထဲမှာ လျှို့ဝှက်ထားလို့ ဘယ်သူမှ မမြင်ရပါ။)*
3. **uploading an existing file** ကို နှိပ်ပြီး zip ဖြည်ထားတဲ့ `mimee-autopost` ဖိုင်တွဲ **ထဲက ဖိုင်/ဖိုင်တွဲ အားလုံး** ကို ဆွဲထည့်ပြီး **Commit changes**။
   ⚠️ `.github` ဖိုင်တွဲ ပါ/မပါ စစ်ပါ (Mac မှာ ဖျောက်ထားတတ်ပါတယ်၊ Finder မှာ `Cmd+Shift+.` နှိပ်ရင် မြင်ရပါမယ်)။
4. **Settings → Secrets and variables → Actions → New repository secret** မှာ တစ်ခုချင်း ထည့်ပါ:

| Name | Value |
|---|---|
| `OPENAI_API_KEY` | အဆင့် ၂ |
| `GEMINI_API_KEY` | အဆင့် ၃ |
| `TELEGRAM_BOT_TOKEN` | အဆင့် ၁ |
| `MAKE_PRICES_URL` | အဆင့် ၄-A |
| `MAKE_FB_URL` | အဆင့် ၄-B |
| `MAKE_KEY` | (Claude ပေးထားတဲ့ MAKE_KEY) |

5. **Actions** tab → "I understand… enable" ကို နှိပ်ပါ။

## အဆင့် ၆ – Telegram ချိတ်ပြီး စမ်းခြင်း (၅ မိနစ်)
1. Telegram မှာ သင့် bot ကို ဖွင့်ပြီး `/start` ပို့ပါ။
2. GitHub → **Actions → Telegram and publish → Run workflow** (သို့မဟုတ် ၁၅ မိနစ် စောင့်ပါ)။
3. Bot က **"သင့် Chat ID က 12345…"** လို့ ပြန်ပို့ပါမယ်။ အဲဒီ နံပါတ်ကို secret `TELEGRAM_CHAT_ID` အဖြစ် ထည့်ပါ။
4. **Actions → Weekly posts → Run workflow** နှိပ်ပါ → ၅–၁၀ မိနစ်အတွင်း Telegram မှာ post ၃ ခု ရောက်လာပါမယ် 🎉

---

## နေ့စဉ် အသုံးပြုနည်း (Telegram ထဲမှာပဲ)
- ✅ **Approve** → သတ်မှတ်ချိန် (အင်္ဂါ/ကြာသပတေး ည ၇၊ စနေ ည ၈) မှာ အလိုအလျောက် တင်ပါမယ်
- ✏️ **Revise** → ဘာပြင်ချင်လဲ ရေးပို့ရုံပါ (ဥပမာ "ကြောင်ကို Luna ပြောင်း" / "ခေါင်းစဉ် ပိုတို")
- ❌ **Reject** → မတင်ပါ
- Post အသစ်လိုရင် စာရိုက်ပို့ရုံပါ:
  - `Kitten 10% လျှော့ဈေး ဒီဇင်ဘာ ၃၁ ထိ`
  - `Hair & Skin ပစ္စည်းအသစ် ရောက်ပြီ ဒီနေ့ည ၈ နာရီ တင်`
  - `ဇန်နဝါရီ ၁ ဆိုင်ပိတ်မယ် ကြေညာပေး`
- `/list` → စောင့်နေတဲ့ post များ
- ဈေးပြောင်းချင်ရင် → OneDrive ဖိုင်ထဲက **Prices** tab မှာပဲ ပြင်ပါ

## သိထားသင့်တာ
- Bot က ၁၅ မိနစ်တစ်ခါ စစ်လို့ ခလုတ်နှိပ်ပြီး အဖြေရဖို့ မိနစ်အနည်းငယ် ကြာနိုင်ပါတယ်။
- Stock 0 (Packs left = 0) သို့မဟုတ် ဈေးမရှိတဲ့ ပစ္စည်းကို ကြော်ငြာ post မထုတ်ပါ။
- OneDrive ဖိုင်ထဲက Orders (ဝယ်သူ အချက်အလက်) ကို မသုံး၊ မသိမ်းပါ။
- ခွဲထုပ်ပုံ အသစ်ထည့်ချင်ရင် `assets/products/pack_<ပစ္စည်း>.jpg` အဖြစ် upload လုပ်ပြီး `config/products.json` မှာ `"pack"` ကို ဖြည့်ပါ (Claude ကို ပြင်ခိုင်းလို့လည်း ရပါတယ်)။
- Reels/ဗီဒီယို post တွေကို နောက်အဆင့်မှာ ထပ်ထည့်ပါမယ်။

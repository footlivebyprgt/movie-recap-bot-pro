# 🎬 Movie Recap AI Bot

AI အသုံးပြုပြီး ဗီဒီယိုများကို dramatic Burmese movie recap များအဖြစ် အလိုအလျောက် ပြောင်းလဲပေးနိုင်သော Tool ဖြစ်ပါသည်။

## Features
- **AI Script Generation**: Google Gemini 2.0 Flash ကိုသုံးပြီး ဗီဒီယိုကို ကြည့်ကာ မြန်မာလို ဇာတ်ညွှန်းရေးပေးခြင်း။
- **AI Voiceover**: Edge TTS ကိုသုံးပြီး သဘာဝကျသော မြန်မာအသံ (ကျား/မ) များဖြင့် အသံသွင်းပေးခြင်း။
- **Video Rendering**: Video နှင့် Audio ကို ပေါင်းစပ်ပေးခြင်း။
- **Branding**: ကိုယ်ပိုင် Logo ကို ဗီဒီယိုပေါ်တွင် Overlay ထည့်သွင်းနိုင်ခြင်း။

## Setup & Installation

### 1. Prerequisites
- Python 3.10+
- FFmpeg (System package)

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configuration
Streamlit secrets ထဲတွင် Gemini API Key ထည့်ရန် လိုအပ်ပါသည်။
`.streamlit/secrets.toml` ဖိုင်တည်ဆောက်ပြီး အောက်ပါအတိုင်း ထည့်ပါ-
```toml
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY_HERE"
```

### 4. Run Application
```bash
streamlit run app.py
```

## How to Use
1. **Media Upload**: Recap လုပ်လိုသော ဗီဒီယိုဖိုင်ကို တင်ပါ။
2. **AI Script**: 'Generate Detailed Script' ကိုနှိပ်ပြီး AI ကို ဇာတ်ညွှန်းရေးခိုင်းပါ။ လိုအပ်သလို ပြန်ပြင်နိုင်ပါသည်။
3. **Voice Settings**: အသံရွေးချယ်ပြီး 'Generate/Preview AI Voice' ကိုနှိပ်ပါ။
4. **Branding**: Logo ရှိလျှင် တင်ပြီး နေရာရွေးချယ်ပါ။
5. **Final Output**: 'Generate & Download Final Video' ကိုနှိပ်ပြီး အချောသတ်ဗီဒီယိုကို ရယူပါ။

## Technical Details
- **Frontend**: Streamlit
- **AI Model**: Google Gemini 2.0 Flash
- **TTS**: Microsoft Edge TTS (Burmese Neural)
- **Video Engine**: MoviePy

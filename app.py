import streamlit as st
import google.generativeai as genai
import asyncio
import edge_tts
import os
import tempfile
import time
import shutil
import uuid
import re
from moviepy.editor import VideoFileClip, AudioFileClip, ImageClip, CompositeVideoClip, vfx
from youtube_transcript_api import YouTubeTranscriptApi

# --- Constants & Configuration ---
TEMP_DIR = "temp_data"
os.makedirs(TEMP_DIR, exist_ok=True)

# --- UI Styling ---
st.set_page_config(page_title="Movie Recap AI Bot Pro", layout="wide")
st.markdown("<h1 style='text-align: center; color: #00f2ff;'>🎬 MOVIE RECAP BOT PRO</h1>", unsafe_allow_html=True)
st.divider()

# --- Helper Functions ---
def cleanup_old_files():
    now = time.time()
    for f in os.listdir(TEMP_DIR):
        f_path = os.path.join(TEMP_DIR, f)
        if os.stat(f_path).st_mtime < now - 3600:
            if os.path.isfile(f_path): os.remove(f_path)
            elif os.path.isdir(f_path): shutil.rmtree(f_path)

def get_session_id():
    if 'session_id' not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())
    return st.session_state.session_id

def extract_youtube_id(url):
    pattern = r'(?:v=|\/)([0-9A-Za-z_-]{11}).*'
    match = re.search(pattern, url)
    return match.group(1) if match else None

def get_youtube_transcript(video_id):
    try:
        # Use instance-based approach for better compatibility
        api = YouTubeTranscriptApi()
        transcript_list = api.list(video_id)
        
        # Try to find English or Burmese transcript, fallback to first available
        try:
            transcript = transcript_list.find_transcript(['en', 'my'])
        except:
            transcript = next(iter(transcript_list))
            
        data = transcript.fetch()
        # Handle both list of dicts and list of objects
        texts = []
        for t in data:
            if isinstance(t, dict):
                texts.append(t.get('text', ''))
            else:
                texts.append(getattr(t, 'text', ''))
        return " ".join(texts)
    except Exception as e:
        return f"Error getting transcript: {str(e)}"

# --- Backend Functions ---
def get_ai_script(content, is_video=True):
    if "GEMINI_API_KEY" not in st.secrets:
        st.error("GEMINI_API_KEY missing!")
        return ""
    
    genai.configure(api_key=st.secrets["GEMINI_API_KEY"])
    # Use the specific model name requested
    model_name = 'gemini-flash-latest'
    model = genai.GenerativeModel(model_name)
    
    prompt = "Write a detailed, dramatic Burmese movie recap script (Storyteller style). Output ONLY the narration text in Burmese."
    
    try:
        if is_video:
            # For google-generativeai, we need to upload the file first or use parts
            # But for simplicity and quota, using transcript is better. 
            # If video is used, we use the newer generativeai upload method:
            video_file = genai.upload_file(path=content)
            # Wait for processing
            while video_file.state.name == "PROCESSING":
                time.sleep(2)
                video_file = genai.get_file(video_file.name)
            
            response = model.generate_content([prompt, video_file])
            return response.text
        else:
            full_prompt = f"{prompt}\n\nBased on this transcript:\n{content}"
            response = model.generate_content(full_prompt)
            return response.text
    except Exception as e:
        st.error(f"AI Error: {str(e)}")
        return ""

async def generate_voice(text, voice_name, output_path):
    try:
        communicate = edge_tts.Communicate(text, voice_name)
        await communicate.save(output_path)
        return True
    except Exception as e:
        st.error(f"Voice Error: {str(e)} Kesha"); return False

def render_video(v_path, a_path, l_path, l_pos, out_path, speed=1.0, auto_sync=False):
    try:
        video = VideoFileClip(v_path)
        audio = AudioFileClip(a_path)
        
        # Apply manual speed
        if speed != 1.0:
            audio = audio.fx(vfx.speedx, speed)
            
        # Apply auto-sync if audio is longer than video
        if auto_sync and audio.duration > video.duration:
            sync_speed = audio.duration / video.duration
            audio = audio.fx(vfx.speedx, sync_speed)
        elif audio.duration > video.duration:
            audio = audio.subclip(0, video.duration)
            
        final = video.set_audio(audio)
        if l_path and os.path.exists(l_path):
            logo = ImageClip(l_path).set_duration(video.duration).resize(height=video.h/10).margin(20, opacity=0)
            pos = {"top-right": ("right", "top"), "top-left": ("left", "top"), "bottom-right": ("right", "bottom"), "bottom-left": ("left", "bottom")}.get(l_pos, ("right", "top"))
            final = CompositeVideoClip([final, logo.set_position(pos)])
        final.write_videofile(out_path, codec="libx264", audio_codec="aac", fps=24)
        video.close(); audio.close()
        return True
    except Exception as e:
        st.error(f"Render Error: {str(e)}"); return False

# --- UI Flow ---
cleanup_old_files()
sid = get_session_id()

st.subheader("📂 1. Input Source")
input_mode = st.radio("Source ရွေးချယ်ပါ", ["YouTube Link (Fast)", "Manual Transcript (Paste)", "Upload Video File"])

if input_mode == "YouTube Link (Fast)":
    yt_url = st.text_input("YouTube URL ထည့်ပါ")
    if yt_url:
        vid = extract_youtube_id(yt_url)
        if vid:
            if st.button("Generate Script from YouTube"):
                with st.spinner("Transcript ဆွဲယူပြီး ဇာတ်ညွှန်းရေးနေသည်..."):
                    transcript = get_youtube_transcript(vid)
                    if "Error" not in transcript:
                        script = get_ai_script(transcript, is_video=False)
                        st.session_state.script = script
                    else: 
                        st.error(transcript)
                        st.info("💡 YouTube က IP ပိတ်ထားတာဖြစ်နိုင်ပါတယ်။ 'Manual Transcript (Paste)' mode ကို သုံးပြီး စာသားကို ကူးထည့်ပေးပါ။")
        else: st.error("Invalid YouTube URL")

elif input_mode == "Manual Transcript (Paste)":
    st.info("💡 YouTube Transcript ကို https://youtubetotranscript.com/ ကဲ့သို့ site များမှ ကူးယူပြီး အောက်တွင် ထည့်ပေးပါ။")
    raw_transcript = st.text_area("Transcript စာသားများကို ဒီမှာ Paste လုပ်ပါ:", height=200)
    if st.button("Generate Script from Paste"):
        if raw_transcript:
            with st.spinner("ဇာတ်ညွှန်းရေးနေသည်..."):
                script = get_ai_script(raw_transcript, is_video=False)
                st.session_state.script = script
        else: st.warning("စာသား အရင်ထည့်ပါ။")
else:
    v_file = st.file_uploader("ဗီဒီယိုဖိုင်တင်ပါ", type=['mp4', 'webm'])
    if v_file:
        v_path = os.path.join(TEMP_DIR, f"in_{sid}.mp4")
        with open(v_path, "wb") as f: f.write(v_file.read())
        st.session_state.v_path = v_path
        if st.button("Generate Script from Video"):
            with st.spinner("ဗီဒီယိုကို AI မှ ကြည့်ရှုပြီး ဇာတ်ညွှန်းရေးနေသည်..."):
                script = get_ai_script(v_path, is_video=True)
                st.session_state.script = script

st.divider()
st.subheader("🤖 2. AI Script Output")
final_script = st.text_area("ဇာတ်ညွှန်းကို ဤနေရာတွင် ပြင်ဆင်နိုင်သည်:", value=st.session_state.get('script', ""), height=250)

st.divider()
st.subheader("🎙️ 3. Voice Settings")
col1, col2 = st.columns(2)
with col1:
    v_choice = st.radio("အသံရွေးပါ", ["Male (Thiha)", "Female (Nilar)"])
    v_name = "my-MM-ThihaNeural" if "Male" in v_choice else "my-MM-NilarNeural"
    
    a_speed = st.slider("Audio Speed (အသံအမြန်နှုန်း)", 0.8, 1.5, 1.1, 0.1)
    a_sync = st.checkbox("Auto-sync Audio to Video Duration", value=True)
    
    if st.button("Generate AI Voice"):
        if final_script:
            with st.spinner("အသံသွင်းနေသည်..."):
                a_path = os.path.join(TEMP_DIR, f"au_{sid}.mp3")
                if asyncio.run(generate_voice(final_script, v_name, a_path)):
                    st.session_state.a_path = a_path; st.audio(a_path)
        else: st.warning("Script အရင်ထုတ်ပါ။")
with col2:
    custom_a = st.file_uploader("ကိုယ်ပိုင်အသံတင်ရန် (Optional)", type=['mp3', 'wav'])
    if custom_a:
        a_path = os.path.join(TEMP_DIR, f"ca_{sid}.mp3")
        with open(a_path, "wb") as f: f.write(custom_a.read())
        st.session_state.a_path = a_path

st.divider()
st.subheader("🖼️ 4. Branding & Render")
c3, c4 = st.columns(2)
with c3:
    logo = st.file_uploader("Logo တင်ပါ", type=['png', 'jpg'])
    if logo:
        l_path = os.path.join(TEMP_DIR, f"lo_{sid}.png")
        with open(l_path, "wb") as f: f.write(logo.read())
        st.session_state.l_path = l_path
with c4:
    l_pos = st.selectbox("Logo Position", ["top-right", "top-left", "bottom-right", "bottom-left"])

if st.button("🚀 Generate & Download Final Video"):
    if 'a_path' in st.session_state and ('v_path' in st.session_state or input_mode == "YouTube Link (Recommended)"):
        if input_mode == "YouTube Link (Recommended)" and 'v_path' not in st.session_state:
            st.error("Render လုပ်ရန် Video ဖိုင်လိုအပ်ပါသည်။ Video ဖိုင်ကို Download ဆွဲပြီး 'Upload Video File' mode တွင် ပြန်တင်ပေးပါ။")
        else:
            out_v = os.path.join(TEMP_DIR, f"fin_{sid}.mp4")
            with st.spinner("ဗီဒီယို Render လုပ်နေသည်..."):
                if render_video(st.session_state.v_path, st.session_state.a_path, st.session_state.get('l_path'), l_pos, out_v, speed=a_speed, auto_sync=a_sync):
                    st.success("Rendering ပြီးပါပြီ!")
                    with open(out_v, "rb") as f:
                        st.download_button("⬇️ Download Final Video", f, "final_recap.mp4", "video/mp4")
                    st.video(out_v)
    else: st.error("ဗီဒီယိုနှင့် အသံဖိုင် လိုအပ်ပါသည်။")

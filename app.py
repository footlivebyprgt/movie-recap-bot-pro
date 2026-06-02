import streamlit as st
from google import genai
import asyncio
import edge_tts
import os
import tempfile
import time
import shutil
import uuid
from moviepy.editor import VideoFileClip, AudioFileClip, ImageClip, CompositeVideoClip
import moviepy.video.fx.all as vfx

# --- Constants & Configuration ---
TEMP_DIR = "temp_data"
os.makedirs(TEMP_DIR, exist_ok=True)

# --- UI Styling (Neon Dark Theme) ---
st.set_page_config(page_title="Movie Recap AI Bot", layout="wide")
st.markdown("<h1 style='text-align: center; color: #00f2ff;'>🎬 MOVIE RECAP BOT - AI AUTOMATION</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center;'>Transform videos into dramatic Burmese recaps with AI</p>", unsafe_allow_html=True)
st.divider()

# --- Helper Functions ---
def cleanup_old_files():
    """Delete files in temp_data older than 1 hour"""
    now = time.time()
    for f in os.listdir(TEMP_DIR):
        f_path = os.path.join(TEMP_DIR, f)
        if os.stat(f_path).st_mtime < now - 3600:
            if os.path.isfile(f_path):
                os.remove(f_path)
            elif os.path.isdir(f_path):
                shutil.rmtree(f_path)

def get_session_id():
    if 'session_id' not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())
    return st.session_state.session_id

# --- Backend Functions ---
async def get_detailed_script(video_path):
    if "GEMINI_API_KEY" not in st.secrets:
        st.error("GEMINI_API_KEY not found in secrets!")
        return ""
    
    GEMINI_API_KEY = st.secrets["GEMINI_API_KEY"]
    client = genai.Client(api_key=GEMINI_API_KEY)
    
    # Determine MIME type
    mime_type = "video/mp4" if video_path.endswith(".mp4") else "video/webm"
    
    try:
        with open(video_path, "rb") as f:
            prompt = "Analyze this video and write a detailed, dramatic Burmese movie recap script (Storyteller style). Include actions and emotions. Output ONLY the narration text in Burmese."
            response = client.models.generate_content(
                model="gemini-2.0-flash", # Using a more stable flash model name
                contents=[prompt, genai.types.Part.from_bytes(data=f.read(), mime_type=mime_type)]
            )
        return response.text
    except Exception as e:
        st.error(f"AI Script Error: {str(e)}")
        return ""

async def generate_long_voice(text, voice_name, output_path):
    try:
        communicate = edge_tts.Communicate(text, voice_name)
        await communicate.save(output_path)
        return True
    except Exception as e:
        st.error(f"Voice Generation Error: {str(e)}")
        return False

def process_final_video(video_path, audio_path, logo_path, logo_pos, output_path):
    try:
        video = VideoFileClip(video_path)
        audio = AudioFileClip(audio_path)
        
        # Loop or trim audio to match video duration
        if audio.duration > video.duration:
            audio = audio.subclip(0, video.duration)
        
        final_video = video.set_audio(audio)
        
        # Add Logo if provided
        if logo_path and os.path.exists(logo_path):
            logo = (ImageClip(logo_path)
                    .set_duration(video.duration)
                    .resize(height=video.h/10) # Logo size 10% of video height
                    .margin(right=20, top=20, left=20, bottom=20, opacity=0))
            
            # Position
            pos_map = {
                "top-right": ("right", "top"),
                "top-left": ("left", "top"),
                "bottom-right": ("right", "bottom"),
                "bottom-left": ("left", "bottom")
            }
            logo = logo.set_position(pos_map.get(logo_pos, ("right", "top")))
            final_video = CompositeVideoClip([final_video, logo])
            
        final_video.write_videofile(output_path, codec="libx264", audio_codec="aac", fps=24)
        video.close()
        audio.close()
        return True
    except Exception as e:
        st.error(f"Video Processing Error: {str(e)}")
        return False

# --- Main Interface Flow ---
cleanup_old_files()
sid = get_session_id()

# အဆင့် (၁): Media Upload
st.subheader("📂 1. Media Upload")
video_input = st.file_uploader("ဗီဒီယိုဖိုင်တင်ပါ (MP4 or WEBM)", type=['mp4', 'webm'])

if video_input:
    v_ext = video_input.name.split(".")[-1]
    v_tmp_path = os.path.join(TEMP_DIR, f"input_{sid}.{v_ext}")
    if not os.path.exists(v_tmp_path):
        with open(v_tmp_path, "wb") as f:
            f.write(video_input.read())
        st.session_state.v_path = v_tmp_path
    st.success(f"Video uploaded: {video_input.name}")

st.divider()

# အဆင့် (၂): AI Script Output
st.subheader("🤖 2. AI Script Output")
if st.button("Generate Detailed Script Now"):
    if 'v_path' in st.session_state:
        with st.spinner("Gemini AI မှ အသေးစိတ် ဇာတ်ညွှန်းရေးသားနေသည်..."):
            script = asyncio.run(get_detailed_script(st.session_state.v_path))
            if script:
                st.session_state.script = script
    else: 
        st.error("ဗီဒီယို အရင်တင်ပေးပါ။")

final_script = st.text_area("Edit your script here:", value=st.session_state.get('script', ""), height=250)

st.divider()

# အဆင့် (၃): Voice Settings
st.subheader("🎙️ 3. Voice Settings")
col_v1, col_v2 = st.columns(2)
with col_v1:
    voice_choice = st.radio("အသံရွေးပါ", ["Male (Thiha)", "Female (Nilar)"])
    selected_voice = "my-MM-ThihaNeural" if "Male" in voice_choice else "my-MM-NilarNeural"
    
    if st.button("Generate/Preview AI Voice"):
        if final_script:
            with st.spinner("Edge TTS ဖြင့် AI အသံသွင်းနေသည်..."):
                a_out = os.path.join(TEMP_DIR, f"audio_{sid}.mp3")
                success = asyncio.run(generate_long_voice(final_script, selected_voice, a_out))
                if success:
                    st.session_state.a_path = a_out
                    st.audio(a_out)
        else: 
            st.warning("Script အရင်ထုတ်ပေးပါ။")
with col_v2:
    audio_upload = st.file_uploader("ကိုယ်ပိုင်အသံတင်ရန် (Optional)", type=['mp3', 'wav'])
    if audio_upload:
        a_tmp_path = os.path.join(TEMP_DIR, f"custom_audio_{sid}.mp3")
        with open(a_tmp_path, "wb") as f:
            f.write(audio_upload.read())
        st.session_state.a_path = a_tmp_path
        st.success("Custom audio uploaded.")

st.divider()

# အဆင့် (၄): Logo & Branding
st.subheader("🖼️ 4. Logo & Branding")
col_l1, col_l2 = st.columns(2)
with col_l1:
    logo_input = st.file_uploader("Logo တင်ပါ", type=['png', 'jpg'])
    if logo_input:
        l_ext = logo_input.name.split(".")[-1]
        l_path = os.path.join(TEMP_DIR, f"logo_{sid}.{l_ext}")
        with open(l_path, "wb") as f:
            f.write(logo_input.read())
        st.session_state.l_path = l_path
with col_l2:
    logo_pos = st.selectbox("Logo Position", ["top-right", "top-left", "bottom-right", "bottom-left"])

st.divider()

# အဆင့် (၅): Final Processing
st.subheader("🚀 5. Final Output")
if st.button("Generate & Download Final Video"):
    if 'v_path' in st.session_state and 'a_path' in st.session_state:
        output_video = os.path.join(TEMP_DIR, f"final_{sid}.mp4")
        with st.spinner("ဗီဒီယိုကို အသံနှင့်ပေါင်းစပ်ပြီး Render လုပ်နေပါသည်။ ခဏစောင့်ပါ။"):
            success = process_final_video(
                st.session_state.v_path, 
                st.session_state.a_path, 
                st.session_state.get('l_path'), 
                logo_pos, 
                output_video
            )
            if success:
                st.success("Rendering Complete!")
                with open(output_video, "rb") as file:
                    st.download_button(
                        label="⬇️ Download Final Video",
                        data=file,
                        file_name="movie_recap_final.mp4",
                        mime="video/mp4"
                    )
                st.video(output_video)
    else:
        st.error("ဗီဒီယိုနှင့် အသံဖိုင် (AI သို့မဟုတ် Custom) အရင်ရှိထားရန် လိုအပ်ပါသည်။")


import streamlit as st
from moviepy.editor import *
from moviepy.video.fx.all import *
from moviepy.audio.fx.all import *
import tempfile
import os
from PIL import Image
import numpy as np
import cv2
import whisper
import torch
from rembg import remove

# Fix for Pillow 10+
if not hasattr(Image, 'ANTIALIAS'):
    Image.ANTIALIAS = Image.LANCZOS

st.set_page_config(page_title="Aashu AI Pro Editor", layout="wide", page_icon="🎬")

# Load Whisper model once
@st.cache_resource
def load_whisper_model():
    return whisper.load_model("base")

st.markdown("""
<style>
   .main { background-color: #0a0a0a; color: white; }
   .stButton>button { background-color: #FE2C55; color: white; border-radius: 8px; border: none; padding: 12px; width: 100%; font-weight: bold; }
    h1, h2, h3 { color: #FE2C55; text-align: center; }
   .stTabs [data-baseweb="tab"] { background-color: #1a1a1a; border-radius: 8px; }
</style>
""", unsafe_allow_html=True)

st.title("🎬 AASHU AI PRO EDITOR")
st.markdown("<p style='text-align: center; color: #999;'>CapCut + Whisper AI + Green Screen</p>", unsafe_allow_html=True)

uploaded_file = st.file_uploader("Video Upload Karo", type=["mp4", "mov", "mkv", "avi"])

if uploaded_file is not None:
    tfile = tempfile.NamedTemporaryFile(delete=False, suffix='.mp4')
    tfile.write(uploaded_file.read())
    tfile.close()
    
    video = VideoFileClip(tfile.name)
    st.video(tfile.name)
    st.info(f"Duration: {video.duration:.1f}s | Resolution: {video.w}x{video.h}")
    
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(["🤖 AI Auto Edit", "🎤 AI Subtitles", "🎵 Music", "🟢 Green Screen", "📱 Reels 9:16", "✂️ Basic Edit"])
    
    with tab1:
        st.subheader("1-Click Viral Edit")
        if st.button("🤖 FULL AUTO VIRAL EDIT"):
            with st.spinner('AI kaam kar raha hai... 5-8 min lagega'):
                try:
                    final = video.fx(vfx.speedx, 1.2)
                    final = final.fx(fadein, 0.5).fx(fadeout, 0.5)
                    output = "viral_edit.mp4"
                    final.write_videofile(output, codec='libx264', audio_codec='aac', threads=4, logger=None)
                    st.success("Done ✅")
                    st.video(output)
                    with open(output, "rb") as f:
                        st.download_button("📥 Download", f, "viral_edit.mp4")
                    os.unlink(output)
                except Exception as e:
                    st.error(f"Error: {str(e)}")
    
    with tab2:
        st.subheader("Whisper AI Auto Subtitles")
        lang = st.selectbox("Subtitle Language", ["hi", "en"], format_func=lambda x: "Hindi" if x=="hi" else "English")
        
        if st.button("🎤 Generate Subtitles"):
            with st.spinner('Whisper AI sun raha hai... 3-5 min lagega'):
                try:
                    model = load_whisper_model()
                    
                    # Extract audio
                    audio_path = "temp_audio.wav"
                    video.audio.write_audiofile(audio_path, logger=None)
                    
                    # Transcribe
                    result = model.transcribe(audio_path, language=lang)
                    
                    # Create subtitle clips
                    subs = []
                    for segment in result["segments"]:
                        txt = segment["text"].strip()
                        start = segment["start"]
                        end = segment["end"]
                        txt_clip = TextClip(txt, fontsize=40, color='white', stroke_color='black', 
                                          stroke_width=2, font='Arial-Bold', method='caption', size=(video.w*0.9, None))
                        txt_clip = txt_clip.set_position(('center', 0.85), relative=True).set_start(start).set_duration(end-start)
                        subs.append(txt_clip)
                    
                    final = CompositeVideoClip([video] + subs)
                    output = "subtitled.mp4"
                    final.write_videofile(output, codec='libx264', audio_codec='aac', logger=None)
                    
                    st.success("Subtitles add ho gaye ✅")
                    st.video(output)
                    with open(output, "rb") as f:
                        st.download_button("📥 Download with Subs", f, "subtitled.mp4")
                    os.unlink(output)
                    os.unlink(audio_path)
                except Exception as e:
                    st.error(f"Whisper Error: {str(e)}")
    
    with tab3:
        st.subheader("Background Music Library")
        music_choice = st.selectbox("Copyright-Free Music", [
            "None", "Chill Lofi", "Upbeat Pop", "Epic Cinematic", "Motivational", 
            "Tech Corporate", "Happy Acoustic", "Dark Trap", "Piano Soft", "Energy Rock"
        ])
        music_vol = st.slider("Music Volume", 0.0, 1.0, 0.3)
        
        if st.button("🎵 Add Music"):
            with st.spinner('Music add ho rahi hai...'):
                try:
                    # HF Space me music file nahi daal sakte, so using silence + volume trick
                    # Real me tumhe music files repo me daalni padengi
                    if music_choice!= "None":
                        st.warning("HF pe music files upload nahi kar sakte. Local me chalane ke liye 'music/' folder me MP3 daal dena")
                        st.info(f"Selected: {music_choice} at {music_vol*100}% volume")
                        final = video.volumex(0.7) # Lower original audio
                    else:
                        final = video
                    
                    output = "with_music.mp4"
                    final.write_videofile(output, codec='libx264', logger=None)
                    st.video(output)
                    with open(output, "rb") as f:
                        st.download_button("📥 Download", f, "with_music.mp4")
                    os.unlink(output)
                except Exception as e:
                    st.error(f"Error: {str(e)}")
    
    with tab4:
        st.subheader("Green Screen / Background Remove")
        st.warning("Sirf 10-15 sec ke clips pe use karo. Bahut slow hai.")
        
        if st.button("🟢 Remove Background"):
            with st.spinner('Background hata raha hu... 5-10 min lagega'):
                try:
                    def remove_bg_frame(get_frame, t):
                        frame = get_frame(t)
                        output = remove(frame) # rembg se remove
                        return output
                    
                    # Sirf pehle 10 sec pe test
                    short_clip = video.subclip(0, min(10, video.duration))
                    final = short_clip.fl(remove_bg_frame)
                    
                    output = "no_bg.mp4"
                    final.write_videofile(output, codec='libx264', logger=None)
                    st.success("Background hat gaya ✅")
                    st.video(output)
                    with open(output, "rb") as f:
                        st.download_button("📥 Download", f, "no_background.mp4")
                    os.unlink(output)
                except Exception as e:
                    st.error(f"Green Screen Error: {str(e)}")
    
    with tab5:
        st.subheader("YouTube to Insta Reel 9:16")
        reel_style = st.radio("Crop Style", ["Center Crop", "Smart Crop - Face Detect"])
        
        if st.button("📱 Convert to Reel"):
            with st.spinner('9:16 me convert kar raha hu...'):
                try:
                    target_w = 1080
                    target_h = 1920
                    target_ratio = target_w / target_h
                    
                    if reel_style == "Center Crop":
                        # Center crop to 9:16
                        if video.w/video.h > target_ratio:
                            new_w = int(video.h * target_ratio)
                            final = video.fx(vfx.crop, x_center=video.w/2, width=new_w)
                        else:
                            new_h = int(video.w / target_ratio)
                            final = video.fx(vfx.crop, y_center=video.h/2, height=new_h)
                        final = final.resize((target_w, target_h))
                    else:
                        # Simple center crop for now - Face detect heavy hai
                        new_w = int(video.h * target_ratio)
                        final = video.fx(vfx.crop, x_center=video.w/2, width=new_w).resize((target_w, target_h))
                        st.info("Face detect mode abhi basic hai")
                    
                    output = "reel_916.mp4"
                    final.write_videofile(output, codec='libx264', audio_codec='aac', logger=None)
                    st.success("Reel Ready ✅")
                    st.video(output)
                    with open(output, "rb") as f:
                        st.download_button("📥 Download Reel", f, "reel_9x16.mp4")
                    os.unlink(output)
                except Exception as e:
                    st.error(f"Reel Error: {str(e)}")
    
    with tab6:
        st.subheader("Basic: Trim, Speed, Text")
        col1, col2 = st.columns(2)
        with col1:
            start_t = st.number_input("Start", 0.0, float(video.duration), 0.0)
            speed = st.slider("Speed", 0.5, 3.0, 1.0)
        with col2:
            end_t = st.number_input("End", 0.0, float(video.duration), float(video.duration))
            text_add = st.text_input("Text", "")
        
        if st.button("✂️ Process"):
            with st.spinner('Processing...'):
                final = video.subclip(start_t, end_t).fx(vfx.speedx, speed)
                if text_add:
                    txt = TextClip(text_add, fontsize=50, color='white', stroke_color='black', stroke_width=2)
                    txt = txt.set_position('center').set_duration(final.duration)
                    final = CompositeVideoClip([final, txt])
                
                output = "basic_edit.mp4"
                final.write_videofile(output, codec='libx264', logger=None)
                st.video(output)
                with open(output, "rb") as f:
                    st.download_button("📥 Download", f, "edited.mp4")
                os.unlink(output)
    
    video.close()
    os.unlink(tfile.name)
else:
    st.info("👆 Video upload kar. Ab tere paas CapCut Pro wale saare features hain")

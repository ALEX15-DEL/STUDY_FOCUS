import io
import math
import random
import struct
import time
import wave
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Study Workspace", layout="wide")

# Subtle CSS for calm typography, clean borders, and muted styling
st.markdown("""
    <style>
    @import url('https://googleapis.com');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* Hide default colorful Streamlit header bar & footer */
    header[data-testid="stHeader"] { background: transparent; }
    footer { visibility: hidden; }

    /* Clean minimalist container spacing */
    .block-container {
        padding-top: 2.5rem;
        max-width: 960px;
    }

    /* Soft editorial card for the timer */
    .timer-card {
        background-color: #EFECE6;
        border: 1px solid #DFDBD2;
        border-radius: 12px;
        padding: 2.5rem 1.5rem;
        text-align: center;
        margin: 1rem 0 1.5rem 0;
    }
    .timer-time {
        font-size: 4rem;
        font-weight: 600;
        color: #2C302E;
        letter-spacing: -0.03em;
        margin: 0;
    }
    .timer-label {
        font-size: 0.9rem;
        color: #686E6B;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: 0.5rem;
    }

    /* Subtle button polish */
    .stButton > button {
        border-radius: 8px;
        font-weight: 500;
        border: 1px solid #4A6B5D;
        transition: all 0.2s ease;
    }
    </style>
""", unsafe_allow_html=True)

# Generate a soft 10-second loopable Brown Noise WAV in memory (no internet or files needed)
@st.cache_data
def generate_brown_noise(duration_sec=10, sample_rate=22050):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        last_out = 0.0
        frames = bytearray()
        for _ in range(duration_sec * sample_rate):
            white = random.uniform(-1.0, 1.0)
            last_out = (last_out + (0.02 * white)) / 1.02
            sample = int(max(-1.0, min(1.0, last_out * 2.5)) * 12000)
            frames.extend(struct.pack("<h", sample))
        wf.writeframes(bytes(frames))
    return buf.getvalue()

# Initialize session memory
if "tasks" not in st.session_state:
    st.session_state.tasks = []
if "study_logs" not in st.session_state:
    st.session_state.study_logs = []

# --- SIDEBAR: WORKING AMBIENT AUDIO ---
with st.sidebar:
    st.markdown("#### Ambient Audio")
    mode = st.radio(
        "Audio Source",
        ["Warm Brown Noise (Built-in)", "YouTube Study Link"],
        label_visibility="collapsed"
    )

    if mode == "Warm Brown Noise (Built-in)":
        audio_bytes = generate_brown_noise()
        st.audio(audio_bytes, format="audio/wav", loop=True)
        st.caption("Deep, low-frequency focus sound. Works offline and loops smoothly.")
    else:
        yt_url = st.text_input(
            "Paste full YouTube video link",
            value="https://youtube.com",
            placeholder="https://youtube.com..."
        )
        if yt_url and "watch?v=" in yt_url or "youtu.be/" in yt_url:
            st.video(yt_url)
        else:
            st.warning("Paste a full YouTube video URL (with watch?v=).")

# --- MAIN HEADER ---
st.markdown("## Study Workspace")
st.caption("A quiet space to plan revision, focus deeply, and track consistency.")

tab1, tab2, tab3 = st.tabs(["Study Planner", "Focus Timer", "Analytics"])

# --- TAB 1: STUDY PLANNER ---
with tab1:
    st.markdown("#### Add Revision Task")
    with st.form("task_form", clear_on_submit=True):
        col1, col2, col3 = st.columns([2, 2, 1])
        unit = col1.text_input("Unit", placeholder="e.g., Data Structures")
        topic = col2.text_input("Topic", placeholder="e.g., Binary Search Trees")
        priority = col3.selectbox("Priority", ["High", "Medium", "Low"])
        submitted = st.form_submit_button("Add to Queue")

        if submitted and unit and topic:
            st.session_state.tasks.append({
                "Unit": unit,
                "Topic": topic,
                "Priority": priority,
                "Completed": False
            })
            st.toast(f"Added {topic} ({unit})")

    if st.session_state.tasks:
        st.markdown("#### Current Queue")
        df_tasks = pd.DataFrame(st.session_state.tasks)
        edited_df = st.data_editor(
            df_tasks,
            use_container_width=True,
            num_rows="dynamic",
            hide_index=True
        )
        st.session_state.tasks = edited_df.to_dict("records")
    else:
        st.caption("Your queue is empty. Add a topic above to organize your session.")

# --- TAB 2: FOCUS TIMER ---
with tab2:
    col_left, col_right = st.columns([2, 1])
    active_unit = col_left.text_input("Current Unit", placeholder="e.g., Python Programming")
    minutes = col_right.number_input("Duration (mins)", min_value=5, max_value=90, value=25, step=5)

    timer_placeholder = st.empty()
    timer_placeholder.markdown(f"""
        <div class="timer-card">
            <div class="timer-label">Ready to Focus</div>
            <div class="timer-time">{minutes:02d}:00</div>
        </div>
    """, unsafe_allow_html=True)

    if st.button("Begin Session", type="primary"):
        if not active_unit:
            st.warning("Enter a unit name above before starting.")
        else:
            total_seconds = int(minutes * 60)
            for remaining in range(total_seconds, -1, -1):
                mins, secs = divmod(remaining, 60)
                timer_placeholder.markdown(f"""
                    <div class="timer-card">
                        <div class="timer-label">Focusing on {active_unit}</div>
                        <div class="timer-time">{mins:02d}:{secs:02d}</div>
                    </div>
                """, unsafe_allow_html=True)
                time.sleep(1)

            st.session_state.study_logs.append({
                "Unit": active_unit,
                "Minutes": minutes
            })
            st.toast(f"Logged {minutes} mins for {active_unit}.")

# --- TAB 3: ANALYTICS ---
with tab3:
    if st.session_state.study_logs:
        df_logs = pd.DataFrame(st.session_state.study_logs)
        total_mins = int(df_logs["Minutes"].sum())
        sessions_count = len(df_logs)

        m1, m2 = st.columns(2)
        m1.metric("Total Focus Time", f"{total_mins} mins", f"{total_mins / 60:.1f} hrs")
        m2.metric("Completed Sessions", f"{sessions_count}")

        st.markdown("#### Time by Unit")
        summary = df_logs.groupby("Unit")["Minutes"].sum()
        st.bar_chart(summary, color="#4A6B5D")
    else:
        st.caption("Complete a focus session to view your study breakdown.")


import os
import json
import uuid
from pathlib import Path
from datetime import datetime, timedelta
from contextlib import nullcontext

import streamlit as st
import pandas as pd
from dotenv import load_dotenv

from modules.content_engine import generate_content
from modules.media_engine import generate_relevant_images, create_voice_and_video
from modules.database import init_db, save_post, get_posts
from modules.scheduler import start_scheduler


# =====================================================
# INITIALIZATION
# =====================================================

ROOT = Path(__file__).resolve().parent

load_dotenv(ROOT / ".env")

init_db()
start_scheduler()

st.set_page_config(
    page_title="GenAI Content Agent",
    page_icon="🚀",
    layout="wide"
)


# =====================================================
# DARK NEON DASHBOARD THEME
# =====================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

:root {
    color-scheme: dark;
}

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background:
        radial-gradient(ellipse at 12% 0%, rgba(37,99,235,.22), transparent 34%),
        radial-gradient(ellipse at 88% 8%, rgba(147,51,234,.20), transparent 32%),
        linear-gradient(135deg, #050b1b 0%, #08142b 48%, #070d20 100%);
    color: #eef4ff;
}

[data-testid="stHeader"] {
    background: rgba(5,11,27,.78);
}

[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #071329 0%, #0b1530 55%, #090f22 100%);
    border-right: 1px solid rgba(99,142,255,.25);
}

[data-testid="stSidebar"] * {
    color: #e8efff !important;
}

.block-container {
    padding-top: 1.6rem;
    max-width: 1500px;
}

h1 {
    color: #f7f9ff !important;
    font-weight: 800 !important;
}

h2, h3 {
    color: #edf3ff !important;
    font-weight: 700 !important;
}

p, label {
    color: #c4d0e7;
}

div[data-testid="stMetric"] {
    background: linear-gradient(135deg, rgba(20,54,105,.92), rgba(36,26,91,.90));
    border: 1px solid rgba(91,139,255,.42);
    border-radius: 18px;
    padding: 18px 20px;
    box-shadow: 0 8px 28px rgba(0,0,0,.24);
}

div[data-testid="stMetric"] label {
    color: #b9c9e8 !important;
}

div[data-testid="stMetric"] [data-testid="stMetricValue"] {
    color: white !important;
    font-weight: 800;
}

div[data-testid="stForm"] {
    background: linear-gradient(145deg, rgba(16,31,64,.96), rgba(12,23,48,.96));
    border: 1px solid rgba(94,130,220,.35);
    border-radius: 15px;
    padding: 18px;
}

.stTextInput input,
.stTextArea textarea,
.stSelectbox div[data-baseweb="select"] > div,
.stDateInput input,
.stTimeInput input {
    background: #172440 !important;
    color: #f4f7ff !important;
    border: 1px solid #344b78 !important;
    border-radius: 11px !important;
}

.stButton > button,
.stFormSubmitButton > button,
button[kind="primary"] {
    color: white !important;
    font-weight: 700 !important;
    border: 0 !important;
    border-radius: 12px !important;
    padding: .68rem 1.1rem !important;
    background: linear-gradient(100deg, #a72cff, #5147ff 52%, #0ea5e9) !important;
    box-shadow: 0 7px 22px rgba(93,65,255,.30);
}

.stButton > button:hover {
    filter: brightness(1.12);
    transform: translateY(-1px);
}

div[role="radiogroup"] {
    gap: 7px;
}

div[role="radiogroup"] label {
    background: rgba(23,39,73,.75);
    border: 1px solid rgba(95,125,190,.25);
    border-radius: 11px;
    padding: 10px 12px;
}

div[role="radiogroup"] label:has(input:checked) {
    background: linear-gradient(100deg, #7c2cff, #245bdb);
    border-color: #8c7aff;
}

hr {
    border-color: rgba(110,145,210,.20) !important;
}

div[data-testid="stAlert"] {
    border-radius: 13px;
}

.hero {
    position: relative;
    overflow: hidden;
    padding: 30px 34px;
    margin-bottom: 22px;
    border-radius: 24px;
    border: 1px solid rgba(87,117,255,.45);
    background:
        radial-gradient(circle at 85% 15%, rgba(139,52,255,.55), transparent 27%),
        radial-gradient(circle at 72% 90%, rgba(0,155,255,.42), transparent 30%),
        linear-gradient(110deg, #10275b, #15104a 55%, #071d48);
    box-shadow: 0 15px 40px rgba(0,0,0,.28);
}

.hero-title {
    font-size: clamp(26px,3vw,42px);
    font-weight: 800;
    line-height: 1.15;
    color: #fff;
}

.hero-gradient {
    background: linear-gradient(90deg,#d58bff,#6bbcff);
    -webkit-background-clip: text;
    color: transparent;
}

.hero-sub {
    color: #d0ddf8;
    font-size: 15px;
    margin-top: 12px;
    max-width: 700px;
}

.hero-orb {
    position: absolute;
    right: 5%;
    top: 8%;
    font-size: 88px;
    filter: drop-shadow(0 0 24px #398bff);
}

.panel {
    background: linear-gradient(145deg, rgba(16,31,64,.92), rgba(10,21,44,.94));
    border: 1px solid rgba(91,127,207,.32);
    border-radius: 18px;
    padding: 18px 20px;
}

.feature {
    min-height: 116px;
    padding: 17px;
    border-radius: 16px;
    background: linear-gradient(145deg, rgba(34,42,105,.86), rgba(14,35,66,.92));
    border: 1px solid rgba(99,127,255,.30);
    text-align: center;
}

.feature-icon {
    font-size: 27px;
}

.feature-title {
    color: #f5f7ff;
    font-weight: 700;
    margin-top: 6px;
}

.feature-sub {
    color: #aebfdf;
    font-size: 12px;
    margin-top: 4px;
}

.activity {
    padding: 12px 2px;
    border-bottom: 1px solid rgba(118,145,200,.17);
    color: #e7efff;
    font-size: 14px;
}

.small-muted {
    color: #9eb1d4;
    font-size: 12px;
}
</style>
""", unsafe_allow_html=True)


# =====================================================
# DASHBOARD STATISTICS
# =====================================================

posts_for_dashboard = get_posts()

total_posts = len(posts_for_dashboard)

scheduled_count = sum(
    1 for p in posts_for_dashboard
    if str(p.get("status", "")).lower() == "scheduled"
)

published_count = sum(
    1 for p in posts_for_dashboard
    if str(p.get("status", "")).lower() == "published"
)


# =====================================================
# SIDEBAR
# =====================================================

with st.sidebar:

    st.markdown("""
    <div style='text-align:center;padding:12px 0 18px'>
        <div style='font-size:54px'>🚀</div>
        <div style='font-size:22px;font-weight:800'>GenAI Content Agent</div>
        <div style='color:#9fb3d9;font-size:12px;margin-top:6px'>
            CREATE • SCHEDULE • PUBLISH
        </div>
    </div>
    """, unsafe_allow_html=True)

    page = st.radio(
        "MAIN MENU",
        [
            "🏠 Dashboard",
            "✨ Generate Content",
            "🗓️ Scheduled Posts",
            "🔧 Setup"
        ]
    )

    st.markdown("---")
    st.markdown("**⚙️ Connected services**")

    st.markdown(
        f"""
        <div class='small-muted'>
        Gemini: {'Configured' if os.getenv('GEMINI_API_KEY') else 'API key needed'}<br>
        Pexels: {'Configured' if os.getenv('PEXELS_API_KEY') else 'Optional fallback'}<br>
        Meta: {'Configured' if os.getenv('META_ACCESS_TOKEN') else 'Publishing setup needed'}
        </div>
        """,
        unsafe_allow_html=True
    )

    st.info(
        "Keep the app running for scheduled jobs. "
        "For 24/7 scheduling, deploy on an always-on server."
    )


# =====================================================
# HERO SECTION
# =====================================================

st.markdown("""
<div class="hero">
    <div class="hero-orb">🤖</div>
    <div class="hero-title">
        Automated Content Creation<br>
        and <span class="hero-gradient">Scheduling Agent</span>
    </div>
    <div class="hero-sub">
        Create amazing content with AI, discover relevant media,
        generate voice-overs and schedule posts across your social platforms.
    </div>
</div>
""", unsafe_allow_html=True)


# =====================================================
# DASHBOARD PAGE
# =====================================================

if page == "🏠 Dashboard":

    st.subheader("📊 Your workspace overview")

    m1, m2, m3, m4 = st.columns(4)

    m1.metric("Total Posts", total_posts)
    m2.metric("Scheduled Posts", scheduled_count)
    m3.metric("Published Posts", published_count)
    m4.metric("AI Content Tools", "7")

    left, right = st.columns([1.55, 1])

    with left:

        st.markdown("""
        <div class='panel'>
            <h3>✨ Create your next idea</h3>
            <p>Enter any topic and let AI turn it into ready-to-review social content.</p>
            <p class='small-muted'>
                Choose Generate Content in the sidebar to start creating.
            </p>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("<br><h3>⚡ Powerful features</h3>", unsafe_allow_html=True)

        fcols = st.columns(3)

        features = [
            ("🧠", "AI Content", "Topic-based writing"),
            ("🖼️", "Relevant Images", "Visual discovery"),
            ("🎙️", "Voice Generation", "Narration audio"),
            ("🎬", "Video Creation", "Explainer video"),
            ("#️⃣", "Captions & Tags", "Social-ready copy"),
            ("📅", "Smart Scheduling", "Plan publishing")
        ]

        for index, feature in enumerate(features):
            with fcols[index % 3]:
                st.markdown(
                    f"""
                    <div class='feature'>
                        <div class='feature-icon'>{feature[0]}</div>
                        <div class='feature-title'>{feature[1]}</div>
                        <div class='feature-sub'>{feature[2]}</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

    with right:

        st.markdown(
            "<div class='panel'><h3>⚡ Recent activity</h3>",
            unsafe_allow_html=True
        )

        if posts_for_dashboard:

            for p in posts_for_dashboard[:5]:

                st.markdown(
                    f"""
                    <div class='activity'>
                        📌 <b>{p.get('title') or p.get('topic', 'Content')}</b><br>
                        <span class='small-muted'>
                            {p.get('status', 'Saved')} · {p.get('platform', 'Draft')}
                        </span>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

        else:

            st.markdown(
                "<div class='activity'>🌟 Your activity will appear here after you create and schedule your first post.</div>",
                unsafe_allow_html=True
            )

        st.markdown("</div>", unsafe_allow_html=True)

    st.stop()


# =====================================================
# PAGE CONTAINERS
# =====================================================

tab_create = (
    st.container()
    if page == "✨ Generate Content"
    else nullcontext()
)

tab_posts = (
    st.container()
    if page == "🗓️ Scheduled Posts"
    else nullcontext()
)

tab_setup = (
    st.container()
    if page == "🔧 Setup"
    else nullcontext()
)


# =====================================================
# GENERATE CONTENT PAGE
# =====================================================

with tab_create:

    st.subheader("1. Enter any topic")

    with st.form("create_form"):

        topic = st.text_input(
            "Topic",
            placeholder="Example: How to cook chicken biryani"
        )

        col1, col2, col3 = st.columns(3)

        with col1:

            language = st.selectbox(
                "Content and voice language",
                ["English", "Telugu", "Hindi", "Tamil", "Kannada"]
            )

        with col2:

            platform = st.selectbox(
                "Publishing platform",
                ["Instagram", "Facebook", "Draft only"]
            )

        with col3:

            make_video = st.checkbox(
                "Create narrated explainer video",
                value=True
            )

        submitted = st.form_submit_button(
            "Generate complete content",
            type="primary",
            width="stretch"
        )

    # GENERATE CONTENT

    if submitted:

        if not topic.strip():

            st.warning("Please enter a topic.")

        else:

            content_id = uuid.uuid4().hex[:10]

            try:

                with st.spinner("Generating topic-specific AI content..."):

                    content = generate_content(
                        topic.strip(),
                        language,
                        platform
                    )

                with st.spinner("Generating relevant images..."):

                    image_paths, credits = generate_relevant_images(
                        topic.strip(),
                        content,
                        content_id
                    )

                audio_path = ""
                video_path = ""

                if make_video:

                    with st.spinner("Generating voice-over and AI video..."):

                        audio_path, video_path = create_voice_and_video(
                            content,
                            image_paths,
                            content_id,
                            language
                        )

                st.session_state["latest"] = {
                    "id": content_id,
                    "topic": topic.strip(),
                    "content": content,
                    "images": image_paths,
                    "credits": credits,
                    "audio": audio_path,
                    "video": video_path,
                    "platform": platform
                }

                st.success("Content generation completed!")

            except Exception as exc:

                st.error(f"Generation failed: {exc}")

    # =================================================
    # DISPLAY LATEST GENERATED CONTENT
    # =================================================

    item = st.session_state.get("latest")

    if item is not None:

        content = item["content"]

        st.divider()

        st.subheader(
            content.get("title", "Generated content")
        )

        st.write(content.get("intro", ""))

        if content.get("materials"):

            st.markdown("**Ingredients / Materials / Tools**")

            st.write(" • ".join(content["materials"]))

        st.markdown("**Step-by-step process**")

        for i, step in enumerate(content.get("steps", []), 1):

            with st.expander(
                f"Step {i}: {step.get('heading', '')}",
                expanded=(i == 1)
            ):

                st.write(step.get("details", ""))

                if step.get("visual_query"):

                    st.caption(
                        "Visual search: " + step["visual_query"]
                    )

        st.markdown("**Caption**")

        st.write(content.get("caption", ""))

        st.write(" ".join(content.get("hashtags", [])))

        
        # ---------------------------------------------
        # REAL PHOTOS
        # ---------------------------------------------

        images = item.get("images") or []
        credits = item.get("credits") or []

        if images:

            st.divider()
            st.subheader("🖼️ Relevant Real Photos")

            st.success(
                f"{len(images)} relevant photos retrieved successfully."
            )

            for start in range(0, len(images), 3):

                image_row = images[start:start + 3]
                cols = st.columns(len(image_row))

                for col, image_path in zip(cols, image_row):

                    image_file = Path(image_path)

                    if not image_file.is_absolute():
                        image_file = ROOT / image_file

                    with col:

                        if image_file.exists():

                            st.image(
                                str(image_file),
                                use_container_width=True
                            )

                        else:

                            st.warning(
                                f"Image not found: {image_file.name}"
                            )

        else:

            st.warning(
                "No relevant photos were found. Please try another topic."
            )

            st.markdown(
                "[Wikimedia Commons](https://commons.wikimedia.org)"
            )

        # IMAGE CREDITS

        st.divider()
        st.subheader("📷 Image Sources & Credits")

        if credits:

            for index, credit in enumerate(credits, start=1):

                with st.expander(
                    f"Image {index} - Source details"
                ):

                    if isinstance(credit, dict):

                        st.write(
                            "**Image title:**",
                            credit.get("title", "Not available")
                        )

                        st.write(
                            "**Photographer / Author:**",
                            credit.get("author") or "Not specified"
                        )

                        st.write(
                            "**License:**",
                            credit.get("license") or "Not specified"
                        )

                        source_url = credit.get("source_url", "")

                        if source_url:

                            st.markdown(
                                f"[View Original Image]({source_url})"
                            )

                    else:

                        st.write(str(credit))

        else:

            st.info(
                "Image source information is not available."
            )

        # ---------------------------------------------
        # GENERATED VIDEO
        # ---------------------------------------------

        if item.get("video"):

            video_file = Path(item["video"])

            if not video_file.is_absolute():

                video_file = ROOT / video_file

            if video_file.exists() and video_file.stat().st_size > 1000:

                st.divider()

                st.markdown(
                    "### 🎬 Generated Step-by-Step Explainer Video"
                )

                video_bytes = video_file.read_bytes()

                st.video(video_bytes)

                st.download_button(
                    "Download Explainer MP4",
                    data=video_bytes,
                    file_name=video_file.name,
                    mime="video/mp4"
                )

            else:

                st.warning("Video file is missing or invalid.")

        else:

            st.info("Explainer video has not been generated.")

        # ---------------------------------------------
        # REVIEW AND SCHEDULE
        # ---------------------------------------------

        st.divider()

        st.subheader("2. Review and schedule")

        st.caption(
            "Review the caption before scheduling. Posts are not published "
            "until the scheduled time and publishing credentials are configured."
        )

        edited_caption = st.text_area(
            "Edit caption",
            value=content.get("caption", ""),
            height=110
        )

        hashtags = st.text_input(
            "Hashtags",
            value=" ".join(content.get("hashtags", []))
        )

        schedule_col1, schedule_col2 = st.columns(2)

        with schedule_col1:

            schedule_date = st.date_input(
                "Publish date",
                value=datetime.now().date()
            )

        with schedule_col2:

            schedule_time = st.time_input(
                "Publish time",
                value=(datetime.now() + timedelta(minutes=10)).time()
            )

        if st.button("Save as scheduled post", type="primary"):

            scheduled_dt = datetime.combine(
                schedule_date,
                schedule_time
            ).astimezone()

            if scheduled_dt <= datetime.now().astimezone():

                st.error("Choose a future date and time.")

            else:

                row = {
                    "id": item["id"],
                    "topic": item["topic"],
                    "title": content.get("title", ""),
                    "caption": edited_caption,
                    "hashtags": hashtags,
                    "content_json": json.dumps(
                        content,
                        ensure_ascii=False
                    ),
                    "image_paths": "|".join(
                        item.get("images", [])
                    ),
                    "audio_path": item.get("audio", ""),
                    "video_path": item.get("video", ""),
                    "platform": item["platform"],
                    "scheduled_at": scheduled_dt.isoformat(
                        timespec="seconds"
                    ),
                    "status": (
                        "Scheduled"
                        if item["platform"] != "Draft only"
                        else "Draft"
                    ),
                    "publish_result": "",
                    "created_at": datetime.now().isoformat(
                        timespec="seconds"
                    )
                }

                save_post(row)

                st.success(
                    "Saved. The background scheduler will attempt "
                    "publishing at the selected time."
                )

                st.rerun()

    else:

        st.info(
            "Generate content first to view photos, voice narration, "
            "video, and scheduling options."
        )


# =====================================================
# SCHEDULED POSTS PAGE
# =====================================================

with tab_posts:

    st.subheader("Your content calendar")

    posts = get_posts()

    if posts:

        df = pd.DataFrame(posts)

        show_cols = [
            "topic",
            "platform",
            "scheduled_at",
            "status",
            "publish_result"
        ]

        available_cols = [
            col for col in show_cols
            if col in df.columns
        ]

        st.dataframe(
            df[available_cols],
            width="stretch",
            hide_index=True
        )

        for post in posts:

            with st.expander(
                f"{post.get('title', 'Content')} — {post.get('status', '')}"
            ):

                st.write(post.get("topic", ""))

                st.write(post.get("caption", ""))

                st.caption(
                    f"Platform: {post.get('platform', '')} | "
                    f"Scheduled: {post.get('scheduled_at', '')}"
                )

                if post.get("video_path"):

                    post_video = Path(post["video_path"])

                    if not post_video.is_absolute():

                        post_video = ROOT / post_video

                    if post_video.exists():

                        st.video(post_video.read_bytes())

    else:

        st.info(
            "No posts yet. Generate content in the first tab."
        )


# =====================================================
# SETUP PAGE
# =====================================================

with tab_setup:

    st.subheader("Required setup")

    st.markdown("""
    1. Create a Gemini API key and add it as `GEMINI_API_KEY` in `.env`.

    2. For relevant photo search fallback, add a Pexels API key as
       `PEXELS_API_KEY`. AI image generation is attempted first.

    3. For Instagram, use an Instagram **professional** account connected
       to a Facebook Page. Configure a Meta app and obtain the required
       access token and account ID.

    4. For Facebook Page publishing, configure `META_PAGE_ID` and the
       required Meta permissions.

    5. Set `PUBLIC_MEDIA_BASE_URL` to an HTTPS location that serves files
       in `generated_media/`. Meta cannot fetch media from local file paths.

    6. Keep this app running for scheduled jobs. For dependable 24/7
       scheduling, deploy it on an always-on server and use persistent storage.
    """)

    st.warning(
        "Automatic publishing is subject to Meta app review, account "
        "eligibility, permissions, rate limits and public media hosting."
    )

    st.markdown("""
    **Official references:**

    - [Gemini API](https://ai.google.dev/gemini-api/docs)
    - [Instagram Content Publishing](https://developers.facebook.com/docs/instagram-platform/content-publishing)
    - [Pexels API](https://www.pexels.com/api/documentation/)
    """)

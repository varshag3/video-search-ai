import os
import time
import re
from dotenv import load_dotenv
import streamlit as st
from twelvelabs import TwelveLabs

load_dotenv()

st.set_page_config(page_title="Video Search AI", layout="wide")

# ---------- Reduce top gap + video size ----------
st.markdown("""
    <style>
        .block-container {
            padding-top: 1rem;
            padding-bottom: 1rem;
        }
        .stVideo {
            max-width: 360px;
        }
    </style>
""", unsafe_allow_html=True)

st.markdown("<h1 style='margin-bottom:0;'>Video Search AI</h1>", unsafe_allow_html=True)
st.write("Upload a video, summarize it, and ask questions about exact moments in the video.")

api_key = os.getenv("TWELVELABS_API_KEY")
if not api_key:
    st.error("TWELVELABS_API_KEY not found in .env")
    st.stop()

try:
    client = TwelveLabs(api_key=api_key)
    _ = client.indexes.list()
    st.success("TwelveLabs API connected successfully")
except Exception as e:
    st.error(f"API connection failed: {e}")
    st.stop()

INDEX_NAME = "hackathon-video-search-index"

# ---------- Session state ----------
defaults = {
    "uploaded_path": None,
    "last_uploaded_name": None,
    "index_id": None,
    "indexed_asset_id": None,
    "summary_text": "",
    "qa_result": "",
    "qa_start_time": None,
    "qa_end_time": None,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ---------- Helpers ----------
def get_or_create_index():
    for idx in client.indexes.list():
        idx_name = getattr(idx, "index_name", None) or getattr(idx, "name", None)
        if idx_name == INDEX_NAME:
            return idx.id

    created = client.indexes.create(
        index_name=INDEX_NAME,
        models=[
            {"model_name": "marengo3.0", "model_options": ["visual", "audio"]},
            {"model_name": "pegasus1.2", "model_options": ["visual", "audio"]},
        ],
    )
    return created.id


def save_uploaded_file(uploaded_file):
    os.makedirs("uploads", exist_ok=True)
    file_path = os.path.join("uploads", uploaded_file.name)
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return file_path


def ensure_indexed(uploaded_path):
    if st.session_state.indexed_asset_id:
        return st.session_state.indexed_asset_id

    index_id = get_or_create_index()
    st.session_state.index_id = index_id

    with st.spinner("Uploading video to TwelveLabs..."):
        with open(uploaded_path, "rb") as f:
            asset = client.assets.create(
                method="direct",
                file=f,
            )

    with st.spinner("Indexing uploaded video..."):
        indexed_asset = client.indexes.indexed_assets.create(
            index_id=index_id,
            asset_id=asset.id,
        )

        status_box = st.empty()

        while True:
            indexed_asset = client.indexes.indexed_assets.retrieve(
                index_id=index_id,
                indexed_asset_id=indexed_asset.id,
            )

            status_box.info(f"Index status: {indexed_asset.status}")

            if indexed_asset.status == "ready":
                break
            elif indexed_asset.status == "failed":
                raise RuntimeError("Indexing failed")

            time.sleep(5)

    st.session_state.indexed_asset_id = indexed_asset.id
    return indexed_asset.id


def parse_start_end(text):
    start_match = re.search(r"Start:\s*(\d+)", text, re.IGNORECASE)
    end_match = re.search(r"End:\s*(\d+)", text, re.IGNORECASE)

    start_time = int(start_match.group(1)) if start_match else None
    end_time = int(end_match.group(1)) if end_match else None

    return start_time, end_time


# ---------- UI ----------
uploaded_file = st.file_uploader(
    "Upload a video",
    type=["mp4", "mov", "avi", "mkv"]
)

if uploaded_file:
    if st.session_state.last_uploaded_name != uploaded_file.name:
        file_path = save_uploaded_file(uploaded_file)
        st.session_state.uploaded_path = file_path
        st.session_state.last_uploaded_name = uploaded_file.name
        st.session_state.indexed_asset_id = None
        st.session_state.summary_text = ""
        st.session_state.qa_result = ""
        st.session_state.qa_start_time = None
        st.session_state.qa_end_time = None

    left, right = st.columns([1, 2])

    with left:
        st.video(uploaded_file)
        st.caption(f"Uploaded: {uploaded_file.name}")

    with right:
        # ===== SUMMARY HEADER + BUTTON =====
        col1, col2 = st.columns([4, 1])
        with col1:
            st.subheader("Summary")
        with col2:
            summarize_clicked = st.button("Summarize", use_container_width=True)

        if summarize_clicked:
            try:
                indexed_asset_id = ensure_indexed(st.session_state.uploaded_path)

                with st.spinner("Generating summary with Pegasus..."):
                    result = client.analyze(
                        video_id=indexed_asset_id,
                        prompt="Give a short summary of this video and list the main events."
                    )

                st.session_state.summary_text = result.data
                st.success("Summary generated successfully")

            except Exception as e:
                st.error(f"Summary error: {e}")

        if st.session_state.summary_text:
            st.write(st.session_state.summary_text)
        else:
            st.info("Click 'Summarize' to generate a summary.")

        st.divider()

        # ===== ASK HEADER + BUTTON =====
        col3, col4 = st.columns([4, 1])
        with col3:
            st.subheader("Ask About Video")
        with col4:
            ask_clicked = st.button("Ask", use_container_width=True)

        query = st.text_input(
            "Ask a question",
            placeholder="When are shopping bags visible?"
        )

        if ask_clicked:
            if not query.strip():
                st.warning("Please enter a question.")
            else:
                try:
                    indexed_asset_id = ensure_indexed(st.session_state.uploaded_path)

                    with st.spinner("Understanding video and finding exact moment..."):
                        result = client.analyze(
                            video_id=indexed_asset_id,
                            prompt=f"""
Answer this question about the video:

{query}

Return in exactly this format:
Answer: <short explanation>
Start: <start time in seconds>
End: <end time in seconds>
"""
                        )

                    response = result.data
                    st.session_state.qa_result = response
                    st.session_state.qa_start_time, st.session_state.qa_end_time = parse_start_end(response)

                    st.success("Answer found ✅")

                except Exception as e:
                    st.error(f"Question answering error: {e}")

        if st.session_state.qa_result:
            st.write(st.session_state.qa_result)

            if st.session_state.qa_start_time is not None:
                st.markdown(f"### ▶ Play from {st.session_state.qa_start_time}s")
                st.video(uploaded_file, start_time=st.session_state.qa_start_time)

                if st.session_state.qa_end_time is not None:
                    st.caption(
                        f"Relevant moment: {st.session_state.qa_start_time}s to {st.session_state.qa_end_time}s"
                    )
        else:
            st.info("Ask a question like: 'When are shopping bags visible?'")

else:
    st.info("Upload a video to begin.")
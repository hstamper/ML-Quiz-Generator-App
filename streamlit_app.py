"""
🧠 AI Quiz Generator — Streamlit UI
Connects to n8n workflow webhooks for question generation and storage.
"""

import streamlit as st
import json
import requests
import random
from datetime import datetime

# ---------------------------------------------------------------------------
# ⚙️ CONFIGURATION — Update these to match your n8n webhook URLs
# ---------------------------------------------------------------------------
N8N_BASE_URL = "https://hilliard.app.n8n.cloud"  # Change to your n8n instance URL

# These match the webhook paths defined in the n8n workflow
QUESTIONS_ENDPOINT = f"{N8N_BASE_URL}/webhook/quiz-questions"
RESULTS_POST_ENDPOINT = f"{N8N_BASE_URL}/webhook/quiz-results"
RESULTS_GET_ENDPOINT = f"{N8N_BASE_URL}/webhook/quiz-results"

# Fallback to local file storage if n8n is not reachable
USE_LOCAL_FALLBACK = True
LOCAL_DATA_DIR = "data"

# ---------------------------------------------------------------------------
# Data Access Layer — tries n8n webhooks, falls back to local JSON
# ---------------------------------------------------------------------------

import os
os.makedirs(LOCAL_DATA_DIR, exist_ok=True)


def _local_load(filename, default=None):
    if default is None:
        default = []
    path = os.path.join(LOCAL_DATA_DIR, filename)
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return default


def _local_save(filename, data):
    path = os.path.join(LOCAL_DATA_DIR, filename)
    with open(path, "w") as f:
        json.dump(data, f, indent=2, default=str)


def fetch_questions(source=None, difficulty=None, limit=None):
    """Fetch questions from n8n webhook or local fallback."""
    try:
        params = {}
        if source:
            params["source"] = source
        if difficulty and difficulty != "All":
            params["difficulty"] = difficulty
        if limit:
            params["limit"] = str(limit)

        resp = requests.get(QUESTIONS_ENDPOINT, params=params, timeout=5)
        resp.raise_for_status()
        data = resp.json()
        return data.get("questions", []), data.get("sources", []), data.get("total", 0)
    except Exception:
        if USE_LOCAL_FALLBACK:
            questions = _local_load("questions.json", [])
            sources = sorted(set(q.get("source", "Unknown") for q in questions))

            filtered = questions
            if source:
                filtered = [q for q in filtered if q.get("source") == source]
            if difficulty and difficulty != "All":
                filtered = [q for q in filtered if q.get("difficulty") == difficulty]
            if limit:
                random.shuffle(filtered)
                filtered = filtered[: int(limit)]

            return filtered, sources, len(questions)
        return [], [], 0


def fetch_all_questions():
    """Fetch the full question bank."""
    questions, sources, total = fetch_questions()
    return questions, sources, total


def save_result(result):
    """Post test results to n8n webhook or save locally."""
    try:
        resp = requests.post(RESULTS_POST_ENDPOINT, json=result, timeout=5)
        resp.raise_for_status()
        return resp.json()
    except Exception:
        if USE_LOCAL_FALLBACK:
            results = _local_load("results.json", [])
            results.append(result)
            _local_save("results.json", results)
            return {"success": True}
        return {"success": False}


def fetch_results():
    """Fetch test results from n8n webhook or local fallback."""
    try:
        resp = requests.get(RESULTS_GET_ENDPOINT, timeout=5)
        resp.raise_for_status()
        data = resp.json()
        return data.get("results", [])
    except Exception:
        if USE_LOCAL_FALLBACK:
            return _local_load("results.json", [])
        return []


# ---------------------------------------------------------------------------
# UI Setup
# ---------------------------------------------------------------------------

def setup_page():
    st.set_page_config(
        page_title="AI Quiz Generator",
        page_icon="🧠",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&family=Space+Mono:wght@400;700&display=swap');

        .stApp { font-family: 'DM Sans', sans-serif; }

        .main-header {
            font-family: 'Space Mono', monospace;
            font-size: 2.5rem;
            font-weight: 700;
            background: linear-gradient(135deg, #0f172a 0%, #334155 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 0.25rem;
        }

        .sub-header {
            color: #64748b;
            font-size: 1.05rem;
            margin-bottom: 2rem;
        }

        .question-card {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 1.75rem;
            margin-bottom: 1.25rem;
            box-shadow: 0 1px 3px rgba(0,0,0,0.04);
            transition: border-color 0.2s;
        }
        .question-card:hover { border-color: #94a3b8; }

        .question-text {
            font-size: 1.1rem;
            font-weight: 600;
            color: #1e293b;
            margin-bottom: 1rem;
            line-height: 1.5;
        }

        .q-number {
            font-family: 'Space Mono', monospace;
            display: inline-block;
            background: #0f172a;
            color: #f8fafc;
            border-radius: 6px;
            padding: 2px 10px;
            font-size: 0.8rem;
            margin-right: 0.75rem;
        }

        .difficulty-badge {
            display: inline-block;
            padding: 2px 10px;
            border-radius: 20px;
            font-size: 0.75rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        .diff-easy { background: #dcfce7; color: #166534; }
        .diff-medium { background: #fef3c7; color: #92400e; }
        .diff-hard { background: #fce7f3; color: #9d174d; }

        .correct-answer {
            background: #f0fdf4;
            border: 1px solid #86efac;
            border-radius: 8px;
            padding: 0.75rem 1rem;
            margin-top: 0.5rem;
            color: #166534;
            font-weight: 500;
        }

        .wrong-answer {
            background: #fef2f2;
            border: 1px solid #fca5a5;
            border-radius: 8px;
            padding: 0.75rem 1rem;
            margin-top: 0.5rem;
            color: #991b1b;
            font-weight: 500;
        }

        .score-display {
            font-family: 'Space Mono', monospace;
            text-align: center;
            padding: 2rem;
            border-radius: 16px;
            margin: 1.5rem 0;
        }
        .score-excellent { background: linear-gradient(135deg, #ecfdf5, #d1fae5); border: 2px solid #6ee7b7; }
        .score-good { background: linear-gradient(135deg, #eff6ff, #dbeafe); border: 2px solid #93c5fd; }
        .score-needs-work { background: linear-gradient(135deg, #fefce8, #fef9c3); border: 2px solid #fde047; }
        .score-poor { background: linear-gradient(135deg, #fef2f2, #fee2e2); border: 2px solid #fca5a5; }
        .score-number { font-size: 3.5rem; font-weight: 700; color: #0f172a; }

        .stat-card {
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 12px;
            padding: 1.25rem;
            text-align: center;
        }
        .stat-value { font-family: 'Space Mono', monospace; font-size: 1.75rem; font-weight: 700; color: #0f172a; }
        .stat-label { font-size: 0.85rem; color: #64748b; margin-top: 0.25rem; }

        .source-tag {
            display: inline-block;
            background: #f1f5f9;
            color: #475569;
            padding: 2px 8px;
            border-radius: 4px;
            font-size: 0.75rem;
            font-family: 'Space Mono', monospace;
        }

        .n8n-status {
            padding: 0.5rem 1rem;
            border-radius: 8px;
            font-size: 0.85rem;
            margin-bottom: 1rem;
        }
        .n8n-connected { background: #dcfce7; color: #166534; }
        .n8n-disconnected { background: #fef3c7; color: #92400e; }
    </style>
    """, unsafe_allow_html=True)


def check_n8n_connection():
    """Check if n8n webhooks are reachable."""
    try:
        resp = requests.get(QUESTIONS_ENDPOINT, timeout=3)
        return resp.status_code == 200
    except Exception:
        return False


def render_sidebar():
    with st.sidebar:
        st.markdown("### ⚙️ Configuration")

        # n8n connection status
        connected = check_n8n_connection()
        if connected:
            st.markdown(
                '<div class="n8n-status n8n-connected">🟢 n8n connected</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div class="n8n-status n8n-disconnected">🟡 n8n offline — using local data</div>',
                unsafe_allow_html=True,
            )

        st.text_input(
            "n8n Webhook Base URL",
            value=N8N_BASE_URL,
            key="n8n_url",
            help="Base URL of your n8n instance",
        )

        st.divider()

        # Stats
        questions, sources, total = fetch_all_questions()
        results = fetch_results()

        st.markdown("### 📊 Question Bank")
        st.metric("Total Questions", total)
        st.metric("PDF Sources", len(sources))
        st.metric("Tests Taken", len(results))

    return connected


def page_status(connected: bool):
    st.markdown('<div class="main-header">🔗 Workflow Status</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sub-header">Your n8n workflow handles PDF processing and question generation automatically.</div>',
        unsafe_allow_html=True,
    )

    # Workflow overview
    st.markdown("### How It Works")

    col1, col2, col3, col4 = st.columns(4)
    steps = [
        ("1️⃣", "Google Drive Trigger", "Watches your folder for new PDFs every minute"),
        ("2️⃣", "Extract & Send to Claude", "PDF text extracted and sent to Claude API"),
        ("3️⃣", "Generate MCQs", "Claude creates multiple-choice questions with explanations"),
        ("4️⃣", "Save & Serve", "Questions saved and served via webhook to this UI"),
    ]
    for col, (icon, title, desc) in zip([col1, col2, col3, col4], steps):
        with col:
            st.markdown(f"""
            <div class="stat-card">
                <div style="font-size: 2rem;">{icon}</div>
                <div class="stat-value" style="font-size: 1rem; margin: 0.5rem 0;">{title}</div>
                <div class="stat-label">{desc}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Connection details
    st.markdown("### 🌐 Webhook Endpoints")

    endpoints = {
        "Get Questions": f"{N8N_BASE_URL}/webhook/quiz-questions",
        "Save Results": f"{N8N_BASE_URL}/webhook/quiz-results (POST)",
        "Get Results": f"{N8N_BASE_URL}/webhook/quiz-results (GET)",
    }

    for name, url in endpoints.items():
        st.code(f"{name}: {url}", language="text")

    st.markdown("### 📋 Setup Checklist")

    st.markdown("""
    1. **Import the workflow** — Go to n8n → Import from File → select `n8n_workflow.json`
    2. **Configure Google Drive credentials** — Click the Google Drive Trigger node → add your OAuth2 credentials
    3. **Set the folder ID** — Edit the trigger node and paste your Google Drive folder ID
    4. **Add Anthropic API key** — Create an HTTP Header Auth credential with Name=`x-api-key` and Value=your API key
    5. **Activate the workflow** — Toggle the workflow to Active
    6. **Update this UI** — Set the n8n URL in the sidebar to match your n8n instance
    """)

    # Test connection
    if st.button("🔄 Test Connection", type="primary"):
        with st.spinner("Testing n8n webhooks..."):
            if check_n8n_connection():
                st.success("Connected to n8n successfully!")
                questions, sources, total = fetch_all_questions()
                st.info(f"Found {total} questions from {len(sources)} sources")
            else:
                st.warning(
                    "Cannot reach n8n webhooks. Make sure your n8n instance is running "
                    "and the workflow is activated. Using local fallback data."
                )


def page_take_test():
    st.markdown('<div class="main-header">🧠 Take a Test</div>', unsafe_allow_html=True)

    questions, sources, total = fetch_all_questions()

    if not questions:
        st.info(
            "No questions yet! Add PDFs to your Google Drive folder and the n8n workflow "
            "will automatically generate questions."
        )
        return

    # Test config
    col1, col2, col3 = st.columns(3)
    with col1:
        selected_sources = st.multiselect("Filter by source", sources, default=sources, key="test_sources")
    with col2:
        selected_difficulty = st.selectbox("Difficulty", ["All", "easy", "medium", "hard"])
    with col3:
        max_questions = st.number_input(
            "Number of questions", min_value=1, max_value=len(questions), value=min(10, len(questions))
        )

    # Filter
    filtered = [q for q in questions if q.get("source", "Unknown") in selected_sources]
    if selected_difficulty != "All":
        filtered = [q for q in filtered if q.get("difficulty") == selected_difficulty]

    if not filtered:
        st.warning("No questions match your filters.")
        return

    # Build test set (stable within session until config changes)
    config_key = f"{selected_sources}_{selected_difficulty}_{max_questions}"
    if st.session_state.get("test_config") != config_key:
        st.session_state.test_questions = random.sample(filtered, min(max_questions, len(filtered)))
        st.session_state.test_config = config_key
        st.session_state.test_submitted = False

    test_qs = st.session_state.test_questions
    st.markdown(f"**{len(test_qs)} questions** selected")
    st.divider()

    # Render questions
    with st.form("quiz_form"):
            answers = {}
            for i, q in enumerate(test_qs):
                diff = q.get("difficulty", "medium")
                st.markdown(f"""
                <div class="question-card">
                    <div style="margin-bottom: 0.75rem;">
                        <span class="q-number">Q{i+1}</span>
                        <span class="difficulty-badge diff-{diff}">{diff}</span>
                        <span class="source-tag">{q.get('source', 'Unknown')}</span>
                    </div>
                    <div class="question-text">{q['question']}</div>
                </div>
                """, unsafe_allow_html=True)

                answers[i] = st.radio(
                    f"Answer for Q{i+1}",
                    q["options"],
                    key=f"q_{q.get('id', i)}_{i}",
                    label_visibility="collapsed",
                )

            submitted = st.form_submit_button("📝 Submit Test", type="primary", use_container_width=True)

            if submitted:
                score = 0
                details = []

                for i, q in enumerate(test_qs):
                    selected_idx = q["options"].index(answers[i])
                    correct = selected_idx == q["correct_answer"]
                    if correct:
                        score += 1
                    details.append({
                        "question": q["question"],
                        "selected": answers[i],
                        "correct_option": q["options"][q["correct_answer"]],
                        "is_correct": correct,
                        "explanation": q.get("explanation", ""),
                    })

                pct = round(score / len(test_qs) * 100)

                result = {
                    "date": datetime.now().isoformat(),
                    "score": score,
                    "total": len(test_qs),
                    "percentage": pct,
                    "details": details,
                    "sources": list(set(q.get("source") for q in test_qs)),
                }
                save_result(result)

                if pct >= 90:
                    sc, emoji, msg = "score-excellent", "🏆", "Excellent!"
                elif pct >= 70:
                    sc, emoji, msg = "score-good", "👏", "Good job!"
                elif pct >= 50:
                    sc, emoji, msg = "score-needs-work", "📚", "Keep studying!"
                else:
                    sc, emoji, msg = "score-poor", "💪", "Don't give up!"

                st.markdown(f"""
                <div class="score-display {sc}">
                    <div class="score-number">{score}/{len(test_qs)}</div>
                    <div style="font-size: 1.5rem; margin: 0.5rem 0;">{emoji} {msg}</div>
                    <div style="color: #64748b;">You scored {pct}%</div>
                </div>
                """, unsafe_allow_html=True)

                st.markdown("### Review Answers")
                for i, d in enumerate(details):
                    if d["is_correct"]:
                        st.markdown(f"""
                        <div class="correct-answer">
                            ✅ <strong>Q{i+1}:</strong> Correct! — {d['correct_option']}<br>
                            <small>{d['explanation']}</small>
                        </div>
                        """, unsafe_allow_html=True)
                    else:
                        st.markdown(f"""
                        <div class="wrong-answer">
                            ❌ <strong>Q{i+1}:</strong> You chose: {d['selected']}<br>
                            ✅ Correct: {d['correct_option']}<br>
                            <small>{d['explanation']}</small>
                        </div>
                        """, unsafe_allow_html=True)


def page_results():
    st.markdown('<div class="main-header">📊 Results Dashboard</div>', unsafe_allow_html=True)

    results = fetch_results()
    if not results:
        st.info("No test results yet. Take a test first!")
        return

    total_tests = len(results)
    avg_score = sum(r.get("percentage", 0) for r in results) / total_tests
    best_score = max(r.get("percentage", 0) for r in results)
    total_qs = sum(r.get("total", 0) for r in results)

    cols = st.columns(4)
    for col, (label, value) in zip(cols, [
        ("Tests Taken", str(total_tests)),
        ("Average Score", f"{avg_score:.0f}%"),
        ("Best Score", f"{best_score:.0f}%"),
        ("Questions Answered", str(total_qs)),
    ]):
        with col:
            st.markdown(f"""
            <div class="stat-card">
                <div class="stat-value">{value}</div>
                <div class="stat-label">{label}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Trend chart
    if len(results) > 1:
        import pandas as pd

        chart_data = pd.DataFrame([
            {"Test": f"Test {i+1}", "Score (%)": r.get("percentage", 0)}
            for i, r in enumerate(results)
        ])
        st.markdown("### 📈 Score Trend")
        st.line_chart(chart_data.set_index("Test")["Score (%)"])

    # Recent tests
    st.markdown("### 🕐 Recent Tests")
    for r in reversed(results[-10:]):
        dt = datetime.fromisoformat(r["date"]).strftime("%b %d, %Y at %H:%M")
        sources_str = ", ".join(r.get("sources", ["Unknown"]))
        pct = r.get("percentage", 0)

        with st.expander(f"**{dt}** — {r['score']}/{r['total']} ({pct}%) — *{sources_str}*"):
            st.progress(pct / 100)
            for j, d in enumerate(r.get("details", [])):
                icon = "✅" if d["is_correct"] else "❌"
                st.markdown(f"{icon} **Q{j+1}:** {d['question']}")
                if not d["is_correct"]:
                    st.caption(f"Your answer: {d['selected']} → Correct: {d['correct_option']}")


def page_question_bank():
    st.markdown('<div class="main-header">📚 Question Bank</div>', unsafe_allow_html=True)

    questions, sources, total = fetch_all_questions()
    if not questions:
        st.info("No questions in the bank yet.")
        return

    selected = st.multiselect("Filter by source", sources, default=sources)
    filtered = [q for q in questions if q.get("source", "Unknown") in selected]

    st.markdown(f"**{len(filtered)} questions** shown")
    st.divider()

    for i, q in enumerate(filtered):
        diff = q.get("difficulty", "medium")
        with st.expander(f"**{q['question']}**"):
            st.markdown(f"""
            <span class="difficulty-badge diff-{diff}">{diff}</span>
            <span class="source-tag">{q.get('source', 'Unknown')}</span>
            """, unsafe_allow_html=True)

            for j, opt in enumerate(q["options"]):
                if j == q["correct_answer"]:
                    st.markdown(f"✅ **{opt}**")
                else:
                    st.markdown(f"⬜ {opt}")

            st.caption(f"💡 {q.get('explanation', '')}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    setup_page()
    connected = render_sidebar()

    tab1, tab2, tab3, tab4 = st.tabs([
        "🔗 Workflow Status",
        "🧠 Take a Test",
        "📊 Results",
        "📚 Question Bank",
    ])

    with tab1:
        page_status(connected)
    with tab2:
        page_take_test()
    with tab3:
        page_results()
    with tab4:
        page_question_bank()


if __name__ == "__main__":
    main()

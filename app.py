import streamlit as st
import json
from dotenv import load_dotenv
import os

from levels import LEVELS, SCENARIOS
from examiner import grade_prompt
from runner import run_student_prompt

load_dotenv()


st.set_page_config(
    page_title="Prompt Doctor",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>

.stApp{
    background: linear-gradient(135deg,#eef4ff,#f7fbff,#ffffff);
}

.main{
    padding-top:15px;
}

.block-container{
    padding-top:2rem;
}

h1{
    color:#0F172A;
    font-weight:800;
}

h2,h3{
    color:#1E3A8A;
}

div[data-testid="stSidebar"]{
    background:#0F172A;
}

div[data-testid="stSidebar"] *{
    color:white;
}

.stButton>button{
    width:100%;
    background:#2563EB;
    color:white;
    border-radius:12px;
    border:none;
    font-size:17px;
    font-weight:bold;
    padding:12px;
}

.stButton>button:hover{
    background:#1D4ED8;
}
        
st.caption(
    f"Revisions this level: {st.session_state.revision_count}"
)

textarea{
    border-radius:12px !important;
}

div[data-testid="stMetric"]{
    background:white;
    padding:12px;
    border-radius:12px;
    box-shadow:0px 3px 10px rgba(0,0,0,.08);
}
        

</style>
""", unsafe_allow_html=True)
# Initialize session state
if "level" not in st.session_state:
    st.session_state.level = 1
if "domain" not in st.session_state:
    st.session_state.domain = list(SCENARIOS.keys())[0]
if "scenario" not in st.session_state:
    st.session_state.scenario = None
if "submitted_prompt" not in st.session_state:
    st.session_state.submitted_prompt = ""
if "verdict" not in st.session_state:
    st.session_state.verdict = None
if "live_output" not in st.session_state:
    st.session_state.live_output = ""
if "cleared_levels" not in st.session_state:
    st.session_state.cleared_levels = set()
if "revision_count" not in st.session_state:
    st.session_state.revision_count = 0
if "all_scenarios" not in st.session_state:
    st.session_state.all_scenarios = {}
if "used_scenarios" not in st.session_state:
    st.session_state.used_scenarios = set()

def pick_new_scenario(domain, level):
    """Pick a random unseen scenario for this domain+level combo."""
    key = (domain, level)
    if key not in st.session_state.all_scenarios:
        st.session_state.all_scenarios[key] = {
            "pool": list(SCENARIOS.get(domain, {}).get(f"level_{level}", [])),
            "index": 0
        }
    pool = st.session_state.all_scenarios[key]["pool"]
    idx = st.session_state.all_scenarios[key]["index"]
    if not pool:
        # Fallback to default levels.py format
        return get_default_scenario(domain, level)
    scenario = pool[idx % len(pool)]
    st.session_state.all_scenarios[key]["index"] = idx + 1
    return scenario

def get_default_scenario(domain, level):
    """Return scenario from levels.py LEVELS format."""
    level_data = LEVELS.get(level, {})
    return {
        "task": level_data.get("task", ""),
        "sample_input": level_data.get("sample_input", ""),
        "sample_output": level_data.get("sample_output", ""),
        "principles": level_data.get("principles", {})
    }

def get_current_scenario():
    domain = st.session_state.domain
    level = st.session_state.level
    key = (domain, level)
    if st.session_state.scenario is None or key != getattr(st.session_state, "_last_key", None):
        st.session_state.scenario = pick_new_scenario(domain, level)
        st.session_state._last_key = key
        st.session_state.verdict = None
        st.session_state.live_output = ""
        st.session_state.submitted_prompt = ""
        st.session_state.revision_count = 0
    return st.session_state.scenario

def on_domain_change():
    st.session_state.scenario = None
    st.session_state.verdict = None
    st.session_state.live_output = ""
    st.session_state.submitted_prompt = ""
    st.session_state.revision_count = 0

def on_submit():
    prompt = st.session_state.prompt_input.strip()
    if not prompt:
        st.error("Please write a prompt before submitting.")
        return
    domain = st.session_state.domain
    level = st.session_state.level
    scenario = st.session_state.scenario

    st.session_state.submitted_prompt = prompt
    st.session_state.revision_count += 1

    # Run the student's prompt on the sample input
    live_output = run_student_prompt(prompt, scenario["sample_input"])
    st.session_state.live_output = live_output

    # Grade with the examiner
    level_data = LEVELS.get(level, {})
    principles = scenario.get("principles", level_data.get("principles", {}))
    verdict = grade_prompt(level, prompt, domain, live_output, principles, scenario)
    st.session_state.verdict = verdict

    # Check pass
    if verdict and verdict.get("verdict") == "pass":
        st.session_state.cleared_levels.add(level)
        if level < 5:
            st.session_state.level = level + 1
            st.session_state.scenario = None

# ----------------------------------------------------
# HEADER
# ----------------------------------------------------

st.markdown("""
<h1 style='text-align:center;'>🚀 PromptForge AI</h1>
<p style='text-align:center;font-size:18px;color:gray;'>
Practice • Improve • Master Prompt Engineering
</p>
""", unsafe_allow_html=True)

st.divider()

level = st.session_state.level

m1,m2,m3=st.columns(3)

m1.metric(
    "🏆 Current Level",
    level
)

m2.metric(
    "✅ Cleared",
    f"{len(st.session_state.cleared_levels)}/5"
)

m3.metric(
    "✍ Revisions",
    st.session_state.revision_count
)

st.progress(len(st.session_state.cleared_levels)/5)

st.write("")

left,right=st.columns([1.2,1],gap="large")

# ----------------------------------------------------
# LEFT PANEL
# ----------------------------------------------------

with left:

    st.markdown("## 📝 Prompt Workspace")

    domains=list(SCENARIOS.keys())

    selected_domain=st.selectbox(
        "🌍 Select Domain",
        domains,
        index=domains.index(st.session_state.domain),
        key="domain_selector",
        on_change=on_domain_change
    )

    if selected_domain!=st.session_state.domain:
        st.session_state.domain=selected_domain
        on_domain_change()

    scenario=get_current_scenario()
    level_data=LEVELS.get(level,{})

    st.info(f"### 🎯 Level {level}: {level_data.get('name','')}")

    st.markdown("### 📌 Task")

    st.success(
        scenario.get(
            "task",
            level_data.get("task","")
        )
    )

    with st.expander("📄 Sample Input",expanded=True):

        st.code(
            scenario.get(
                "sample_input",
                level_data.get(
                    "sample_input",
                    ""
                )
            ),
            language="text"
        )

    sample_output=scenario.get(
        "sample_output",
        level_data.get(
            "sample_output",
            ""
        )
    )

    if sample_output:

        st.markdown("### 🎯 Expected Output")

        st.success(sample_output)

    st.markdown("### ✍ Write Your Prompt")

    st.text_area(
        "",
        key="prompt_input",
        height=260,
        placeholder="Write an effective prompt here..."
    )

    st.write("")

    if st.button("🚀 Evaluate Prompt"):

        on_submit()

# ----------------------------------------------------
# RIGHT PANEL
# ----------------------------------------------------

with right:

    st.markdown("## 🤖 AI Examiner")

    if st.session_state.verdict is None:

        st.info(
            "Submit your prompt to receive AI evaluation."
        )

    else:

        verdict=st.session_state.verdict

        if verdict.get("verdict")=="pass":

            st.success("🎉 Congratulations! You passed this level.")

        else:

            st.error("⚠ Needs Improvement")

        st.markdown("### ✔ Principle Analysis")

        for p in verdict.get("principles",[]):

            if p.get("pass"):

                st.success(
                    f"✅ {p.get('name')}"
                )

            else:

                with st.container(border=True):

                    st.markdown(
                        f"### ❌ {p.get('name')}"
                    )

                    st.write(
                        "**Weakness**"
                    )

                    st.warning(
                        p.get("weakness","")
                    )

                    st.write(
                        "**Suggestion**"
                    )

                    st.info(
                        p.get("question","")
                    )

        st.divider()

        st.markdown("### 💬 Model Output")

        if st.session_state.live_output:

            st.chat_message("assistant").write(
                st.session_state.live_output
            )

        else:

            st.caption("No output generated.")

        with st.expander("📄 View Raw JSON"):

            st.json(verdict)

# ----------------------------------------------------
# SIDEBAR
# ----------------------------------------------------

with st.sidebar:

    st.markdown("# 🚀 PromptForge")

    st.caption("AI Prompt Training Platform")

    st.divider()

    st.markdown("### 📊 Progress")

    st.progress(
        len(st.session_state.cleared_levels)/5
    )

    st.metric(
        "Current Level",
        level
    )

    st.metric(
        "Completed",
        len(st.session_state.cleared_levels)
    )

    st.metric(
        "Revisions",
        st.session_state.revision_count
    )

    st.divider()

    st.markdown("### 📖 Instructions")

    st.write("""
✔ Choose a domain

✔ Read the task carefully

✔ Write an effective prompt

✔ Submit for evaluation

✔ Improve based on feedback

✔ Unlock higher levels
""")

    st.divider()

    st.info(
        "💡 Tip: Better prompts lead to better AI responses."
    )
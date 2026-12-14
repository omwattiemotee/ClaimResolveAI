
import streamlit as st
import pandas as pd
import json
from pathlib import Path
import tempfile
import shutil
import time
import threading

from agent.ai_agent import run_agent
from agent.tools import (
    configure_workspace,
    get_claims_file,
    get_audit_file,
    investigate_claim,
    record_approval,
    correct_claim
)

# ==================================================
# 1. APPLICATION CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="ClaimResolve AI",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

BASE_DIR = Path(__file__).resolve().parent
if "demo_workspace" not in st.session_state:
    workspace = tempfile.TemporaryDirectory(prefix="claimresolve_")
    configure_workspace(workspace.name)
    shutil.copy2(BASE_DIR / "data" / "claims_backup.csv", get_claims_file())
    st.session_state.demo_workspace = workspace

configure_workspace(st.session_state.demo_workspace.name)
CLAIMS_FILE = get_claims_file()
AUDIT_FILE = get_audit_file()

if "ai_requests" not in st.session_state:
    st.session_state.ai_requests = 0

@st.cache_resource
def shared_rate_limit():
    return {"lock": threading.Lock(), "requests": []}


def protected_run_agent(request):
    limiter = shared_rate_limit()
    with limiter["lock"]:
        now = time.monotonic()
        limiter["requests"][:] = [
            t for t in limiter["requests"] if now - t < 3600
        ]
        if st.session_state.ai_requests >= 3 or len(limiter["requests"]) >= 30:
            return ("AI usage limit reached. You can still explore "
                    "the approval queue and audit history.")
        limiter["requests"].append(now)
        st.session_state.ai_requests += 1
    return run_agent(request)


# ==================================================
# 2. PROFESSIONAL STYLING
# ==================================================

st.markdown("""
<style>

.stApp {
    background-color: #F3F6FA;
    color: #142C44;
}

[data-testid="stSidebar"] {
    background-color: #10253D;
}

[data-testid="stSidebar"] * {
    color: #FFFFFF;
}

[data-testid="stSidebar"] hr {
    border-color: #38516A;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label {
    padding: 8px;
}

[data-testid="stMetric"] {
    background-color: #FFFFFF;
    border: 1px solid #E0E7EF;
    border-radius: 12px;
    padding: 20px;
    box-shadow: 0 2px 6px rgba(0,0,0,0.03);
}

[data-testid="stMetricLabel"] {
    color: #52677D;
}

[data-testid="stMetricValue"] {
    color: #142C44;
}

.stButton > button[kind="primary"] {
    background-color: #176A86;
    color: white;
    border: none;
    border-radius: 8px;
}

.stButton > button[kind="primary"]:hover {
    background-color: #12546B;
    color: white;
}

.stButton > button:disabled {
    opacity: 0.45;
}

[data-testid="stDataFrame"] {
    border-radius: 10px;
}

h1, h2, h3 {
    color: #142C44;
}

.hero {
    background: linear-gradient(110deg, #10253D, #176A86);
    padding: 30px;
    border-radius: 14px;
    margin-bottom: 25px;
    color: white;
}

.hero h1 {
    color: white;
    margin: 0;
    font-size: 32px;
}

.hero p {
    color: #D5E8F1;
    margin-top: 10px;
    margin-bottom: 0;
}

.status-bar {
    display: flex;
    height: 18px;
    border-radius: 10px;
    overflow: hidden;
    background: #E0E7EF;
    margin: 15px 0;
}

</style>
""", unsafe_allow_html=True)

# ==================================================
# 3. SESSION STATE
# ==================================================

defaults = {
    "ai_result": None,
    "review": None,
    "review_version": 0,
    "notification": None
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

# ==================================================
# 4. LOAD CLAIMS
# ==================================================

claims = pd.read_csv(CLAIMS_FILE)

rejected = claims[
    claims["claim_status"] == "Rejected"
]

accepted = claims[
    claims["claim_status"] == "Accepted"
]

corrected = claims[
    claims["claim_status"] == "Corrected"
]

eligible = rejected[
    rejected["rejection_reason"]
    .fillna("")
    .str.strip()
    .str.lower()
    == "incorrect service code"
]

total_claims = len(claims)

rejected_value = rejected["billed_amount"].sum()
corrected_value = corrected["billed_amount"].sum()
total_value = claims["billed_amount"].sum()

# ==================================================
# 5. HELPER FUNCTIONS
# ==================================================

def page_header(title, description):

    st.markdown(
        f"""
        <div class="hero">
            <h1>{title}</h1>
            <p>{description}</p>
        </div>
        """,
        unsafe_allow_html=True
    )


def status_color(value):

    colors = {
        "Accepted": (
            "background-color: #DCFCE7; "
            "color: #166534;"
        ),
        "Rejected": (
            "background-color: #FEE2E2; "
            "color: #991B1B;"
        ),
        "Corrected": (
            "background-color: #DBEAFE; "
            "color: #1E40AF;"
        )
    }

    return colors.get(value, "")


def show_claims(data):

    display = data.copy()

    display = display.rename(columns={
        "claim_id": "Claim ID",
        "patient_id": "Patient ID",
        "payer": "Payer",
        "service_date": "Service Date",
        "service_description": "Service",
        "service_code": "Service Code",
        "units": "Units",
        "billed_amount": "Billed Amount",
        "claim_status": "Status",
        "rejection_reason": "Rejection Reason"
    })

    display["Rejection Reason"] = (
        display["Rejection Reason"].fillna("—")
    )

    styled = display.style.map(
        status_color,
        subset=["Status"]
    ).format({
        "Billed Amount": "${:,.2f}"
    })

    st.dataframe(
        styled,
        width="stretch",
        hide_index=True
    )


def reset_review():

    st.session_state.review = None
    st.session_state.review_version += 1


# ==================================================
# 6. SIDEBAR NAVIGATION
# ==================================================

with st.sidebar:

    st.title("ClaimResolve AI")

    st.caption("Intelligent Claims Resolution")

    st.divider()

    st.markdown("**WORKSPACE**")

    page = st.radio(
        "Navigation",
        [
            "Overview",
            "AI Investigation",
            "Approval Queue",
            "Audit History"
        ],
        label_visibility="collapsed",
        on_change=reset_review
    )

    st.divider()

    st.markdown("**SYSTEM INFORMATION**")

    st.caption("Environment: Demonstration")
    st.caption("Data: Synthetic healthcare records")
    st.caption("AI Provider: OpenAI")
    st.caption("Human authorization: Required")

    st.divider()

    st.caption("ClaimResolve AI | Version 1.0")

    st.caption(f"AI investigations remaining: {3 - st.session_state.ai_requests} / 3")
    if st.button("Reset Demonstration", type="primary"):
        shutil.copy2(BASE_DIR / "data" / "claims_backup.csv", CLAIMS_FILE)
        AUDIT_FILE.unlink(missing_ok=True)
        st.session_state.ai_result = None
        st.session_state.notification = None
        reset_review()
        st.rerun()


# ==================================================
# 7. NOTIFICATIONS
# ==================================================

if st.session_state.notification:

    notification = st.session_state.notification

    if notification["type"] == "success":
        st.success(notification["message"])

    else:
        st.info(notification["message"])

    st.session_state.notification = None


# ==================================================
# 8. OVERVIEW DASHBOARD
# ==================================================

if page == "Overview":

    page_header(
        "Claims Overview",
        "Monitor billing exceptions and claim resolution."
    )

    st.caption(
        "Demonstration environment — synthetic data only."
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Claims", total_claims)
    col2.metric("Accepted Claims", len(accepted))
    col3.metric("Rejected Claims", len(rejected))
    col4.metric("Corrected Claims", len(corrected))

    st.markdown("### Financial Overview")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Billed Amount",
        f"${total_value:,.2f}"
    )

    col2.metric(
        "Outstanding Rejected Value",
        f"${rejected_value:,.2f}"
    )

    col3.metric(
        "Corrected Claim Value",
        f"${corrected_value:,.2f}"
    )

    st.caption(
        "Amounts represent billed claim values, "
        "not actual payments or recovered revenue."
    )

    st.markdown("### Claim Status Distribution")

    if total_claims:

        accepted_pct = len(accepted) / total_claims * 100
        rejected_pct = len(rejected) / total_claims * 100
        corrected_pct = len(corrected) / total_claims * 100

        st.markdown(
            f"""
            <div class="status-bar">
                <div style="
                    width:{accepted_pct}%;
                    background:#16836A;">
                </div>
                <div style="
                    width:{rejected_pct}%;
                    background:#C54D45;">
                </div>
                <div style="
                    width:{corrected_pct}%;
                    background:#2278BB;">
                </div>
            </div>
            """,
            unsafe_allow_html=True
        )

        col1, col2, col3 = st.columns(3)

        col1.write(
            f"🟢 Accepted: {accepted_pct:.0f}%"
        )

        col2.write(
            f"🔴 Rejected: {rejected_pct:.0f}%"
        )

        col3.write(
            f"🔵 Corrected: {corrected_pct:.0f}%"
        )

    st.divider()

    st.markdown("### Claims Requiring Attention")

    if rejected.empty:

        st.success("No rejected claims remaining.")

    else:

        show_claims(rejected)

    st.markdown("### All Claims")

    show_claims(claims)


# ==================================================
# 9. AI INVESTIGATION
# ==================================================

elif page == "AI Investigation":

    page_header(
        "AI Investigation",
        "Investigate billing exceptions using AI and payer rules."
    )

    col1, col2 = st.columns(2)

    col1.metric(
        "Eligible Rejected Claims",
        len(eligible)
    )

    col2.metric(
        "Eligible Claim Value",
        f"${eligible['billed_amount'].sum():,.2f}"
    )

    st.markdown("### Investigation Workflow")

    st.markdown(
        "**Retrieve claims → Review payer rules → "
        "Validate service codes → Recommend correction**"
    )

    st.info(
        "The AI agent has read-only investigation tools. "
        "It cannot authorize or execute claim corrections."
    )

    if st.button(
        "Run AI Investigation",
        type="primary",
        disabled=eligible.empty or st.session_state.ai_requests >= 3
    ):

        with st.spinner(
            "AI agent is investigating rejected claims..."
        ):

            st.session_state.ai_result = protected_run_agent(
                "Investigate all rejected claims with "
                "incorrect service codes. Retrieve supporting "
                "evidence from simulated payer rules. "
                "For each claim, provide the claim ID, "
                "rejection reason, submitted service code, "
                "expected service code, supporting evidence, "
                "recommended correction, and approval requirement. "
                "Use clear Markdown headings and tables where "
                "appropriate. Do not modify any claims."
            )

    if st.session_state.ai_result:

        st.divider()

        st.markdown("### Investigation Report")

        st.markdown(st.session_state.ai_result)

        st.download_button(
            "Download Investigation Report",
            data=st.session_state.ai_result,
            file_name="investigation_report.md",
            mime="text/markdown"
        )

    elif eligible.empty:

        st.success("No eligible claims to investigate.")

    else:

        st.caption(
            "Run an investigation to generate recommendations."
        )


# ==================================================
# 10. HUMAN APPROVAL QUEUE
# ==================================================

elif page == "Approval Queue":

    page_header(
        "Human Approval Queue",
        "Review and authorize recommended claim corrections."
    )

    st.warning(
        "Human authorization is required before "
        "any claim correction can be executed."
    )

    if eligible.empty:

        st.success("No eligible claims awaiting correction.")

    else:

        show_claims(eligible)

        selected_claim = st.selectbox(
            "Select a claim for review",
            eligible["claim_id"].tolist(),
            on_change=reset_review
        )

        if st.button(
            "Review Claim",
            type="primary"
        ):

            reset_review()

            st.session_state.review = investigate_claim(
                selected_claim
            )

        review = st.session_state.review

        if review and "error" in review:

            st.error(review["error"])

        elif (
            review
            and review.get("claim_id") == selected_claim
        ):

            claim = eligible[
                eligible["claim_id"] == selected_claim
            ].iloc[0]

            st.divider()

            st.markdown("### Claim Details")

            col1, col2, col3 = st.columns(3)

            col1.metric("Claim ID", selected_claim)
            col2.metric("Payer", claim["payer"])
            col3.metric(
                "Billed Amount",
                f"${claim['billed_amount']:,.2f}"
            )

            st.write(
                "**Service:**",
                claim["service_description"]
            )

            st.write(
                "**Rejection Reason:**",
                claim["rejection_reason"]
            )

            st.markdown("### Service Code Validation")

            col1, col2 = st.columns(2)

            col1.metric(
                "Submitted Service Code",
                review["submitted_code"]
            )

            col2.metric(
                "Recommended Service Code",
                review["correct_code"]
            )

            if review["is_valid"]:

                st.info("No service-code correction is required.")

            else:

                st.error("Service-code mismatch detected.")

                st.markdown("### Authorization Decision")

                confirmed = st.checkbox(
                    "I have reviewed and verified "
                    "the recommended correction.",
                    key=(
                        f"confirm_{selected_claim}_"
                        f"{st.session_state.review_version}"
                    )
                )

                approve_col, reject_col = st.columns(2)

                with approve_col:

                    if st.button(
                        "Approve Correction",
                        type="primary",
                        disabled=not confirmed
                    ):

                        latest = investigate_claim(
                            selected_claim
                        )

                        if latest != review:

                            reset_review()

                            st.error(
                                "Claim information has changed. "
                                "Please review the claim again."
                            )

                        else:

                            approved = record_approval(
                                selected_claim,
                                True
                            )

                            result = correct_claim(
                                selected_claim,
                                approved
                            )

                            if "error" in result:

                                st.error(result["error"])
                                reset_review()

                            else:

                                reset_review()

                                st.session_state.ai_result = None

                                st.session_state.notification = {
                                    "type": "success",
                                    "message": (
                                        f"Claim {selected_claim} "
                                        "was successfully corrected."
                                    )
                                }

                                st.rerun()

                with reject_col:

                    if st.button("Reject Correction"):

                        record_approval(
                            selected_claim,
                            False
                        )

                        reset_review()

                        st.session_state.notification = {
                            "type": "info",
                            "message": (
                                f"Correction for {selected_claim} "
                                "was declined. "
                                "The claim remains unchanged."
                            )
                        }

                        st.rerun()


# ==================================================
# 11. AUDIT HISTORY
# ==================================================

elif page == "Audit History":

    page_header(
        "Audit History",
        "Monitor investigations, decisions and system activity."
    )

    if AUDIT_FILE.exists():

        audit_records = []

        with open(AUDIT_FILE, "r") as file:

            for line in file:

                if line.strip():

                    audit_records.append(
                        json.loads(line)
                    )

        if audit_records:

            audit_df = pd.json_normalize(audit_records)

            audit_df = audit_df.iloc[::-1].copy()

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Total Audit Events",
                len(audit_df)
            )

            col2.metric(
                "Approval Events",
                int((
                    audit_df["action"]
                    == "CORRECTION_APPROVED"
                ).sum())
            )

            col3.metric(
                "Correction Events",
                int((
                    audit_df["action"]
                    == "CLAIM_CORRECTED"
                ).sum())
            )

            st.caption(
                "Audit counts reflect activity in your current demonstration session."
            )

            st.markdown("### Filter Audit Events")

            selected_action = st.selectbox(
                "Event Type",
                ["All Events"] + sorted(
                    audit_df["action"]
                    .dropna()
                    .unique()
                    .tolist()
                )
            )

            filtered = audit_df.copy()

            if selected_action != "All Events":

                filtered = filtered[
                    filtered["action"] == selected_action
                ]

            filtered["timestamp"] = pd.to_datetime(
                filtered["timestamp"],
                utc=True,
                errors="coerce"
            ).dt.strftime("%Y-%m-%d %H:%M:%S UTC")

            filtered = filtered.rename(columns={
                "timestamp": "Timestamp",
                "action": "Event",
                "details.claim_id": "Claim ID",
                "details.submitted_code": "Submitted Code",
                "details.correct_code": "Expected Code",
                "details.message": "Message",
                "details.is_valid": "Code Valid"
            })

            preferred_columns = [
                "Timestamp",
                "Event",
                "Claim ID",
                "Submitted Code",
                "Expected Code",
                "Message"
            ]

            available_columns = [
                column
                for column in preferred_columns
                if column in filtered.columns
            ]

            st.markdown("### Activity Log")

            st.dataframe(
                filtered[available_columns],
                width="stretch",
                hide_index=True
            )

            with st.expander("View Complete Audit Details"):

                st.dataframe(
                    filtered,
                    width="stretch",
                    hide_index=True
                )

            st.download_button(
                "Download Complete Audit Log",
                data=AUDIT_FILE.read_bytes(),
                file_name="audit_log.jsonl",
                mime="application/jsonl"
            )

        else:

            st.info("No audit events available.")

    else:

        st.info("No audit log available.")


# ==================================================
# 12. FOOTER
# ==================================================

st.divider()

st.caption(
    "ClaimResolve AI © 2026 | "
    "Human-in-the-Loop Healthcare Claims Resolution | "
    "Portfolio Demonstration"
)

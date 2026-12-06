import os
import re
import time
from dotenv import load_dotenv
from fpdf import FPDF
from google import genai
from pypdf import PdfReader
import razorpay
import streamlit as st

load_dotenv()
st.set_page_config(
    page_title="TalentPulse AI", page_icon="⚡", layout="wide"
)


def get_secret(k):
  return os.getenv(k) or (st.secrets.get(k, "") if hasattr(st, "secrets") else "")


RAZORPAY_ID = get_secret("RAZORPAY_KEY_ID")
RAZORPAY_SECRET = get_secret("RAZORPAY_KEY_SECRET")
rzp_client = (
    razorpay.Client(auth=(RAZORPAY_ID, RAZORPAY_SECRET))
    if (RAZORPAY_ID and RAZORPAY_SECRET)
    else None
)
api_key = get_secret("GEMINI_API_KEY")
client = genai.Client(api_key=api_key) if api_key else None


def make_pdf(title, content):
  pdf = FPDF()
  pdf.add_page()
  pdf.set_font("Arial", "B", 15)
  pdf.cell(
      0,
      10,
      title.encode("latin-1", "replace").decode("latin-1"),
      ln=True,
      align="C",
  )
  pdf.ln(5)
  pdf.set_font("Arial", size=11)
  clean = (
      re.sub(r"[#*`]", "", content).encode("latin-1", "replace").decode("latin-1")
  )
  pdf.multi_cell(0, 7, txt=clean)
  return pdf.output(dest="S").encode("latin-1")


def ask_ai(prompt):
  models = ["gemini-3.8-flash","gemini-3.5-flash-lite","gemini-3.1-flash-lite","gemini-3.5-flash","gemini-3-flash-preview","gemini-2.5-pro"]
  last_err = None
  for m in models:
    try:
      return client.models.generate_content(model=m, contents=prompt).text
    except Exception as e:
      last_err = e
      time.sleep(0.5)
  raise last_err


st.markdown(
    """<style>
.stApp { background: radial-gradient(circle at top right, #172554 0%, #090d16 50%, #05080f 100%); color: #f8fafc; }
.hero { background: linear-gradient(135deg, #1e293b, #312e81, #0f172a); padding: 1.8rem; border-radius: 16px; border: 1px solid #3b82f6; margin-bottom: 1.5rem; }
.title { font-size: 2.2rem; font-weight: 800; margin: 0; color: #93c5fd; }
.sec { font-size: 1.1rem; font-weight: 700; color: #fff; background: rgba(59,130,246,0.2); border-left: 4px solid #3b82f6; padding: 8px 12px; border-radius: 6px; margin-bottom: 10px; }
.box { background: rgba(15,23,42,0.9); border: 1px solid #334155; border-radius: 12px; padding: 1.5rem; color: #f1f5f9; line-height: 1.7; }
.pay { background: rgba(6,78,59,0.45); border: 2px solid #34d399; border-radius: 14px; padding: 1.5rem; text-align: center; margin-top: 1.5rem; }
div.stButton > button[kind="primary"] { background: linear-gradient(90deg, #2563eb, #10b981) !important; color: white !important; border: none !important; font-weight: 700 !important; }
</style>""",
    unsafe_allow_html=True,
)

with st.sidebar:
  st.markdown("### ⚡ AI System Control")
  st.success(
      "🟢 AI Engine Connected" if api_key else "🔴 Gemini API Key Missing"
  )
  st.success(
      "💳 Payment Gateway Ready" if rzp_client else "⚠️ Razorpay Keys Missing"
  )
  st.caption("Supports: IT/Tech • Corporate HR • Govt Exams")

st.markdown(
    '<div class="hero"><h1 class="title">TalentPulse AI</h1><p'
    ' style="color:#cbd5e1; margin:4px 0 0 0;">Smart Resume ATS Analyzer &'
    " Personalized Interview Coach</p></div>",
    unsafe_allow_html=True,
)

t1, t2 = st.tabs(["📄 Smart Resume Analyzer", "🎙️ Live AI Mock Interview"])

with t1:
  c1, c2 = st.columns(2, gap="large")
  with c1:
    st.markdown(
        '<div class="sec">📂 1. Candidate Resume / Bio-Data</div>',
        unsafe_allow_html=True,
    )
    mode = st.radio(
        "Input:", ["Upload PDF", "Paste Text"], horizontal=True, key="r_mode"
    )
    res_txt = ""
    if mode == "Upload PDF":
      pdf = st.file_uploader("Upload Resume (PDF)", type=["pdf"])
      if pdf:
        res_txt = "\n".join([
            p.extract_text()
            for p in PdfReader(pdf).pages
            if p.extract_text()
        ]).strip()
        st.success(f"Extracted {len(res_txt.split())} words.")
    else:
      res_txt = st.text_area("Paste Resume Text:", height=200)

  with c2:
    st.markdown(
        '<div class="sec">🎯 2. Target Exam / Job Role</div>',
        unsafe_allow_html=True,
    )
    track = st.selectbox(
        "Category:",
        [
            "Technical / IT Role",
            "Non-Technical / HR Role",
            "Govt Exam (UPSC / Banking / SSC)",
        ],
    )
    if "jd_val" not in st.session_state:
      st.session_state.jd_val = ""
    if st.button("📋 Load Sample JD"):
      st.session_state.jd_val = (
          "Web Developer / Python Engineer: HTML, CSS, JavaScript, Python,"
          " SQL, Git, REST APIs."
      )
    jd_txt = st.text_area(
        "Job Description or Exam Name:",
        key="jd_val",
        height=145,
        placeholder="e.g. Web Development or IBPS PO...",
    )

  if st.button(
      "🚀 Run ATS Resume Analysis", type="primary", use_container_width=True
  ):
    if not client or not res_txt.strip() or not jd_txt.strip():
      st.warning("Resume aur Job Description dono bharein.")
    else:
      st.session_state.unlocked = False
      st.session_state.pop("pay_url", None)
      with st.spinner("⏳ ATS Score aur Missing Skills check ho rahi hain..."):
        try:
          p1 = f"""Analyze this resume strictly against the Target Role/Exam ({track}: {jd_txt}).
Resume: {res_txt}
Give clean Markdown with ONLY these 3 sections:
### 1. ATS & Profile Match Rating
**Score: XX%**
(1-line justification)
### 2. Matching Skills & Strengths
(List 3-4 skills/points present in the resume that match the role)
### 3. Critical Missing Skills & Keywords
(List specific technical tools, keywords, or sections missing from the resume compared to the job description)"""

          p2 = f"""For {track} ({jd_txt}), based on this Resume: {res_txt}
### Part A: Step-by-Step Resume Fix & Action Plan
(4 exact improvements to boost ATS score above 85%)
### Part B: 20 Personalized Resume-Based Interview Questions & Ideal Model Answers
(Generate 20 deep interview questions directly from the candidate's resume projects, skills, and gaps, with **Interviewer Intent** and **Ideal Model Answer** for each)"""

          st.session_state.f_rep = ask_ai(p1)
          st.session_state.p_rep = ask_ai(p2)
        except Exception as e:
          st.error(f"Error: {e}")

  if st.session_state.get("f_rep"):
    st.markdown("---")
    m = re.search(r"Score:\s*(\d+)%", st.session_state.f_rep)
    if m:
      st.metric("ATS & Profile Match Score", f"{m.group(1)}%")
      st.progress(int(m.group(1)) / 100.0)
    st.markdown(
        f'<div class="box">{st.session_state.f_rep}</div>',
        unsafe_allow_html=True,
    )

    if not st.session_state.get("unlocked"):
      st.markdown(
          '<div class="pay"><h2 style="color:#fff; margin:0;">🔒 Unlock'
          " Resume Fix Action Plan + 20 Resume-Based Interview Q&A PDF</h2><h2"
          ' style="color:#34d399;">₹49 Only (UPI / GPay / Paytm / PhonePe /'
          " Cards)</h2></div>",
          unsafe_allow_html=True,
      )
      if st.button(
          "💳 Pay ₹49 & Unlock Full PDF Guide",
          type="primary",
          use_container_width=True,
      ):
        if rzp_client:
          try:
            pay = rzp_client.payment_link.create({
                "amount": 4900,
                "currency": "INR",
                "description": "TalentPulse AI Pro Report",
            })
            st.session_state["pay_id"] = pay["id"]
            st.session_state["pay_url"] = pay["short_url"]
          except Exception as e:
            st.error(f"Razorpay Error: {e}")
        else:
          st.error("Razorpay keys missing.")

      if st.session_state.get("pay_url"):
        st.markdown(
            "### 👉 [Click Here to Pay ₹49"
            f" Now]({st.session_state['pay_url']})"
        )
        if st.button(
            "✅ Maine ₹49 Payment Kar Di Hai (Verify & Unlock)",
            use_container_width=True,
        ):
          if (
              rzp_client.payment_link.fetch(st.session_state["pay_id"])[
                  "status"
              ]
              == "paid"
          ):
            st.session_state.unlocked = True
            st.rerun()
          else:
            st.warning("Payment abhi complete nahi hui hai.")

    if st.session_state.get("unlocked"):
      st.success("🎉 Unlocked! Complete Action Plan & 20 Interview Q&A:")
      st.markdown(
          f'<div class="box">{st.session_state.p_rep}</div>',
          unsafe_allow_html=True,
      )
      pdf_data = make_pdf(
          "TalentPulse AI - Complete Career & Interview Guide",
          st.session_state.f_rep + "\n\n" + st.session_state.p_rep,
      )
      st.download_button(
          "📥 Download Complete PDF Guide",
          data=pdf_data,
          file_name="TalentPulse_Guide.pdf",
          mime="application/pdf",
          type="primary",
          use_container_width=True,
      )

with t2:
  st.markdown(
      '<div class="sec">🎙️ Live AI Mock Interview</div>',
      unsafe_allow_html=True,
  )
  col_a, col_b = st.columns(2)
  with col_a:
    role = st.text_input("Target Role / Exam:", value="Web Developer")
  with col_b:
    cat = st.selectbox(
        "Interview Track:",
        ["Technical & Coding", "Non-Technical / HR", "Govt Exam Board"],
    )
  if st.button("🎲 Generate Interview Question", type="primary"):
    if client:
      with st.spinner("Generating question..."):
        st.session_state.mq = ask_ai(
            f"Ask 1 realistic interview question for {role} ({cat}). Return"
            " ONLY the question."
        ).strip()
  if st.session_state.get("mq"):
    st.info(f"**Question:** {st.session_state.mq}")
    ans = st.text_area("Your Answer:", height=140)
    if st.button("📝 Evaluate My Answer", type="primary") and ans.strip():
      with st.spinner("Evaluating..."):
        fb = ask_ai(
            f"Evaluate answer for {role} ({cat}). Q: {st.session_state.mq}\nA:"
            f" {ans}\nGive Score out of 10, Strengths, Gaps, and Ideal Answer."
        )
        st.markdown(f'<div class="box">{fb}</div>', unsafe_allow_html=True)

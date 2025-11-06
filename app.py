import streamlit as st
import google.generativeai as genai
import os
from dotenv import load_dotenv
from PyPDF2 import PdfReader
from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import time

# =========================
# 🌍 ENV + MODEL SETUP
# =========================
load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel("gemini-2.5-flash")

# =========================
# ⚙️ SAFE GENERATION
# =========================
def safe_generate(prompt, temperature=0.4, max_output_tokens=800):
    """Generate Gemini output safely, avoiding .text crash."""
    try:
        response = model.generate_content(
            prompt,
            generation_config={
                "temperature": temperature,
                "max_output_tokens": max_output_tokens
            }
        )

        time.sleep(0.2)
        text = ""
        if hasattr(response, "candidates") and response.candidates:
            cand = response.candidates[0]
            if hasattr(cand, "content") and hasattr(cand.content, "parts"):
                for part in cand.content.parts:
                    if hasattr(part, "text") and part.text:
                        text += part.text
        return text.strip() if text.strip() else None

    except Exception as e:
        return f"❌ Gemini error: {str(e)}"


# =========================
# 📚 FILE READER
# =========================
def read_file(uploaded_file):
    if uploaded_file is None:
        return ""
    if uploaded_file.type == "application/pdf":
        reader = PdfReader(uploaded_file)
        return "".join(page.extract_text() or "" for page in reader.pages)
    elif uploaded_file.type == "text/plain":
        return uploaded_file.read().decode("utf-8")
    return ""


# =========================
# 🧾 CREATE PDF
# =========================
def create_pdf(summary_text, rewritten_text, tone):
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, height - 50, f"AI Email Summary & Rewritten Email ({tone} Tone)")

    c.setFont("Helvetica-Bold", 13)
    c.drawString(50, height - 90, "Summary:")
    text_obj = c.beginText(50, height - 110)
    text_obj.setFont("Helvetica", 11)
    text_obj.textLines(summary_text)
    c.drawText(text_obj)

    c.setFont("Helvetica-Bold", 13)
    c.drawString(50, height - 350, f"Rewritten Email ({tone} Tone):")
    text_obj = c.beginText(50, height - 370)
    text_obj.setFont("Helvetica", 11)
    text_obj.textLines(rewritten_text)
    c.drawText(text_obj)

    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer


# =========================
# 🎨 STREAMLIT APP
# =========================
st.set_page_config(page_title="AI Email Summarizer & Rewriter Pro", page_icon="📧")

# Theme Toggle
theme = st.sidebar.radio("🌗 Choose Theme", ["Light Mode", "Dark Mode"])
if theme == "Dark Mode":
    st.markdown(
        """
        <style>
        body { background-color: #0e1117; color: white; }
        .stTextArea textarea { background-color: #262730; color: white; }
        </style>
        """,
        unsafe_allow_html=True
    )

# Header
st.title("📧 AI Email Summarizer & Rewriter Pro")
st.caption("🚀 Powered by Gemini 2.5 Flash + Streamlit")

# File Upload or Paste
uploaded_file = st.file_uploader("📤 Upload Email File (.txt or .pdf)", type=["txt", "pdf"])
email_text = read_file(uploaded_file) if uploaded_file else ""

if not uploaded_file:
    email_text = st.text_area(
        "✉️ Or paste your email content below:",
        height=250,
        placeholder="Paste your email conversation here..."
    )

# Tone Selection
tone = st.selectbox("🗣️ Choose Rewriting Tone:", ["Professional", "Friendly", "Concise", "Polite", "Formal"])

# Button
if st.button("⚡ Generate Summary + Rewrite"):
    if not email_text.strip():
        st.warning("⚠️ Please upload or paste an email first.")
    else:
        with st.spinner("✨ Processing your email..."):
            # 1️⃣ Summarization prompt
            summary_prompt = (
                "Summarize the following email thread in 3-5 sentences. "
                "Focus on the main purpose, sender, and next actions.\n\n"
                f"{email_text}"
            )
            summary = safe_generate(summary_prompt)
            if not summary:
                summary = "⚠️ Could not generate summary (blocked or empty). Try simplifying the input."

            # 2️⃣ Rewrite prompt
            rewrite_prompt = (
                f"Rewrite the following email thread in a {tone} tone. "
                "Preserve key details but make it clear, polite, and concise.\n\n"
                f"{email_text}"
            )
            rewritten = safe_generate(rewrite_prompt)
            if not rewritten:
                rewritten = "⚠️ Could not generate rewritten version (possibly filtered). Try a different tone."

        # --- Output ---
        st.subheader("🧾 Summary")
        st.write(summary)
        st.subheader(f"✍️ Rewritten Email ({tone} Tone)")
        st.write(rewritten)

        # --- PDF Download ---
        pdf_buffer = create_pdf(summary, rewritten, tone)
        st.download_button(
            label="📥 Download as PDF",
            data=pdf_buffer,
            file_name="email_summary_rewrite.pdf",
            mime="application/pdf",
        )

# Footer
st.markdown("---")
st.caption("💼 Built by [Your Name] | ⚙️ Powered by Gemini 2.5 Flash + Streamlit")


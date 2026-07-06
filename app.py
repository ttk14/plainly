"""
Immigration Document Explainer (web app)
-----------------------------------------
Paste the text of a U.S. immigration notice or letter and get a plain-language
explanation, the key dates, the next steps and a glossary of confusing terms.

This tool does not give legal advice. It helps people understand documents.
Built with Claude.

Run:  streamlit run app.py
"""

import os
import streamlit as st
import anthropic

from explainer import explain  # shared logic lives in explainer.py


def get_client():
    """Read the API key from the environment or Streamlit secrets."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        try:
            key = st.secrets["ANTHROPIC_API_KEY"]
        except Exception:
            key = None
    if not key:
        return None
    return anthropic.Anthropic(api_key=key)


st.set_page_config(page_title="Plainly", page_icon="\U0001F4C4")
st.title("Plainly")
st.caption("Paste a notice or letter. Get a plain-language explanation, key dates and next steps.")

st.info(
    "Plainly is not a law firm and does not provide legal advice or legal services. "
    "It is an educational tool to help you understand a document in plain language. "
    "It is not affiliated with USCIS or any government agency. For advice about your "
    "case, consult a licensed immigration attorney or a DOJ-accredited representative.",
    icon="ℹ️",
)

languages = ["English", "Spanish", "French", "Amharic", "Arabic", "Mandarin"]
target_language = st.selectbox("Explain in this language", languages)

document_text = st.text_area(
    "Paste the document text here",
    height=260,
    placeholder="Paste the text of your immigration notice or letter...",
)

col_ack, col_btn = st.columns([4, 1])
with col_ack:
    agreed = st.checkbox("I understand this is not legal advice")
with col_btn:
    explain_clicked = st.button(
        "Explain", type="primary", disabled=not agreed, use_container_width=True
    )

if explain_clicked:
    client = get_client()
    if client is None:
        st.error(
            "No API key found. Set ANTHROPIC_API_KEY in your environment "
            "or in Streamlit secrets."
        )
    elif not document_text.strip():
        st.warning("Paste a document first.")
    else:
        with st.spinner("Reading the document..."):
            try:
                result = explain(client, document_text, target_language)
            except Exception as e:
                st.error(f"Something went wrong: {e}")
                result = None

        if result:
            st.subheader("Summary")
            st.write(result.get("summary", ""))

            st.subheader("Key dates and deadlines")
            deadlines = result.get("deadlines", [])
            if deadlines:
                for d in deadlines:
                    st.write("- " + d)
            else:
                st.write("No clear dates found.")

            st.subheader("What to do next")
            for step in result.get("next_steps", []):
                st.write("- " + step)

            st.subheader("Glossary")
            for item in result.get("glossary", []):
                st.markdown(f"**{item.get('term', '')}**: {item.get('definition', '')}")

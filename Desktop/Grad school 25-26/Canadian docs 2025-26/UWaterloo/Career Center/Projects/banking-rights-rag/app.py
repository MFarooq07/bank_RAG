"""The web page. Run with: streamlit run app.py"""
import os

import streamlit as st

from answer import ask, cited
from search import KeywordSearch, MeaningSearch, add_linked, find, load_chunks

st.set_page_config(page_title="Know your banking rights", page_icon="🏦")


@st.cache_resource
def get_searcher():
    chunks = load_chunks()
    try:
        return MeaningSearch(chunks), True
    except Exception as error:  # the model could not be downloaded
        print("Meaning search is off:", error)
        return KeywordSearch(chunks), False


def get_key():
    try:
        return st.secrets["GEMINI_API_KEY"]
    except (KeyError, FileNotFoundError):
        return os.environ.get("GEMINI_API_KEY")


searcher, by_meaning = get_searcher()
st.title("Know your banking rights")
st.write("Ask about fees, cards, accounts or complaints at a federally regulated Canadian bank. "
         "Answers come from the Bank Act and its consumer protection regulations.")
question = st.text_input("Your question", placeholder="How much can my bank charge me for a bounced payment?")

if question:
    sources = add_linked(find(question, searcher), searcher.chunks)
    key, good = get_key(), []
    if not sources:
        st.info("I could not find anything about this. Try different words.")
    elif key:
        from google import genai
        try:
            with st.spinner("Reading the rules..."):
                reply = ask(question, sources, genai.Client(api_key=key))
            st.write(reply.replace("$", r"\$"))
            good, bad = cited(reply, sources)
            if bad:
                st.warning(f"Do not trust this answer: it cites sources that do not exist ({bad}).")
        except Exception as error:
            print("Answer failed:", error)
            st.error("The language model is unavailable right now. The rules I found are below.")
    else:
        st.info("No Gemini key is set, so here are the matching rules without a written answer.")
    for n, s in enumerate(sources, 1):
        with st.expander(f"[{n}] {s['id']}: {s['title']}", expanded=n in good):
            st.text(s["text"])
            st.markdown(f"[Read it on the Justice Laws website]({s['url']})")

if not by_meaning:
    st.caption("Running with keyword search only.")
st.caption(f"Text current to {max(c['as_of'] for c in searcher.chunks)} at the latest. Unofficial copy, "
           "for information only, not legal advice. Contains information licensed under the "
           "Open Government Licence - Canada.")

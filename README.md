# Know your banking rights

Ask a plain question about a Canadian bank ("How much can my bank charge me for a bounced payment?")
and get a short answer that points to the exact section of the law.

## How it works

RAG stands for "retrieval-augmented generation": **look it up first, then write the answer**.
A language model on its own answers from memory and can be out of date or make things up.
Here it is only shown a few relevant pieces of law and told to answer from those.

1. **Split** (`build_chunks.py`). The law is cut into 245 short pieces ("chunks"), each keeping its section number and web link. The pieces follow section boundaries, so a rule stays with its number.
2. **Search** (`search.py`). Finds the 5 pieces most likely to hold the answer, by meaning. A small model turns each text into numbers (an "embedding"), so that similar meanings end up close together: "stolen" can match "unauthorized use". Keyword search (BM25), which only matches shared words, is kept as a backup and for comparison.
   A last step adds linked regulations, because the Act often says "the prescribed amount" while a regulation holds the actual number.
3. **Answer** (`answer.py`). The question and those pieces go to a language model (Gemini), which must cite its sources. The code flags any citation that matches no source.
4. **Measure** (`evaluate.py`). 24 everyday questions with a known right section, to count how often the search finds it.

## Run it

    pip install -r requirements.txt
    streamlit run app.py

Without a key it shows the matching rules only. For written answers, create a free key in
[Google AI Studio](https://aistudio.google.com/apikey) and save it in `.streamlit/secrets.toml`:

    GEMINI_API_KEY = "your-key"

Never commit that file (`.gitignore` already skips it). On the free tier Google may use what is typed
to improve its products, so do not enter personal details.

Other commands: `python evaluate.py` (search score) and `pytest` (tests; needs `requirements-dev.txt`).

## Results

| Search | Right section in top 1 | top 3 | top 5 |
|---|---|---|---|
| Keyword | 7 of 24 | 12 of 24 | 12 of 24 |
| **Meaning (used in the app)** | **16 of 24** | **18 of 24** | **20 of 24** |
| Both merged | 11 of 24 | 17 of 24 | 18 of 24 |

Keyword search misses questions phrased differently from the law: it ranks the right rule for
"bounced payment" 21st, because the law says "non-sufficient funds". Meaning search ranks it 1st.
Merging the two did worse than meaning alone, because the weak keyword ranking pulled good results down.

Still missed in the top 5: being pushed to buy insurance with a mortgage, a fee that was never in the
contract, being signed up without agreeing, and cancelling card balance insurance.

## Limits

- Covers the Bank Act's consumer sections (627.01 to 627.998) and sections 1 to 98 of the Financial
  Consumer Protection Framework Regulations. Not covered: the regulations' schedules, provincial law,
  provincial credit unions, or a bank's own terms.
- The 24 questions were written with the law in view, so real users' questions may be harder. The same
  questions were used to pick the search method, so its score may be a little flattering.
- The score measures the search only, not whether the written answers are correct.

Law text: [justicecanada/laws-lois-xml](https://github.com/justicecanada/laws-lois-xml), current to
October 19, 2026 (Act) and March 17, 2026 (regulations). Contains information licensed under the
Open Government Licence - Canada. Unofficial copy; not legal advice.

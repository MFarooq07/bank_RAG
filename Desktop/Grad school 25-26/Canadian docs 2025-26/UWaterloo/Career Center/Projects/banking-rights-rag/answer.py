"""Step 3: hand the found law to a language model and ask for an answer with sources."""
import re

MODEL = "gemini-3.5-flash-lite"  # has a free tier; any other chat model would do

RULES = """You explain Canadian federal banking rules to ordinary customers.
Use only the numbered sources given with the question.
After each claim, cite its source like [1].
Quote amounts and deadlines exactly, and mention conditions or exceptions that matter.
If the sources do not answer the question, reply only: I could not find this in the rules I have.
Write at most 120 words of plain English. This is information, not legal advice."""


def build_prompt(question, sources):
    parts = [f"[{n}] {s['id']} - {s['title']}\n{s['text']}" for n, s in enumerate(sources, 1)]
    return "Sources:\n\n" + "\n\n".join(parts) + f"\n\nQuestion: {question}"


def cited(answer, sources):
    """Split the citations into real ones and numbers that match no source."""
    numbers = sorted({int(n) for group in re.findall(r"\[([\d,\s]+)\]", answer)
                      for n in re.findall(r"\d+", group)})
    good = [n for n in numbers if 1 <= n <= len(sources)]
    return good, [n for n in numbers if n not in good]


def ask(question, sources, client):
    from google.genai import types
    reply = client.models.generate_content(
        model=MODEL, contents=build_prompt(question, sources),
        config=types.GenerateContentConfig(system_instruction=RULES))
    return reply.text or "The model returned no answer. Please try again."

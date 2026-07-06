# Plainly

Plainly turns a U.S. immigration notice into plain language. Paste the text of a
notice or letter and get a clear summary, the key dates and deadlines, the next
steps and a glossary of confusing terms, in the language you choose. Built with
Claude.

> Plainly is not a law firm and does not provide legal advice or legal services. It
> is an educational tool to help you understand a document in plain language. It is
> not affiliated with USCIS or any government agency. For advice about your case,
> consult a licensed immigration attorney or a DOJ-accredited representative.

## What it does

- Reads the text of an immigration notice
- Returns a plain-language summary
- Pulls out the key dates and deadlines
- Lists the next steps the document calls for
- Defines confusing terms in a glossary
- Explains the notice in one of several languages

## The problem

Immigration notices are dense, full of jargon and easy to misread. People miss
deadlines or misunderstand what a letter is asking for, and the consequences are
serious: a missed appointment, an abandoned application. Non-native English speakers
face the steepest barrier. Plainly makes a single notice understandable in seconds.

## How it works

The app is a Streamlit web app that sends the pasted text to Claude with a system
prompt that forces four things: explain only what the document says, invent nothing,
be accurate about dates, and use plain words. Claude returns structured JSON, which
the app renders into sections.

| File | Responsibility |
|------|----------------|
| `app.py` | The Streamlit interface: language selector, text box, the acknowledgment gate and the rendered result. |
| `explainer.py` | Shared core: the model choice, the system prompt and the call to Claude. Imported by both the app and the evaluator, so the two never drift. |
| `evaluate.py` | The evaluation harness. Runs each sample through the explainer, then uses Claude as a judge to score coverage and flag unfaithful claims. |
| `samples.json` | Five fictional notices with expected key points. Used only by the evaluator, never by the app. |

## The evaluation

Accuracy matters here, because a wrong deadline could hurt someone. The evaluator
started as simple keyword matching, then moved to LLM-as-judge: for each notice, a
grader model checks whether the output covers each expected key point (covered,
partial or missing) and flags any claim the original document does not support (a
faithfulness check).

The prompt was tuned against the eval across three runs:

| Run | Change | Coverage | Unsupported claims |
|-----|--------|----------|--------------------|
| 1 | Baseline prompt, LLM-judge grader | 100% | 15 invented details |
| 2 | Strict prompt: add nothing beyond the document | 92% | 0 real (2 real dates dropped) |
| 3 | Strict prompt plus a completeness rule; grader ignores the one sanctioned attorney line | 100% | 0 |

Run 1 was helpful but unfaithful: the model added examples, dimensions and
procedures the notices never stated. Run 2 fixed faithfulness but over-corrected and
dropped two real dates, a precision-versus-recall tradeoff. Run 3 recovered the
dropped facts while keeping fabrications at zero. Final result: 100% key-point
coverage with zero unsupported claims across five notice types.

Run it yourself:

```
python3 evaluate.py
```

## Run it locally

1. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
2. Add your Anthropic API key. Copy the example secrets file and paste your key:
   ```
   cp .streamlit/secrets.toml.example .streamlit/secrets.toml
   ```
   Then edit `.streamlit/secrets.toml` so the line reads
   `ANTHROPIC_API_KEY = "your-key"`.
3. Start the app:
   ```
   streamlit run app.py
   ```

## Deploy

Push this repo to GitHub, then deploy free on Streamlit Community Cloud
(share.streamlit.io). Point it at `app.py` and add `ANTHROPIC_API_KEY` in the app's
Secrets settings.

## Privacy

The app stores nothing. Pasted text is sent to the model for a single request and is
not saved. The sample notices in this repo are fictional.

## Limitations

- Reads pasted text only. It does not yet read a photo or a PDF, so a user must type
  or copy the text.
- Evaluated on five fictional notice types. Other notice types are likely handled
  well but are not yet measured.
- Depends on the model and prompt. An unusual document could still be misread, so
  always verify dates against the original.
- It explains documents. It does not give legal advice.

## What I would do differently

- Expand the eval set to fifteen or more notice types, including denials, NOIDs,
  interview notices and immigration-court letters, so the coverage number speaks for
  a wider range.
- Add PDF and image upload with OCR, so a user does not have to type the text.
- Add a per-date confidence flag and surface it when the model is unsure.
- Run the eval automatically on every prompt change, to catch regressions like the
  one in run 2 before they ship.
- Extend the eval to grade the non-English outputs, which are currently unmeasured.

## Built with Claude

I scoped and directed this project and built it in collaboration with Claude. Claude
helped scaffold the app, design the system prompt and build the LLM-judge evaluator.
The prompt was then iterated against the eval results above, which is where the real
engineering happened: reading what the measure said and tuning the tradeoff.

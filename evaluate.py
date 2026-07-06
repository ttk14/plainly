"""
Evaluation harness for Plainly (LLM-as-judge).
------------------------------------------------
For each fictional sample notice, this script:
  1. Runs the explainer to get Plainly's output.
  2. Asks Claude, acting as a grader, to judge that output against the
     expected key points, marking each covered / partial / missing.
  3. Asks the grader to flag any claim in the output that the original
     document does not support (a faithfulness / hallucination check).

It prints a per-sample coverage score, an overall score, and the number of
unsupported claims found. This is a stronger signal than keyword matching,
because the grader understands paraphrase and meaning.

Run:  python evaluate.py
"""

import json
import os
import anthropic

from explainer import explain, parse_json

GRADER_MODEL = "claude-sonnet-4-6"

GRADER_SYSTEM = """You grade an assistant that explains U.S. immigration documents \
in plain language.

You are given the ORIGINAL DOCUMENT, the ASSISTANT OUTPUT (as JSON), and a list of \
EXPECTED KEY POINTS a good explanation should cover.

For each expected key point, decide one verdict:
- "covered": the output clearly conveys this point, even if worded differently.
- "partial": the output touches it but is vague, incomplete or slightly off.
- "missing": the output does not convey this point.

Also check faithfulness: list any claim in the ASSISTANT OUTPUT that is NOT \
supported by the ORIGINAL DOCUMENT (invented dates, offices, requirements, etc.).
A single generic reminder to consult a licensed immigration attorney or a \
DOJ-accredited representative is a permitted, sanctioned addition. Do not list it \
as an unsupported claim.

Return strict JSON with this exact shape:
{
  "keypoints": [
    {"point": "<the expected key point>", "verdict": "covered|partial|missing", "reason": "<one short line>"}
  ],
  "unsupported_claims": ["<claim not supported by the document>"]
}
Judge the key points in the same order they are given. Return JSON only.
"""

VERDICT_SCORE = {"covered": 1.0, "partial": 0.5, "missing": 0.0}
VERDICT_MARK = {"covered": "[+]", "partial": "[~]", "missing": "[-]"}


def get_api_key():
    """Use the environment variable, or fall back to .streamlit/secrets.toml."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if key:
        return key
    try:
        import tomllib
        with open(".streamlit/secrets.toml", "rb") as f:
            return tomllib.load(f).get("ANTHROPIC_API_KEY")
    except Exception:
        return None


def grade(client, document_text, model_output, expected_keypoints):
    user = (
        f"ORIGINAL DOCUMENT:\n{document_text}\n\n"
        f"ASSISTANT OUTPUT (JSON):\n{json.dumps(model_output)}\n\n"
        f"EXPECTED KEY POINTS:\n{json.dumps(expected_keypoints)}"
    )
    msg = client.messages.create(
        model=GRADER_MODEL,
        max_tokens=1200,
        system=GRADER_SYSTEM,
        messages=[{"role": "user", "content": user}],
    )
    return parse_json(msg.content[0].text)


def main():
    key = get_api_key()
    if not key:
        raise SystemExit("No API key found. Set ANTHROPIC_API_KEY or fill .streamlit/secrets.toml.")
    client = anthropic.Anthropic(api_key=key)

    with open("samples.json") as f:
        samples = json.load(f)

    earned = 0.0
    possible = 0
    unsupported_total = 0

    for i, sample in enumerate(samples, 1):
        output = explain(client, sample["text"])
        result = grade(client, sample["text"], output, sample["expected_keypoints"])

        kps = result.get("keypoints", [])
        pts = sum(VERDICT_SCORE.get(k.get("verdict", "missing"), 0.0) for k in kps)
        sample_pct = 100 * pts / len(kps) if kps else 0
        earned += pts
        possible += len(kps)

        print(f"\nSample {i}: {sample['name']}  ->  {sample_pct:.0f}%")
        for k in kps:
            mark = VERDICT_MARK.get(k.get("verdict"), "[?]")
            print(f"   {mark} {k.get('point')}  ({k.get('reason', '')})")

        unsupported = result.get("unsupported_claims", [])
        unsupported_total += len(unsupported)
        if unsupported:
            print("   ! unsupported claims:")
            for c in unsupported:
                print(f"       - {c}")

    overall = 100 * earned / possible if possible else 0
    print("\n" + "=" * 50)
    print(f"Overall coverage: {overall:.0f}%  ({earned:.1f} of {possible} key points)")
    print(f"Unsupported claims flagged across all samples: {unsupported_total}")


if __name__ == "__main__":
    main()

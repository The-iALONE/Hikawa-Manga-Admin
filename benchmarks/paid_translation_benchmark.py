"""Budgeted WinkAPI translation pilot; checkpoint every request, no retries."""

import json
import argparse
import os
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from qwen_engine_benchmark import TRANSLATION_REPORTS, NATURAL_PERSIAN_PROMPT, load_dialogues, translation_case


BASE = "https://api.winkapi.net/v1"
RATES = {"gpt-6-luna": (0.10, 0.50), "gpt-6.1-terra": (1.0, 5.0), "gpt-6.2-sol": (2.0, 10.0)}
BUDGET = 1.0
CAP = 256
CHECK_PROMPT = (
    "Check the Persian manga translation against the English source and character context. "
    "Identify omissions, additions, semantic errors, register and tone problems. Correct only where needed; "
    "produce natural conversational Persian appropriate to the speaker, preserving all meaning. "
    "Return only a JSON object with keys persian (corrected dialogue) and issues (array of brief descriptions)."
)
DIRECT_POLISHED_PROMPT = (
    NATURAL_PERSIAN_PROMPT + " Before returning the final translation, internally revise your own wording "
    "as a native Iranian Persian manga editor. Make the dialogue sound spoken aloud, not translated. "
    "Preserve character-specific formality, emotional subtext, deliberate ambiguity and sarcasm. "
    "Use a natural Persian equivalent for idioms, or a concise meaning-based expression if no equivalent fits. "
    "Check the final sentence against the English for every meaning-bearing detail, especially negation, "
    "tense, emphasis, pronouns and who does what to whom. Do not add dialogue or explanations. "
    "Return only the final polished Persian in the requested JSON."
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--resume", type=Path)
    parser.add_argument("--direct-polished", action="store_true", help="Source-only translation and self-edit in one request")
    args = parser.parse_args()
    key = os.environ["OPENAI_API_KEY"]
    records = load_dialogues()
    baseline_path = TRANSLATION_REPORTS / "persian-models/sequential-20261223-084808/results.json"
    drafts = json.loads(baseline_path.read_text(encoding="utf-8"))["drafts"]
    directory = TRANSLATION_REPORTS / ("paid-winkapi-" + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S"))
    if args.resume:
        directory = args.resume.resolve()
    else:
        directory.mkdir(parents=True)
    # Account for the already completed Luna smoke request.
    report = dict(started=datetime.now(timezone.utc).isoformat(), base_url=BASE, rates=RATES, budget_usd=BUDGET,
                  cost_usd=0.0000142, prior_smoke={"model": "gpt-6-luna", "input_tokens": 42, "output_tokens": 20},
                  records=records, drafts=drafts, baseline=str(baseline_path), results=[], output_cap=CAP,
                  direct_prompt=NATURAL_PERSIAN_PROMPT, check_prompt=CHECK_PROMPT, reasoning_effort="none")
    if args.resume:
        report = json.loads((directory / "results.json").read_text(encoding="utf-8"))
        report.pop("finished", None)
    elif args.direct_polished:
        prior = json.loads((TRANSLATION_REPORTS / "paid-winkapi-20261223-105214/results.json").read_text(encoding="utf-8"))
        report.update(mode="direct-polished", cost_usd=0, prior_cost_usd=prior["cost_usd"], direct_prompt=DIRECT_POLISHED_PROMPT)
        report.pop("prior_smoke", None)
        report.pop("drafts", None)
    direct_polished = report.get("mode") == "direct-polished"

    def save():
        tmp = directory / "results.tmp"
        tmp.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(directory / "results.json")

    def request(model, phase, case, messages):
        existing = next((r for r in report["results"] if (r["model"], r["phase"], r["case"]) == (model, phase, case) and "raw" in r), None)
        if existing is not None:
            return existing
        input_rate, output_rate = RATES[model]
        # UTF-8 byte length plus generous message framing allowance bounds usual
        # tokenization; stop on missing usage or ambiguous request failures.
        reserve = ((len(json.dumps(messages, ensure_ascii=False).encode()) + 512) * input_rate + CAP * output_rate) / 1e6
        if report.get("prior_cost_usd", 0) + report["cost_usd"] + reserve > BUDGET:
            raise RuntimeError("Budget guard stopped request")
        body = dict(model=model, messages=messages, max_completion_tokens=CAP, reasoning_effort="none", response_format={"type": "json_object"})
        req = urllib.request.Request(BASE + "/chat/completions", data=json.dumps(body).encode(), headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
        entry = dict(model=model, phase=phase, case=case, messages=messages, reserved_usd=reserve)
        started = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=100) as response:
                raw = json.load(response)
            entry["raw"] = raw
            usage = raw["usage"]
            inp, out = usage["prompt_tokens"], usage["completion_tokens"]
            cost = (inp * input_rate + out * output_rate) / 1e6
            entry["cost_usd"] = cost
            report["cost_usd"] += cost
            text = raw["choices"][0]["message"]["content"]
            try:
                payload = json.loads(text)
                entry["valid_json"] = isinstance(payload, dict) and isinstance(payload.get("persian"), str) and bool(payload["persian"].strip())
                entry["payload"] = payload
            except (TypeError, ValueError):
                entry["valid_json"] = False
        except Exception as error:
            entry["error"] = type(error).__name__ + ": " + str(error)
            raise
        finally:
            entry["elapsed_seconds"] = round(time.monotonic() - started, 3)
            report["results"].append(entry)
            save()
            print(model, phase, case, entry["elapsed_seconds"], entry.get("valid_json"), round(report["cost_usd"], 6), flush=True)
        return entry

    save()
    try:
        if direct_polished:
            for model in RATES:
                for record in records:
                    messages = translation_case(record, natural=True)["messages"]
                    messages[0]["content"] = DIRECT_POLISHED_PROMPT
                    request(model, "direct-polished", record["id"], messages)
            return
        for model in list(RATES)[1:]:
            entry = request(model, "smoke", records[26]["id"], translation_case(records[26], natural=True)["messages"])
            if not entry["valid_json"]:
                raise RuntimeError("Smoke failed; inspect report")
        for model in RATES:
            for record in records:
                request(model, "direct", record["id"], translation_case(record, natural=True)["messages"])
        for record in records:
            messages = [{"role": "system", "content": CHECK_PROMPT}, {"role": "user", "content": f"Character/context: {record['character']}\nEnglish: {record['source_english']}\nPersian draft: {drafts[record['id']]}"}]
            request("gpt-6-luna", "check", record["id"], messages)
    finally:
        report["finished"] = datetime.now(timezone.utc).isoformat()
        save()
        print("REPORT", directory, flush=True)


if __name__ == "__main__":
    main()

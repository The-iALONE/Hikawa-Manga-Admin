"""Local Persian model quality pilot using the frozen Qwen dialogue set."""

import argparse
import json
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from qwen_engine_benchmark import (
    Benchmark, LLAMA, TRANSLATION_REPORTS, MODEL, CONFIGURATIONS, NATURAL_PERSIAN_PROMPT, POLISH_PERSIAN_PROMPT,
    polish_case, translation_case,
)


MODEL_ROOT = Path(r"F:\MyFiles\AiModels")
MODELS = {
    "gemma-persian": MODEL_ROOT / "Gemma-3-4B-Persian-v0/gemma-3-4b-persian-v0.Q4_K_M.gguf",
    "translategemma": MODEL_ROOT / "TranslateGemma-4B/translategemma-4b-it.Q4_K_M.gguf",
    "dorna2": MODEL_ROOT / "Dorna2-Llama3.1-8B-Instruct/dorna2-llama3.1-8b-instruct-q4_k_m-imat.gguf",
}
GPU_LAYERS = {"gemma-persian": 99, "translategemma": 99, "dorna2": 18}
PILOT_IDS = {"syn-002", "syn-005", "syn-006", "syn-011", "syn-021", "syn-022", "syn-024", "syn-025", "syn-026", "syn-027"}


class PersianBenchmark(Benchmark):
    def command(self, name, context, thinking):
        if name == "P2":
            return super().command(name, context, thinking)
        return [
            str(LLAMA / "llama-server.exe"), "-m", str(MODELS[name]),
            "-ngl", str(GPU_LAYERS[name]), "-c", str(context), "-np", "1", "-fa", "on",
            "--no-cache-prompt", "--host", "127.0.0.1", "--port", "18081",
        ], 18081, LLAMA

    def request(self, port, model, case):
        if case["kind"] != "specialized-translation":
            return super().request(port, model, case)
        # Render the GGUF's native TranslateGemma template explicitly because
        # OpenAI chat messages do not preserve its custom language-code fields.
        body = {"prompt": case["prompt"], "temperature": 0, "n_predict": 128, "cache_prompt": False, "stop": ["<end_of_turn>"]}
        request = urllib.request.Request(f"http://127.0.0.1:{port}/completion", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        started = time.monotonic()
        result = {"case": case["id"], "kind": case["kind"], "prompt": case["prompt"]}
        try:
            with urllib.request.urlopen(request, timeout=min(180, max(1, self.deadline - started))) as response:
                raw = json.load(response)
            result.update(response=raw["content"].strip(), timings=raw.get("timings"), truncated=raw.get("stopped_limit", False))
        except Exception as error:
            result["error"] = repr(error)
        result["elapsed_seconds"] = round(time.monotonic() - started, 3)
        return result


def specialized_case(record, draft=None):
    source_language = "English (en)" if draft is None else "Persian (fa-IR)"
    source_name = "English" if draft is None else "Persian"
    source = record["source_english"] if draft is None else draft
    prompt = (
        f"<start_of_turn>user\nYou are a professional {source_language} to Persian (fa-IR) translator. "
        f"Your goal is to accurately convey the meaning and nuances of the original {source_name} text while adhering to Persian grammar, vocabulary, and cultural sensitivities.\n"
        "Produce only the Persian translation, without any additional explanations or commentary. "
        f"Please translate the following {source_name} text into Persian:\n\n\n"
        + source + "<end_of_turn>\n<start_of_turn>model\n"
    )
    return {"id": record["id"], "kind": "specialized-translation", "prompt": prompt}


def pipeline():
    for path in [MODEL, *MODELS.values()]:
        if not path.is_file():
            raise FileNotFoundError(path)
    directory = TRANSLATION_REPORTS / "persian-models" / ("sequential-" + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S"))
    bench = PersianBenchmark(directory, 2400)
    direct = [translation_case(r) for r in bench.records]
    bench.report.update(
        models={"P2": str(MODEL), **{name: str(path) for name, path in MODELS.items()}},
        configurations={"P2": CONFIGURATIONS["P2"], **{name: {"gpu_layers": layers} for name, layers in GPU_LAYERS.items()}},
        system_prompts={"direct": direct[0]["messages"][0]["content"], "polish": POLISH_PERSIAN_PROMPT, "translategemma": "Experimental native fa-IR to fa-IR; draft only, no English context"},
    )
    bench.run("P2", 8192, direct, "draft")
    drafts = {r["case"]: json.loads(r["response"])["persian"] for r in bench.report["runs"][0]["results"] if r.get("valid_json") and not r.get("error")}
    if len(drafts) != len(bench.records):
        raise RuntimeError(f"Incomplete Qwen drafts; see {directory}")
    bench.report["drafts"] = drafts
    bench.save()
    for name in MODELS:
        if name == "translategemma":
            cases = [specialized_case(r, drafts[r["id"]]) for r in bench.records]
        else:
            cases = [polish_case(r, drafts[r["id"]]) for r in bench.records]
        bench.run(name, 2048, cases, "polish")
    bench.report["finished"] = datetime.now(timezone.utc).isoformat()
    bench.save()
    print("FINISHED", directory, flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=[*MODELS, "pipeline"])
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    if args.model == "pipeline":
        pipeline()
        return
    if not MODELS[args.model].is_file():
        parser.error(f"Model not downloaded: {MODELS[args.model]}")
    directory = TRANSLATION_REPORTS / "persian-models" / args.model / ("full" if args.full else "pilot")
    bench = PersianBenchmark(directory, 1200)
    records = [r for r in bench.records if args.full or r["id"] in PILOT_IDS]
    baseline = json.loads((TRANSLATION_REPORTS / "qwen-full-benchmark/results.json").read_text(encoding="utf-8"))
    original = next(r for r in baseline["runs"] if r["phase"] == "quality" and r["name"] == "P2")
    drafts = {r["case"]: json.loads(r["response"])["persian"] for r in original["results"]}
    bench.report.update(model=str(MODELS[args.model]), configurations={args.model: {"gpu_layers": GPU_LAYERS[args.model]}}, dialogues=records, system_prompts={"direct": NATURAL_PERSIAN_PROMPT, "polish": POLISH_PERSIAN_PROMPT})
    if args.model == "translategemma":
        bench.report["system_prompts"] = {"direct": "Native TranslateGemma en to fa-IR template; source only, no JSON or character context"}
        bench.run(args.model, 2048, [specialized_case(r) for r in records], "direct")
    else:
        bench.run(args.model, 2048, [translation_case(r, natural=True) for r in records], "direct")
        bench.run(args.model, 2048, [polish_case(r, drafts[r["id"]]) for r in records], "polish")
    bench.report["finished"] = datetime.now(timezone.utc).isoformat()
    bench.save()


if __name__ == "__main__":
    main()

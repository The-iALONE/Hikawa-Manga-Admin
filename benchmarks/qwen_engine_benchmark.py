"""Sequential local engine benchmark for the Windows 16 GB test host.

Run with the PolyStrata Python environment (psutil is required). All requests
stay on loopback. Reports are checkpointed after each request.
"""

import argparse
import json
import statistics
import subprocess
import sys
import threading
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import psutil


ROOT = Path(__file__).resolve().parents[1]
TRANSLATION_REPORTS = ROOT / "reports/translation-benchmarks"
POLY = Path(r"C:\AI\PolyStrata\terminal")
LLAMA = Path(r"D:\Hikawa-P0\llama.cpp")
MODEL = Path(r"F:\MyFiles\AiModels\Qwen3.6-35B-A3B-UD-Q2_K_XL.gguf")
CONFIG = POLY / "strata-qwen36-qwen3.6-35b-a3b-ud-q2_k_xl.json"
CONFIGURATIONS = {
    "P1": ("poly", 6, True, 0),
    "P2": ("poly", 0, True, 0),
    "P3": ("poly", 0, False, 0),
    "L1": ("llama", 0, True, 0),
    "L2": ("llama", 0, False, 0),
    "L3": ("llama", 0, True, 5),
}
EXTRA_DIALOGUES = [
    ("ordinary", "Are you coming with us tomorrow?", "friendly classmate", "فردا با ما میای؟"),
    ("ordinary", "Leave the key under the flowerpot.", "neighbor", "کلید رو زیر گلدون بذار."),
    ("sarcasm", "Oh, wonderful. Another brilliant idea.", "annoyed teammate", "اوه، چه عالی. یه فکر درخشان دیگه."),
    ("sarcasm", "Sure, because that worked so well last time.", "skeptical friend", "آره حتماً، چون دفعه پیش خیلی خوب جواب داد."),
    ("sarcasm", "You really know how to pick your moments.", "friend interrupted during dinner", "واقعاً خوب بلدی چه موقعی دست به کار بشی."),
    ("idiom", "Don't count your chickens before they hatch.", "practical mentor", "قبل از اینکه کاری به نتیجه برسه، روش حساب نکن."),
    ("idiom", "I can't keep covering for you.", "friend hiding another person's mistakes", "دیگه نمی‌تونم اشتباهاتت رو ماست‌مالی کنم."),
    ("idiom", "He sold us out to save his own skin.", "betrayed ally", "برای نجات خودش ما رو فروخت."),
    ("emotion", "I thought I had lost you for good.", "relieved sibling", "فکر کردم برای همیشه از دستت دادم."),
    ("emotion", "Even now, I can't bring myself to hate her.", " grieving friend", "حتی حالا هم نمی‌تونم ازش متنفر باشم."),
    ("context", "Don't let him see the letter.", "Mina speaking to her brother; the letter reveals their father's illness", "نذار نامه رو ببینه."),
    ("context", "You promised her, not me.", "older sister reminding her brother about his promise to their mother", "تو به اون قول دادی، نه به من."),
    ("context", "It's the same mark as before.", "detective comparing a symbol to a clue found yesterday", "همون علامت دفعه پیشه."),
    ("ambiguity", "I never said I was on your side.", "untrustworthy rival", "هیچ‌وقت نگفتم طرف توام."),
    ("ambiguity", "You know what this means, don't you?", "quiet mentor after discovering a broken seal", "می‌دونی این یعنی چی، مگه نه؟"),
]

NATURAL_PERSIAN_PROMPT = (
    "Translate English manga dialogue into natural, idiomatic Persian that sounds "
    "like actual spoken dialogue. Use colloquial Persian when appropriate for the "
    "speaker, and formal Persian only when the character or situation calls for it. "
    "Preserve the exact meaning, who does what to whom, negation, emotional tone, "
    "sarcasm and relationships. Translate idioms by their intended meaning rather "
    "than literally. Avoid stiff wording, unnatural English sentence structure, "
    "unnecessary English loanwords and invented details. Keep it concise for a "
    "speech bubble without omitting information. Return only a JSON object with "
    "one key persian."
)

POLISH_PERSIAN_PROMPT = (
    "Polish the supplied Persian manga dialogue into natural spoken Persian, "
    "appropriate to the character. Compare against the English source: preserve "
    "every meaning-bearing detail, negation, pronoun, relationship, emphasis and "
    "tone. Correct mistranslations in the draft; do not invent facts or replace "
    "ambiguous pronouns with specific names unless essential. Avoid literal idioms "
    "and unnatural phrases. If the draft is already natural and accurate, keep it. "
    "Return only a JSON object with one key persian."
)


def load_dialogues():
    records = [json.loads(line) for line in (ROOT / "benchmarks/data/dialogues.jsonl").read_text(encoding="utf-8").splitlines()]
    for index, (category, source, character, reference) in enumerate(EXTRA_DIALOGUES, 16):
        records.append(dict(id=f"syn-{index:03}", category=category, source_english=source, character=character, reference_persian=reference))
    return records


def get_json(url, timeout=2):
    with urllib.request.urlopen(url, timeout=timeout) as response:
        return json.load(response)


class Benchmark:
    def __init__(self, directory, seconds):
        self.directory = directory
        directory.mkdir(parents=True, exist_ok=True)
        self.deadline = time.monotonic() + seconds
        self.records = load_dialogues()
        self.report = {"started": datetime.now(timezone.utc).isoformat(), "model": str(MODEL), "configurations": CONFIGURATIONS, "dialogues": self.records, "runs": [], "notes": ["API-level comparison: templates/token counts and caches may differ; actual token counts recorded", "Synthetic translation references are provisional, not blind human scores", "GPU usage includes desktop; process-tree RSS can double count shared pages", "One GPU engine at a time; per-request deadlines, overall time budget"]}

    def save(self):
        temporary = self.directory / "results.tmp"
        temporary.write_text(json.dumps(self.report, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(self.directory / "results.json")

    def command(self, name, context, thinking):
        engine, tail, mtp, layers = CONFIGURATIONS[name]
        if engine == "poly":
            config = json.loads(CONFIG.read_text(encoding="utf-8"))
            args = config["args"]
            args[args.index("--max-context") + 1] = str(context)
            args[args.index("--tail-skip") + 1] = str(tail)
            if not mtp:
                args.append("--no-draft")
            config["args_written"] = args
            config["port"] = 18080
            config["log"] = str(self.directory / f"{name}-{context}-{thinking}-engine.log")
            copied = self.directory / f"{name}-{context}-{thinking}.json"
            copied.write_text(json.dumps(config), encoding="utf-8")
            return [str(POLY / ".venv/Scripts/python.exe"), str(POLY / "serve/server.py"), "--engine", "strata", "--config", str(copied), "--port", "18080"], 18080, POLY
        args = [str(LLAMA / "llama-server.exe"), "-m", str(MODEL), "-ngl", str(layers), "-c", str(context), "-fa", "on", "-np", "1", "--spec-type", "draft-mtp" if mtp else "none", "--reasoning", "auto" if thinking else "off", "--no-reasoning-preserve", "--no-cache-prompt", "--host", "127.0.0.1", "--port", "18081"]
        if mtp:
            args.extend(["--spec-draft-n-max", "2"])
        return args, 18081, LLAMA

    def request(self, port, model, case):
        body = {"model": model, "messages": case["messages"], "temperature": 0, "max_tokens": case["max_tokens"], "chat_template_kwargs": {"enable_thinking": case.get("thinking", False)}, "stream": True, "stream_options": {"include_usage": True}, "cache_prompt": case.get("warm", False)}
        if case.get("translation"):
            body["response_format"] = {"type": "json_object"}
        url = f"http://127.0.0.1:{port}/v1/chat/completions"
        request = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        started = time.monotonic()
        result = {"case": case["id"], "kind": case["kind"], "max_tokens": case["max_tokens"], "warm": case.get("warm", False)}
        content = []
        reasoning = []
        timeout = min(180, max(1, self.deadline - started))
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                for line in response:
                    if time.monotonic() - started > timeout:
                        raise TimeoutError("request deadline")
                    if not line.startswith(b"data: "):
                        continue
                    data = line[6:].strip()
                    if data == b"[DONE]":
                        break
                    event = json.loads(data)
                    if event.get("error"):
                        raise RuntimeError(f"Server streaming error: {event['error']}")
                    if event.get("usage"):
                        result["usage"] = event["usage"]
                    if event.get("timings"):
                        result["timings"] = event["timings"]
                    for choice in event.get("choices", []):
                        delta = choice.get("delta", {})
                        text = delta.get("content") or ""
                        thought = delta.get("reasoning_content") or ""
                        if text or thought:
                            result.setdefault("ttft_seconds", round(time.monotonic() - started, 3))
                        content.append(text)
                        reasoning.append(thought)
                        if choice.get("finish_reason"):
                            result["finish_reason"] = choice["finish_reason"]
            result["response"] = "".join(content)
            result["reasoning_characters"] = len("".join(reasoning))
            if not result.get("finish_reason"):
                result["error"] = "Stream ended without a finish reason"
            if case.get("translation"):
                try:
                    parsed = json.loads(result["response"])
                    result["valid_json"] = isinstance(parsed, dict) and isinstance(parsed.get("persian"), str) and bool(parsed["persian"].strip())
                except (ValueError, TypeError):
                    result["valid_json"] = False
            if case.get("needle"):
                result["needle_found"] = case["needle"] in result["response"]
        except Exception as error:
            result["error"] = repr(error)
        result["elapsed_seconds"] = round(time.monotonic() - started, 3)
        return result

    def run(self, name, context, cases, phase, thinking=False):
        if time.monotonic() >= self.deadline:
            return
        command, port, cwd = self.command(name, context, thinking)
        entry = dict(name=name, context=context, phase=phase, command=command, results=[], memory_peak={"rss_bytes": 0, "system_used_bytes": 0, "gpu_mib": 0, "gpu_temp_c": 0, "gpu_util_percent": 0})
        self.report["runs"].append(entry)
        self.save()
        print(f"START {phase} {name} context={context}", flush=True)
        log_path = self.directory / f"{phase}-{name}-{context}.log"
        with log_path.open("w", encoding="utf-8") as log:
            process = subprocess.Popen(command, cwd=cwd, stdout=log, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
            stop = threading.Event()
            def sample():
                while not stop.wait(1):
                    try:
                        parent = psutil.Process(process.pid)
                        rss = sum(p.memory_info().rss for p in [parent] + parent.children(recursive=True))
                        gpu = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,temperature.gpu,utilization.gpu", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=5)
                        used, temp, util = map(float, gpu.stdout.splitlines()[0].split(","))
                        values = dict(rss_bytes=rss, system_used_bytes=psutil.virtual_memory().used, gpu_mib=used, gpu_temp_c=temp, gpu_util_percent=util)
                        for key, value in values.items():
                            entry["memory_peak"][key] = max(entry["memory_peak"][key], value)
                    except (psutil.Error, ValueError, IndexError, subprocess.SubprocessError):
                        pass
            monitor = threading.Thread(target=sample, daemon=True)
            monitor.start()
            try:
                started = time.monotonic()
                while time.monotonic() < min(started + 150, self.deadline):
                    if process.poll() is not None:
                        raise RuntimeError(f"server exited {process.returncode}")
                    try:
                        models = get_json(f"http://127.0.0.1:{port}/v1/models")
                        model = models["data"][0]["id"]
                        break
                    except Exception:
                        time.sleep(2)
                else:
                    raise TimeoutError("server readiness deadline")
                entry["ready_seconds"] = round(time.monotonic() - started, 3)
                for case in cases:
                    if time.monotonic() >= self.deadline:
                        break
                    result = self.request(port, model, case)
                    entry["results"].append(result)
                    self.save()
                    print(f"{phase} {name} {case['id']}: {result['elapsed_seconds']}s {result.get('error', '')}", flush=True)
                    if "error" in result:
                        break
            except Exception as error:
                entry["error"] = repr(error)
            finally:
                stop.set()
                monitor.join(timeout=8)
                try:
                    parent = psutil.Process(process.pid)
                    children = parent.children(recursive=True)
                    for child in children:
                        child.terminate()
                    parent.terminate()
                    _, alive = psutil.wait_procs(children + [parent], timeout=10)
                    for item in alive:
                        item.kill()
                except psutil.NoSuchProcess:
                    pass
                process.wait(timeout=10)
                self.save()


def performance_case(label, words, output, warm=False):
    # Counts are approximate: actual server-reported prompt tokens are authoritative.
    text = " ".join(f"Record {i}: traveler enters the old station and meets a friend." for i in range(words // 12))
    return dict(id=label, kind="performance", max_tokens=output, warm=warm, messages=[{"role": "user", "content": f"{label}. Secret code: HIKAWA-731. Read these records: {text}\nRepeat the secret code once, then write a long numbered list of detailed English sentences about the records. Continue until the output limit."}], needle="HIKAWA-731")


def translation_case(record, thinking=False, natural=False):
    prompt = NATURAL_PERSIAN_PROMPT if natural else "Translate English manga dialogue into natural Persian. Preserve meaning, context and character voice. Return only a JSON object with one key persian."
    return dict(id=record["id"], kind="translation", translation=True, thinking=thinking, max_tokens=384 if thinking else 128, messages=[{"role": "system", "content": prompt}, {"role": "user", "content": f"Character/context: {record['character']}\nEnglish: {record['source_english']}"}])


def polish_case(record, draft):
    case = translation_case(record)
    case["messages"][0]["content"] = POLISH_PERSIAN_PROMPT
    case["messages"][1]["content"] += f"\nPersian draft: {draft}"
    return case


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--minutes", type=int, default=75)
    parser.add_argument("--output", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--natural-only", action="store_true", help="Run only the revised Persian prompt on P2")
    mode.add_argument("--polish-only", action="store_true", help="Polish the original P2 translations from the full benchmark")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    default_output = "qwen-full-benchmark"
    if args.natural_only:
        default_output = "qwen-natural-benchmark"
    elif args.polish_only:
        default_output = "qwen-polish-benchmark"
    output = args.output or TRANSLATION_REPORTS / default_output
    bench = Benchmark(output.resolve(), args.minutes * 60)
    if args.natural_only:
        bench.report["system_prompt"] = NATURAL_PERSIAN_PROMPT
        bench.run("P2", 8192, [translation_case(r, natural=True) for r in bench.records], "natural-quality")
        bench.report["finished"] = datetime.now(timezone.utc).isoformat()
        bench.report["time_budget_reached"] = time.monotonic() >= bench.deadline
        bench.save()
        return
    if args.polish_only:
        baseline_path = TRANSLATION_REPORTS / "qwen-full-benchmark/results.json"
        baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
        original = next(run for run in baseline["runs"] if run["phase"] == "quality" and run["name"] == "P2")
        drafts = {result["case"]: json.loads(result["response"])["persian"] for result in original["results"] if result.get("valid_json")}
        bench.report["system_prompt"] = POLISH_PERSIAN_PROMPT
        bench.report["baseline"] = str(baseline_path)
        bench.run("P2", 8192, [polish_case(record, drafts[record["id"]]) for record in bench.records], "polish-quality")
        bench.report["finished"] = datetime.now(timezone.utc).isoformat()
        bench.report["time_budget_reached"] = time.monotonic() >= bench.deadline
        bench.save()
        return
    screen = [performance_case("warmup", 60, 32)] + [performance_case(f"screen-{i}", 120, 128) for i in range(3)]
    for name in CONFIGURATIONS:
        bench.run(name, 8192, screen, "screen")
    ranking = []
    for entry in bench.report["runs"]:
        valid = [r for r in entry["results"] if r["case"].startswith("screen-") and "error" not in r and r.get("usage", {}).get("completion_tokens", 0) > 0]
        if len(valid) == 3:
            ranking.append((statistics.median(r["usage"]["completion_tokens"] / r["elapsed_seconds"] for r in valid), entry["name"]))
    ranking.sort(reverse=True)
    bench.report["screen_ranking_end_to_end_tokens_per_second"] = ranking
    best_poly = next((name for _, name in ranking if name.startswith("P")), None)
    best_llama = next((name for _, name in ranking if name.startswith("L")), None)
    selected = list(dict.fromkeys(name for name in [best_poly, best_llama, "P1", "P2"] if name and any(n == name for _, n in ranking)))
    bench.report["selected"] = selected
    bench.save()
    # Complete the quality comparison before expensive long-context runs.
    for name in selected:
        bench.run(name, 8192, [translation_case(r) for r in bench.records], "quality")
    for name in [best_poly, best_llama]:
        if not name:
            continue
        cases = [performance_case(f"{size}-{repeat}", size, cap) for size, cap in [(512, 128), (1800, 256), (3500, 512)] for repeat in range(3)]
        cases += [performance_case("warm-cache", 512, 128, True)] * 2
        bench.run(name, 8192, cases, "performance")
        for context, words in [(4096, 2000), (16384, 7500), (32768, 15000)]:
            bench.run(name, context, [performance_case(f"context-{context}", words, 128)], "context")
        bench.run(name, 8192, [translation_case(r, True) for r in bench.records[1:4]], "thinking", thinking=True)
    bench.report["finished"] = datetime.now(timezone.utc).isoformat()
    bench.report["time_budget_reached"] = time.monotonic() >= bench.deadline
    bench.save()
    print("FINISHED", bench.directory, flush=True)


if __name__ == "__main__":
    main()

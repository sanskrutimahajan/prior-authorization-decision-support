"""Run one prompt version x one model config on one dataset split (PLAN.md Phase 1, task 4).

    uv run python -m evals.run_eval --data evals/datasets/extraction/generated.jsonl --split dev \
        --provider local --model qwen2.5:7b-instruct --timeout 300

What a run does, in order:
1. The split gate (`evals.splits.open_test_run`) runs before any model call: the dataset must
   match its frozen manifest; a test-split run needs `--milestone`, and each milestone uses the
   test split once. The hand-written set is all test, so it always needs `--milestone`.
2. Each note goes through `app.extraction.service.extract_evidence` (the service's own model call,
   validators and retry rule). The model is wrapped twice:
   - a response cache (`evals/.cache/llm/`, git-ignored), keyed by the prompt version and its
     SHA-256, the model identity and call parameters, and a hash of the messages sent (which hold
     the prompt and the note). A cache hit costs nothing, is marked in the run record and never
     counts toward latency, cost or the caps;
   - a cost guard: `--max-calls` and `--max-tokens` cap the calls that reach the model. The check
     runs before each call, so the token cap can be passed by at most one call. When a cap is hit,
     or the model is unreachable, the run stops cleanly: the cases finished so far are scored, the
     rest are listed as not run, and the summary says why it stopped.
3. Scoring uses `evals.metrics`: raw and validated answers side by side, counts and bootstrap
   intervals, by field, category and warning code. The set is reported as its own section
   (`evaluate_sets`), generated and hand-written never pooled. The regex and majority baselines are
   scored on the same cases and reported next to the model; the majority answer always comes from
   the generated dev labels of the same scenario. Knee MRI cases (`scenario` "knee_mri") use the
   knee profile (`app/extraction/profiles.py`: scope, schema, prompt `extract_knee_v1`) and have no
   regex baseline, which is written for lumbar notes.
4. The result is written to `evals/results/<date>_<prompt>_<model>_<set>-<split>.json` with a
   markdown summary next to it. The file records the model identity (provider, deployment, the
   model name the API reported, the Ollama digest for a local model, temperature, seed), the prompt
   and retry prompt versions and SHA-256, the dataset and split hashes, the git commit, the date,
   the gate (split, milestone), tokens, latency and cost (0 for a local model). For a local model
   it also records the context length Ollama used (`context_length` from `GET /api/ps`, read after
   the run; set with OLLAMA_CONTEXT_LENGTH, see the ai-service README).

Targets: a run with `--milestone` is refused unless `evals/targets.yaml` lists targets for that
milestone (PLAN.md task 4, P-E2); the result records the targets file's SHA-256. Format:

    milestones:
      phase1-v2-qwen:
        - metric: accuracy_normalized
          stage: validated
          threshold: 0.80
          reason: why this threshold
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx2
import yaml

from app.config import Settings
from app.extraction.profiles import PROFILES
from app.extraction.prompts import load_prompt
from app.extraction.service import RETRY_PROMPT_VERSION, extract_evidence
from app.llm import ChatModel, LLMReply, LLMUnavailable, make_model
from app.schemas.extraction import ExtractResult
from evals.baselines_regex import SYSTEM as REGEX_SYSTEM
from evals.baselines_regex import predict as regex_predict
from evals.dataset import ExtractionCase, load_cases
from evals.metrics import (
    SUMMARY_ROWS,
    CasePrediction,
    _cell,
    evaluate,
    evaluate_sets,
    score_case,
    write_report,
)
from evals.run_baselines import MAJORITY_SYSTEM, majority_answer, majority_predictions
from evals.splits import Split, open_test_run, verify

RESULTS = Path("evals/results")
CACHE = Path("evals/.cache/llm")
GENERATED = Path("evals/datasets/extraction/generated.jsonl")
TARGETS = Path("evals/targets.yaml")
# one 100-note run: at most 2 attempts per note, about 2,500 tokens per attempt
MAX_CALLS = 250
MAX_TOKENS = 1_000_000
WORST = 10


class TargetsError(RuntimeError):
    """A milestone run without committed targets."""


def milestone_targets(path: Path, milestone: str) -> dict[str, Any]:
    """The targets for `milestone` and the file's SHA-256; TargetsError if there are none."""
    if not path.exists():
        raise TargetsError(f"a --milestone run needs targets in {path} (none found)")
    text = path.read_text(encoding="utf-8")
    loaded = yaml.safe_load(text) or {}
    milestones = loaded.get("milestones") if isinstance(loaded, dict) else None
    targets = milestones.get(milestone) if isinstance(milestones, dict) else None
    if not isinstance(targets, list) or not targets:
        raise TargetsError(f"{path} has no targets for milestone {milestone!r}")
    return {
        "file": path.name,
        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "targets": targets,
    }


class CapReached(RuntimeError):
    """A per-run cap on model calls or tokens was reached."""


class GuardedCachedModel:
    """The model behind a response cache and the per-run caps; records each reply of a case."""

    def __init__(
        self,
        inner: ChatModel,
        key_parts: dict[str, Any],
        cache_dir: Path,
        max_calls: int,
        max_tokens: int,
    ) -> None:
        self._inner = inner
        self._key_parts = key_parts
        self._cache_dir = cache_dir
        self.max_calls = max_calls
        self.max_tokens = max_tokens
        self.calls = 0
        self.tokens = 0
        self.replies: list[tuple[LLMReply, bool]] = []  # this case: (reply, cache hit)

    @property
    def deployment(self) -> str:
        return self._inner.deployment

    def key(self, messages: list[dict[str, str]], schema: dict[str, Any], schema_name: str) -> str:
        payload = {
            **self._key_parts,
            "schema_name": schema_name,
            "schema": schema,
            "messages_sha256": hashlib.sha256(
                json.dumps(messages, sort_keys=True).encode("utf-8")
            ).hexdigest(),
        }
        text = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def complete_json(
        self, messages: list[dict[str, str]], schema: dict[str, Any], schema_name: str
    ) -> LLMReply:
        path = self._cache_dir / f"{self.key(messages, schema, schema_name)}.json"
        if path.exists():
            reply = LLMReply.model_validate_json(path.read_text(encoding="utf-8"))
            self.replies.append((reply, True))
            return reply
        if self.calls >= self.max_calls:
            raise CapReached(f"max calls reached ({self.max_calls})")
        if self.tokens >= self.max_tokens:
            raise CapReached(f"max tokens reached ({self.tokens} of {self.max_tokens})")
        reply = self._inner.complete_json(messages, schema, schema_name)
        self.calls += 1
        self.tokens += reply.prompt_tokens + reply.completion_tokens
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(reply.model_dump_json(), encoding="utf-8")
        self.replies.append((reply, False))
        return reply


def ollama_digest(base_url: str, model: str) -> str | None:
    """The model's digest from Ollama's list-models endpoint (`GET /api/tags`)."""
    root = re.sub(r"/v1/?$", "", base_url.rstrip("/"))
    response = httpx2.get(f"{root}/api/tags", timeout=10)
    response.raise_for_status()
    for entry in response.json().get("models", []):
        if model in (entry.get("name"), entry.get("model")):
            digest = entry.get("digest")
            return str(digest) if digest else None
    return None


def ollama_context_length(base_url: str, model: str) -> int | None:
    """The context length of the loaded model, from Ollama's running-models endpoint."""
    root = re.sub(r"/v1/?$", "", base_url.rstrip("/"))
    response = httpx2.get(f"{root}/api/ps", timeout=10)
    response.raise_for_status()
    for entry in response.json().get("models", []):
        if model in (entry.get("name"), entry.get("model")):
            length = entry.get("context_length")
            return int(length) if length else None
    return None


def model_identity(settings: Settings, model: ChatModel) -> dict[str, Any]:
    identity: dict[str, Any] = {
        "provider": settings.llm_provider,
        "deployment": model.deployment,
        "temperature": settings.llm_temperature,
        "seed": settings.llm_seed,
    }
    if settings.llm_provider == "local":
        identity["digest"] = ollama_digest(settings.local_llm_base_url, model.deployment)
    return identity


def git_commit() -> dict[str, Any]:
    try:
        sha = subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "status", "--porcelain"], capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return {"sha": None, "dirty": None}
    return {"sha": sha, "dirty": bool(dirty)}


def slug(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "-", text).strip("-")


def set_name(cases: list[ExtractionCase]) -> str:
    if cases[0].scenario == "knee_mri":
        return "knee"
    return "handwritten" if cases[0].label_source == "human" else "generated"


def result_stem(day: str, prompt: str, model: str, data_set: str, split: str) -> str:
    return f"{day}_{prompt}_{slug(model)}_{data_set}-{split}"


def _prediction(
    case: ExtractionCase, out: ExtractResult, replies: list[tuple[LLMReply, bool]], local: bool
) -> CasePrediction:
    raw: dict[str, Any] | None = None
    content = replies[-1][0].content if replies else None
    if content:
        try:
            parsed = json.loads(content)
            raw = parsed if isinstance(parsed, dict) else None
        except json.JSONDecodeError:
            raw = None
    hit = any(h for _, h in replies)
    return CasePrediction(
        case_id=case.id,
        status=out.status,
        raw=raw,
        validated=out.evidence,
        first_answer_schema_valid=not out.errors,
        attempts=out.run.attempts,
        latency_ms=None if hit else out.run.latency_ms,
        cost_usd=0.0 if local else out.run.cost_usd,
        cache_hit=hit,
    )


def worst_cases(
    cases: list[ExtractionCase], preds: list[CasePrediction], n: int = WORST
) -> list[dict[str, Any]]:
    """The cases with the most wrong fields after validation (ties by id)."""
    rows: list[dict[str, Any]] = []
    for case, pred in zip(cases, preds, strict=True):
        _, errors = score_case(case, pred, "validated")
        if errors:
            rows.append(
                {
                    "case": case.id,
                    "categories": case.categories,
                    "wrong_fields": len(errors),
                    "errors": [
                        {k: e[k] for k in ("field", "category", "label", "predicted", "quote")}
                        for e in errors
                    ],
                }
            )
    rows.sort(key=lambda r: (-len(r["errors"]), str(r["case"])))
    return rows[:n]


def run(
    data: Path,
    split: Split,
    settings: Settings,
    model: ChatModel,
    *,
    prompt_version: str | None = None,
    milestone: str | None = None,
    max_calls: int = MAX_CALLS,
    max_tokens: int = MAX_TOKENS,
    cache_dir: Path = CACHE,
    majority_data: Path = GENERATED,
    targets_file: Path = TARGETS,
    identity: dict[str, Any] | None = None,
    now: datetime | None = None,
    progress: bool = False,
) -> dict[str, Any]:
    """Run, score and return the result-file content (nothing is written here)."""
    targets = milestone_targets(targets_file, milestone) if milestone else None
    open_test_run(data, split, milestone)  # before any model call
    manifest = verify(data)
    cases = sorted((c for c in load_cases(data) if c.split == split), key=lambda c: c.id)
    if not cases:
        raise ValueError(f"{data.name} has no {split} cases")
    scenarios = {c.scenario for c in cases}
    if len(scenarios) != 1:
        raise ValueError(f"{data.name} mixes scenarios: {sorted(scenarios)}")
    profile = PROFILES[cases[0].scenario]
    prompt = load_prompt(
        settings.prompts_dir,
        prompt_version or profile.prompt_version or settings.extract_prompt_version,
    )
    retry = load_prompt(settings.prompts_dir, RETRY_PROMPT_VERSION)
    injected = identity is not None
    identity = identity if identity is not None else model_identity(settings, model)
    guarded = GuardedCachedModel(
        model,
        {
            **identity,
            "prompt_version": prompt.version,
            "prompt_sha256": prompt.sha256,
            "retry_sha256": retry.sha256,
        },
        cache_dir,
        max_calls,
        max_tokens,
    )
    local = settings.llm_provider == "local"
    preds: list[CasePrediction] = []
    per_case: list[dict[str, Any]] = []
    reported: set[str] = set()
    stopped: str | None = None
    for i, case in enumerate(cases, 1):
        guarded.replies = []
        try:
            out = extract_evidence(
                case.document_text,
                guarded,
                settings,
                scope=profile.scope,
                prompt=prompt,
                schema=profile.schema,
            )
        except CapReached as e:
            stopped = str(e)
            break
        except LLMUnavailable as e:
            stopped = f"model unavailable: {e}"
            break
        pred = _prediction(case, out, guarded.replies, local)
        preds.append(pred)
        reported.update(r.model for r, _ in guarded.replies)
        fresh = [r for r, hit in guarded.replies if not hit]
        per_case.append(
            {
                "case_id": case.id,
                "status": out.status,
                "attempts": out.run.attempts,
                "cache_hit": pred.cache_hit,
                "prompt_tokens": out.run.prompt_tokens,
                "completion_tokens": out.run.completion_tokens,
                "tokens_billed": sum(r.prompt_tokens + r.completion_tokens for r in fresh),
                "latency_ms": pred.latency_ms,
            }
        )
        if progress:
            print(f"[{i}/{len(cases)}] {case.id} {out.status} {out.run.latency_ms:.0f} ms")

    done = cases[: len(preds)]
    name = set_name(cases)
    system = f"{prompt.version} x {slug(model.deployment)}"
    report: dict[str, Any] = {}
    if preds:
        report = evaluate_sets({name: (done, preds)}, system)
        section = report["sets"][name]
        # the majority answer comes from the same scenario's generated dev labels; the regex
        # baseline is written for lumbar notes only
        lumbar = profile.scenario == "lumbar_esi"
        source = majority_data if lumbar else data
        majority = majority_answer([c for c in load_cases(source) if c.split == "dev"])
        section["baselines"] = {
            MAJORITY_SYSTEM: evaluate(done, majority_predictions(done, majority), MAJORITY_SYSTEM),
        }
        if lumbar:
            section["baselines"] = {
                REGEX_SYSTEM: evaluate(done, [regex_predict(c) for c in done], REGEX_SYSTEM),
                **section["baselines"],
            }
        section["worst_cases"] = worst_cases(done, preds)
    else:
        report = {"system": system, "sets": {}}

    prompt_tokens = sum(c["prompt_tokens"] for c in per_case)
    completion_tokens = sum(c["completion_tokens"] for c in per_case)
    costs = [p.cost_usd for p in preds if not p.cache_hit]
    report["dataset"] = {
        "file": data.name,
        "set": name,
        "split": split,
        "sha256": manifest["dataset_sha256"],
        "split_labels_sha256": manifest["splits"][split]["labels_sha256"],
        "split_documents_sha256": manifest["splits"][split]["documents_sha256"],
        "cases_in_split": len(cases),
        "cases_scored": len(preds),
        "cases_not_run": [c.id for c in cases[len(preds) :]],
    }
    context = identity.get("context_length")
    if settings.llm_provider == "local" and not injected and preds:
        context = ollama_context_length(settings.local_llm_base_url, model.deployment)
    report["run"] = {
        "date": (now or datetime.now(UTC)).isoformat(timespec="seconds"),
        "git": git_commit(),
        "prompt": {
            "version": prompt.version,
            "sha256": prompt.sha256,
            "retry_version": retry.version,
            "retry_sha256": retry.sha256,
        },
        "model": {**identity, "reported_by_api": sorted(reported), "context_length": context},
        "gate": {"split": split, "milestone": milestone, "test_split_run": split == "test"},
        "targets": targets,
        "caps": {
            "max_calls": max_calls,
            "max_tokens": max_tokens,
            "calls_made": guarded.calls,
            "tokens_used": guarded.tokens,
            "stopped": stopped,
        },
        "tokens": {
            "prompt": prompt_tokens,
            "completion": completion_tokens,
            "total": prompt_tokens + completion_tokens,
            "billed": guarded.tokens,
            "from_cache": prompt_tokens + completion_tokens - guarded.tokens,
        },
        "cost_usd_total": round(sum(c for c in costs if c is not None), 6)
        if costs and all(c is not None for c in costs)
        else (0.0 if local else None),
        "cases": per_case,
    }
    return report


def _row(label: str, cells: list[str]) -> str:
    return f"| {label} | " + " | ".join(cells) + " |"


def render(report: dict[str, Any]) -> str:
    """The markdown summary of one run."""
    run_info, ds = report["run"], report["dataset"]
    model = run_info["model"]
    lines = [
        f"# {report['system']} on {ds['set']} {ds['split']}",
        "",
        f"- date {run_info['date']}, commit {run_info['git']['sha']}"
        + (" (uncommitted changes)" if run_info["git"]["dirty"] else ""),
        f"- model: {model['provider']} `{model['deployment']}`, reported "
        f"{', '.join(model['reported_by_api']) or 'n/a'}, digest {model.get('digest', 'n/a')}, "
        f"temperature {model['temperature']}, seed {model['seed']}, context length "
        f"{model.get('context_length') or 'n/a'}",
        f"- prompt `{run_info['prompt']['version']}` sha256 {run_info['prompt']['sha256'][:12]}, "
        f"retry `{run_info['prompt']['retry_version']}`",
        f"- dataset `{ds['file']}` sha256 {ds['sha256'][:12]}, {ds['split']} labels "
        f"{ds['split_labels_sha256'][:12]}; {ds['cases_scored']} of {ds['cases_in_split']} cases "
        "scored",
        f"- gate: split {run_info['gate']['split']}, milestone "
        f"{run_info['gate']['milestone'] or 'none'}"
        + (
            f", targets `{run_info['targets']['file']}` sha256 {run_info['targets']['sha256'][:12]}"
            if run_info.get("targets")
            else ""
        ),
        f"- tokens {run_info['tokens']['total']} (prompt {run_info['tokens']['prompt']}, "
        f"completion {run_info['tokens']['completion']}; {run_info['tokens']['from_cache']} from "
        f"cache); calls {run_info['caps']['calls_made']} of max {run_info['caps']['max_calls']}; "
        f"cost {run_info['cost_usd_total']} USD",
    ]
    if run_info["caps"]["stopped"]:
        lines.append(
            f"- **stopped early: {run_info['caps']['stopped']}**; not run: "
            f"{len(ds['cases_not_run'])} cases"
        )
    for name, section in report["sets"].items():
        base = section["baselines"]
        columns = [("model raw", section, "raw"), ("model validated", section, "validated")]
        for label, system in (("regex", REGEX_SYSTEM), ("majority", MAJORITY_SYSTEM)):
            if system in base:
                columns += [(f"{label} raw", base[system], "raw")]
                columns += [(f"{label} validated", base[system], "validated")]
        head = "| metric | " + " | ".join(c[0] for c in columns) + " |"
        rule = "|---" * (len(columns) + 1) + "|"
        lines += [
            "",
            f"## {name}",
            "",
            "Each cell: value (numerator/denominator) [bootstrap 95% interval]. Baselines are "
            + " and ".join(f"`{b}`" for b in base)
            + " (majority answer from the generated dev labels), scored on the same cases.",
            "",
            "### Overall",
            "",
            head,
            rule,
        ]
        for metric in SUMMARY_ROWS:
            lines.append(
                _row(metric, [_cell(r["stages"][s]["overall"].get(metric)) for _, r, s in columns])
            )
        lines += [
            "",
            "### Accuracy (normalized) by field",
            "",
            head.replace("metric", "field"),
            rule,
        ]
        for field in section["stages"]["raw"]["by_field"]:
            lines.append(
                _row(
                    field,
                    [
                        _cell(r["stages"][s]["by_field"][field]["accuracy_normalized"])
                        for _, r, s in columns
                    ],
                )
            )
        cat_cols = columns[:2] + columns[3:4]
        lines += [
            "",
            "### Accuracy (normalized) by category",
            "",
            "| category | cases | " + " | ".join(c[0] for c in cat_cols) + " |",
            "|---" * (len(cat_cols) + 2) + "|",
        ]
        for cat, entry in section["stages"]["raw"]["by_category"].items():
            cells = [
                _cell(r["stages"][s]["by_category"][cat]["accuracy_normalized"])
                for _, r, s in cat_cols
            ]
            lines.append(_row(cat, [str(entry["cases"]), *cells]))
        lines += [
            "",
            "### Warnings by code (model)",
            "",
            "| code | precision raw | recall raw | precision validated | recall validated |",
            "|---|---|---|---|---|",
        ]
        codes = sorted(
            set(section["stages"]["raw"]["warnings_by_code"])
            | set(section["stages"]["validated"]["warnings_by_code"])
        )
        for code in codes:
            cells = []
            for s in ("raw", "validated"):
                entry = section["stages"][s]["warnings_by_code"].get(code, {})
                cells += [_cell(entry.get("warning_precision")), _cell(entry.get("warning_recall"))]
            lines.append(_row(code, cells))
        r = section["run"]
        lines += [
            "",
            "### Run",
            "",
            f"- schema valid before retry {_cell(r['schema_valid_before_retry'])}, after retry "
            f"{_cell(r['schema_valid_after_retry'])}; needs_manual_entry {r['needs_manual_entry']}",
            f"- latency mean {r['latency_ms']['mean']} ms, p95 {r['latency_ms']['p95']} ms "
            f"(n={r['latency_ms']['n']}, cache hits excluded: {r['cache_hits']})",
            "",
            f"### {WORST} worst cases (most wrong fields after validation)",
            "",
            "| case | field | label | predicted |",
            "|---|---|---|---|",
        ]
        for row in section["worst_cases"]:
            for e in row["errors"]:
                lines.append(
                    _row(
                        row["case"],
                        [e["field"], json.dumps(e["label"]), json.dumps(e["predicted"])],
                    )
                )
    return "\n".join(lines) + "\n"


def write(report: dict[str, Any], results: Path = RESULTS) -> Path:
    ds, run_info = report["dataset"], report["run"]
    stem = result_stem(
        run_info["date"][:10],
        run_info["prompt"]["version"],
        run_info["model"]["deployment"],
        ds["set"],
        ds["split"],
    )
    path = results / f"{stem}.json"
    write_report(report, path)
    path.with_suffix(".md").write_text(render(report), encoding="utf-8")
    return path


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Run one prompt x model on one dataset split.")
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--split", choices=("dev", "test"), required=True)
    parser.add_argument("--prompt", help="prompt version (default: the service default)")
    parser.add_argument("--provider", choices=("local", "azure"), default="local")
    parser.add_argument("--model", help="local model name, e.g. qwen2.5:7b-instruct")
    parser.add_argument("--timeout", type=float, help="seconds per model call")
    parser.add_argument("--milestone", help="required for a test-split run")
    parser.add_argument("--max-calls", type=int, default=MAX_CALLS)
    parser.add_argument("--max-tokens", type=int, default=MAX_TOKENS)
    parser.add_argument("--cache-dir", type=Path, default=CACHE)
    parser.add_argument("--results-dir", type=Path, default=RESULTS)
    args = parser.parse_args(argv)
    overrides: dict[str, Any] = {"llm_provider": args.provider}
    if args.model:
        overrides["local_llm_model"] = args.model
    if args.timeout:
        overrides["llm_timeout_s"] = args.timeout
    settings = Settings(**overrides)
    logging.getLogger("app").setLevel(logging.ERROR)  # one line per call and validator fix
    report = run(
        args.data,
        args.split,
        settings,
        make_model(settings),
        prompt_version=args.prompt,
        milestone=args.milestone,
        max_calls=args.max_calls,
        max_tokens=args.max_tokens,
        cache_dir=args.cache_dir,
        progress=True,
    )
    if not report["sets"]:
        raise SystemExit(f"no case finished: {report['run']['caps']['stopped']}")
    path = write(report, args.results_dir)
    print(f"wrote {path} and {path.with_suffix('.md').name}")
    if report["run"]["caps"]["stopped"]:
        print(f"stopped early: {report['run']['caps']['stopped']}")


if __name__ == "__main__":
    main()

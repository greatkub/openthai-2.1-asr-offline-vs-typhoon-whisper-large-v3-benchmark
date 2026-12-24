#!/usr/bin/env python3
"""Independently validate declared word-token edit distances with JiWER."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
VERSIONS = {"jiwer": "4.0.0", "rapidfuzz": "4.0.1"}
FILES = {
    "wer-typhoon-thai": ("th", "typhoon-ai/typhoon-whisper-large-v3", {
        "fleurs-th-typhoon-whisper-large-v3.json": 1021,
        "tvspeech-typhoon-whisper-large-v3.json": 570,
        "lotusdis-1000-typhoon-whisper-large-v3.json": 1000,
    }),
    "wer-typhoon-english": ("en", "typhoon-ai/typhoon-whisper-large-v3", {
        "fleurs-en-typhoon-whisper-large-v3.json": 100,
    }),
    "wer-openthai-thai": ("th", "iapp/OpenThai2.1-ASR-Offline-20261212", {
        "fleurs-th-openthai-2.1-asr-offline.json": 1021,
        "tvspeech-openthai-2.1-asr-offline.json": 570,
        "lotusdis-1000-openthai-2.1-asr-offline.json": 1000,
    }),
    "wer-openthai-english": ("en", "iapp/OpenThai2.1-ASR-Offline-20261212", {
        "fleurs-en-openthai-2.1-asr-offline.json": 100,
    }),
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def joined_tokens(value: Any, label: str) -> str:
    require(isinstance(value, list), f"{label}: tokens must be a list")
    require(all(isinstance(token, str) and token and not any(c.isspace() for c in token)
                for token in value), f"{label}: words must be nonempty strings without whitespace")
    return " ".join(value)


def validate_file(path: Path, language: str, count: int, process_words: Any) -> dict[str, Any]:
    content = path.read_bytes()
    payload = json.loads(content)
    require(payload.get("artifact_type") == "word-error-rescore", f"{path.name}: wrong artifact type")
    summary, rows = payload["summary"], payload["samples"]
    if path.name.endswith('-openthai-2.1-asr-offline.json'):
        require(summary['model'] == 'iapp/OpenThai2.1-ASR-Offline-20261212', f'{path.name}: wrong OpenThai model ID')
    require(summary["language"] == language and payload["scoring_profile"]["language"] == language,
            f"{path.name}: language/profile mismatch")
    require(len(rows) == count == summary["samples"], f"{path.name}: expected {count} complete samples")
    refs, hyps = [], []
    errors = reference_words = hypothesis_words = 0
    for row in rows:
        index = row["dataset_index"]
        ref = joined_tokens(row["reference_tokens"], f"{path.name}[{index}] reference")
        hyp = joined_tokens(row["hypothesis_tokens"], f"{path.name}[{index}] hypothesis")
        independent = process_words(ref, hyp)
        distance = independent.substitutions + independent.deletions + independent.insertions
        require(type(row["errors"]) is int and row["errors"] >= 0, f"{path.name}[{index}]: invalid errors")
        require(distance == row["errors"], f"{path.name}[{index}]: JiWER edit distance differs")
        require(row["reference_words"] == len(row["reference_tokens"]), f"{path.name}[{index}]: reference word count differs")
        require(row["hypothesis_words"] == len(row["hypothesis_tokens"]), f"{path.name}[{index}]: hypothesis word count differs")
        refs.append(ref)
        hyps.append(hyp)
        errors += distance
        reference_words += len(row["reference_tokens"])
        hypothesis_words += len(row["hypothesis_tokens"])
    require(reference_words > 0, f"{path.name}: corpus WER is undefined with zero reference words")
    corpus = process_words(refs, hyps)
    corpus_errors = corpus.substitutions + corpus.deletions + corpus.insertions
    corpus_reference_words = corpus.hits + corpus.substitutions + corpus.deletions
    require(corpus_errors == errors == summary["errors"], f"{path.name}: corpus errors differ")
    require(corpus_reference_words == reference_words == summary["reference_words"], f"{path.name}: corpus reference words differ")
    require(hypothesis_words == summary["hypothesis_words"], f"{path.name}: corpus hypothesis words differ")
    require(math.isclose(corpus.wer, errors / reference_words, rel_tol=1e-12, abs_tol=1e-12), f"{path.name}: independent WER formula differs")
    require(math.isclose(corpus.wer, summary["wer"], rel_tol=1e-12, abs_tol=1e-12), f"{path.name}: recorded WER differs")
    return {
        "file": str(path.relative_to(ROOT)), "sha256": hashlib.sha256(content).hexdigest(),
        "model": summary["model"], "language": language, "samples": len(rows),
        "reference_words": reference_words, "hypothesis_words": hypothesis_words,
        "errors": errors, "wer": corpus.wer,
        "scoring_profile_sha256": payload["scoring_profile_sha256"],
        "row_distance_checks": len(rows), "corpus_distance_check": "passed",
    }


def generate_report() -> dict[str, Any]:
    for package, expected in VERSIONS.items():
        actual = importlib.metadata.version(package)
        require(actual == expected, f"Independent validation requires {package}=={expected}; installed {actual}")
    import jiwer

    files = []
    for folder, (language, model, expected_files) in FILES.items():
        directory = ROOT / "data/derived" / folder
        found = {path.name for path in directory.glob("*.json") if path.name != "summary.json"}
        require(found == set(expected_files), f"{folder}: incomplete or unexpected model artifacts")
        for name in sorted(expected_files):
            result = validate_file(directory / name, language, expected_files[name], jiwer.process_words)
            require(result["model"] == model, f"{name}: model differs from declared two-model archive")
            files.append(result)
    require(len(files) == 8 and sum(item["samples"] for item in files) == 5382,
            "Independent validation requires eight complete runs / 5,382 predictions")
    report = {
        "schema_version": 1, "artifact_type": "independent-word-edit-distance-validation",
        "libraries": VERSIONS, "numeric_tolerance": {"relative": 1e-12, "absolute": 1e-12},
        "scope": "JiWER checks edit distances AFTER the declared tokenizer has produced reference/hypothesis words; this is not independent linguistic validation of Thai word boundaries.",
        "comparison_policy": "Compare total word edit distance (S+D+I), reference word counts, and corpus WER. Equally optimal alignments may have different S/D/I decompositions because tie-breaking differs.",
        "empty_reference_policy": "Per-row checks compare edit counts, not zero-reference WER conventions; every insertion contributes to corpus errors.",
        "corpus_policy": "JiWER processes a list of per-utterance strings; word alignment never crosses utterance boundaries.",
        "files": files, "validated_files": len(files),
        "validated_rows": sum(item["samples"] for item in files),
        "english_included": True, "openthai_included": True, "status": "passed",
    }
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Regenerate and compare the existing JSON without writing")
    parser.add_argument("--output", type=Path, default=ROOT / "data/derived/wer-validation.json")
    args = parser.parse_args()
    try:
        report = generate_report()
        if args.check:
            require(json.loads(args.output.read_text(encoding="utf-8")) == report,
                    "Independent WER validation artifact differs; regenerate it")
        else:
            source_paths = {(ROOT / item["file"]).resolve() for item in report["files"]}
            require(args.output.resolve() not in source_paths, "Validation output cannot replace a source WER artifact")
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        action = "Verified" if args.check else "Saved"
        print(f"{action}: independent JiWER validation passed for {report['validated_files']} files / {report['validated_rows']} rows")
    except (ValueError, OSError, KeyError, TypeError, importlib.metadata.PackageNotFoundError) as error:
        raise SystemExit(f"Independent WER validation failed: {error}") from error


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Validate this two-model archive offline; never call a transcription service."""
from __future__ import annotations

from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import random
import re
import sys
from typing import Any
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'benchmark'))
import compare
import scoring
from manifests import load_manifest
from rescore_wer import compare_wer

TYPHOON = 'typhoon-ai/typhoon-whisper-large-v3'
OPENTHAI = 'iapp/OpenThai2.1-ASR-Offline-20261212'
OPENTHAI_REVISION = 'dc71e78f9f5b7e216bae785a13dab3f11266dda7'
DATASET_REVISIONS = {
    'fleurs-th': '70bb2e84b976b7e960aa89f1c648e09c59f894dd',
    'fleurs-en-us': '70bb2e84b976b7e960aa89f1c648e09c59f894dd',
    'tvspeech': 'b5cca17eb2933e96badabb96531545ed1f1bc318',
    'lotusdis-1000': '45145d7ca2286498a31958b35628ab3c1969f808',
}
SELECTIONS = (
    {'key': 'fleurs-th', 'dataset_key': 'fleurs', 'count': 1021, 'language': 'th'},
    {'key': 'tvspeech', 'dataset_key': 'tvspeech', 'count': 570, 'language': 'th'},
    {'key': 'lotusdis-1000', 'dataset_key': 'lotusdis', 'count': 1000, 'language': 'th'},
    {'key': 'fleurs-en-us', 'dataset_key': 'fleurs-en', 'count': 100, 'language': 'en'},
)
METRICS = ('total_audio_seconds', 'total_request_seconds', 'raw_cer', 'normalized_cer',
           'latency_p50_seconds', 'latency_p95_seconds', 'real_time_factor', 'audio_seconds_per_wall_second')
RUN_FOLDER = ROOT / 'data/runs/2026-12-24/openthai-2.1'


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def same(actual: Any, expected: Any, label: str) -> None:
    if isinstance(expected, dict):
        require(isinstance(actual, dict) and set(actual) == set(expected), f'{label}: object fields differ')
        for key in expected:
            same(actual[key], expected[key], f'{label}.{key}')
    elif isinstance(expected, list):
        require(isinstance(actual, list) and len(actual) == len(expected), f'{label}: list differs')
        for i, (a, b) in enumerate(zip(actual, expected)):
            same(a, b, f'{label}[{i}]')
    elif isinstance(expected, float):
        require(type(actual) in (int, float) and math.isfinite(actual)
                and math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12), f'{label}: number differs')
    else:
        require(type(actual) is type(expected) and actual == expected, f'{label}: value differs')


def read_json(path: Path) -> tuple[dict[str, Any], str]:
    content = path.read_bytes()
    return json.loads(content), hashlib.sha256(content).hexdigest()


def paths_for(selection: dict[str, Any], model: str) -> tuple[Path, Path]:
    require(model in (TYPHOON, OPENTHAI), 'Archive accepts only the two declared models')
    english = selection['language'] == 'en'
    prefix = 'fleurs-en' if english else selection['key']
    if model == OPENTHAI:
        raw = RUN_FOLDER / f"{selection['key']}.json"
        folder = 'wer-openthai-english' if english else 'wer-openthai-thai'
        filename = f'{prefix}-openthai-2.1-asr-offline.json'
    else:
        raw = ROOT / ('data/runs/2026-12-24/fleurs-en-us' if english else f"data/results/{selection['key']}") / 'typhoon-whisper-large-v3.json'
        folder = 'wer-typhoon-english' if english else 'wer-typhoon-thai'
        filename = f'{prefix}-typhoon-whisper-large-v3.json'
    return raw, ROOT / 'data/derived' / folder / filename


def validate_run(payload: dict[str, Any], manifest: dict[str, Any], model: str, language: str) -> None:
    computed, rows = compare.validated_rows(payload)
    same(computed['model'], model, 'Run model')
    for key in ('dataset', 'dataset_config', 'dataset_split', 'seed'):
        same(computed.get(key), manifest.get(key), f'Run {key}')
    same(compare.effective_language(computed), language, 'Run language')
    same(len(rows), manifest['sample_count'], 'Run sample count')
    same([r['dataset_index'] for r in rows], manifest['indices'], 'Run indices/order')
    same([r['position'] for r in rows], list(range(1, len(rows) + 1)), 'Run positions')
    same([hashlib.sha256(r['reference'].encode('utf-8')).hexdigest() for r in rows],
         manifest['reference_sha256'], 'Run reference hashes')
    if model == OPENTHAI or language == 'en' or computed.get('dataset_revision') is not None:
        same(computed.get('dataset_revision'), manifest['dataset_revision'], 'Run dataset revision')
    if model == OPENTHAI:
        same(computed.get('language'), language, 'New run explicit language')
    for key in METRICS:
        same(payload['summary'].get(key), computed[key], f'{model} {key}')


def validate_wer(payload: dict[str, Any], source_path: Path, source_hash: str,
                 raw: dict[str, Any], manifest: dict[str, Any], model: str, language: str) -> None:
    same(payload.get('artifact_type'), 'word-error-rescore', 'WER artifact type')
    same(payload.get('source_path'), source_path.relative_to(ROOT).as_posix(), 'WER source path')
    same(payload.get('source_sha256'), source_hash, 'WER source hash')
    summary, rows = payload['summary'], payload['samples']
    same(summary['model'], model, 'WER model')
    same(summary['language'], language, 'WER language')
    same(payload['scoring_profile']['language'], language, 'WER profile language')
    same(payload['scoring_profile'].get('unicode_version'), '15.0.0', 'Frozen WER Unicode')
    if language == 'th':
        for key, expected in [('engine', 'pythainlp.newmm'), ('engine_version', '5.3.5'),
                              ('dictionary_word_count', 62101),
                              ('dictionary_sha256', '8352c25d3434dee36924c9eeddad948b102635aabe55c9295112a52d73cae339')]:
            same(payload['scoring_profile'].get(key), expected, f'Frozen WER {key}')
    for key in ('dataset', 'dataset_config', 'dataset_split', 'seed', 'dataset_revision'):
        same(summary.get(key), raw['summary'].get(key), f'WER source {key}')
    same(summary['samples'], manifest['sample_count'], 'WER sample count')
    same(len(rows), manifest['sample_count'], 'WER rows count')
    same([r['dataset_index'] for r in rows], manifest['indices'], 'WER indices/order')
    same([r['reference_sha256'] for r in rows], manifest['reference_sha256'], 'WER reference hashes')
    for scored, original in zip(rows, raw['samples']):
        same(scored['duration_seconds'], original['duration_seconds'], 'WER source duration')


def reconcile(candidate: dict[str, Any], baseline: dict[str, Any], manifest: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Only comparison copies receive a common revision; originals remain unchanged."""
    revision = manifest['dataset_revision']
    same(candidate['summary'].get('dataset_revision'), revision, 'Candidate pinned revision')
    require(baseline['summary'].get('dataset_revision') in (None, revision), 'Conflicting baseline revision')
    same([r['dataset_index'] for r in candidate['samples']], [r['dataset_index'] for r in baseline['samples']], 'Paired order')
    for left, right in zip(candidate['samples'], baseline['samples']):
        same(left['reference'], right['reference'], 'Paired reference')
        same(left['duration_seconds'], right['duration_seconds'], 'Paired duration')
    return tuple({**value, 'summary': {**value['summary'], 'dataset_revision': revision}}
                 for value in (candidate, baseline))


def verify_environment() -> None:
    env, _ = read_json(RUN_FOLDER / 'environment.json')
    same(env.get('model'), OPENTHAI, 'OpenThai environment model')
    same(env.get('model_revision'), OPENTHAI_REVISION, 'OpenThai model revision')
    same(env.get('run_date_bangkok'), '2026-12-24', 'OpenThai run date')
    for key, expected in [('strategy', 'greedy'), ('beam_size', 1), ('temperature', 0), ('generation_config', 'auto')]:
        same(env['decoding'].get(key), expected, f'OpenThai decoding {key}')
    same(env['decoding'].get('language_hints'), {'thai': 'th', 'english': 'en'}, 'OpenThai language hints')
    same(env.get('warmup_requests_per_selection'), 2, 'OpenThai warmup')
    for key, expected in [('dtype', 'bfloat16'), ('max_num_seqs', 1), ('max_num_batched_tokens', 2048)]:
        same(env['serving'].get(key), expected, f'OpenThai serving {key}')
    same(env['serving'].get('gpu_memory_utilization'), 0.08, 'OpenThai GPU memory setting')
    for key in ('image_id', 'python', 'torch', 'cuda', 'vllm'):
        require(isinstance(env['serving'].get(key), str) and env['serving'][key], f'OpenThai serving {key} missing')
    same(env['serving']['audio_chunking'].get('allow_audio_chunking'), True, 'OpenThai chunking')
    same(env['serving']['audio_chunking'].get('max_audio_clip_seconds'), 30, 'OpenThai chunk length')
    same(env['serving']['audio_chunking'].get('overlap_seconds'), 1, 'OpenThai chunk overlap')
    same(env['wer_scoring'].get('unicode'), '15.0.0', 'OpenThai WER Unicode')
    same(env['wer_scoring'].get('pythainlp'), '5.3.5', 'OpenThai WER dependency')
    for name in ('benchmark/scoring.py', 'benchmark/word_scoring.py'):
        same(env['scorer_source_sha256'].get(name), hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), f'Frozen scorer source {name}')
    status, _ = read_json(RUN_FOLDER / 'execution-status.json')
    same(status.get('stage'), 'all-model-selections-complete', 'OpenThai completion stage')
    same(status.get('successful_requests'), 2691, 'OpenThai successful requests')
    same(status.get('completed_selections'), 4, 'OpenThai completed selections')
    for selection in SELECTIONS:
        entry = status['selections'][selection['key']]
        same(entry['successful_samples'], selection['count'], 'OpenThai completed rows')
        same(entry['failed_samples'], 0, 'OpenThai failures')
    # Original multi-model metadata is preserved as provenance, not scored runs.
    english, _ = read_json(ROOT / 'data/provenance/english-original/environment.json')
    same(english.get('selected_samples'), 100, 'English provenance selection count')
    same(english.get('upstream_test_samples'), 647, 'English upstream split count')
    same(english.get('language'), 'en', 'English provenance language')
    same(english.get('temperature'), 0, 'English greedy temperature')
    entries = english.get('models', [])
    same({r['model']: r['revision'] for r in entries}.get(TYPHOON),
         '748e8a418697d5920e62bced10590072dce90da5', 'Typhoon English model revision')


def verify_provenance() -> None:
    source, _ = read_json(ROOT / 'data/provenance/source.json')
    same(source.get('source_repository'), 'https://github.com/greatkub/typhoon-whisper-large-v3-benchmark', 'Source archive')
    same(source.get('source_commit'), 'c8407b63d0b26cba7195f09d5062061280d58cec', 'Source archive commit')
    seen = set()
    for entry in source['copied_files']:
        path = Path(entry['path'])
        require(not path.is_absolute() and '..' not in path.parts and path.parts[0] == 'data', 'Unsafe source provenance path')
        require(entry['path'] not in seen, 'Duplicated source provenance entry')
        same(hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), entry['sha256'], f'Byte-identical source artifact {path}')
        seen.add(entry['path'])


def verify_hashes() -> None:
    recorded = set()
    for line in (ROOT / 'data/ARTIFACTS.sha256').read_text().splitlines():
        digest, name = line.split('  ', 1)
        relative = Path(name)
        require(not relative.is_absolute() and '..' not in relative.parts and relative.parts[0] == 'data', 'Unsafe hash inventory path')
        require(name not in recorded and re.fullmatch('[0-9a-f]{64}', digest) is not None, 'Duplicate or malformed artifact hash')
        path = ROOT / relative
        require(path.is_file(), f'Missing artifact: {name}')
        same(hashlib.sha256(path.read_bytes()).hexdigest(), digest, f'Artifact checksum {name}')
        recorded.add(name)
    actual = {p.relative_to(ROOT).as_posix() for p in (ROOT / 'data').rglob('*') if p.is_file() and p.name != 'ARTIFACTS.sha256'}
    same(recorded, actual, 'Data inventory')


def verify_links() -> None:
    for source in [*ROOT.glob('*.md'), *(ROOT / 'docs').rglob('*.md')]:
        for target in re.findall(r'\[[^\]]+\]\(([^)]+)\)', source.read_text(encoding='utf-8')):
            target = target.strip('<>')
            url = urlsplit(target)
            if url.scheme or url.netloc:
                continue
            destination = (source.parent / unquote(url.path)).resolve() if url.path else source
            require(destination.exists(), f'Broken local link in {source.relative_to(ROOT)}: {target}')


def verify_pairs(selection: dict[str, Any], manifest: dict[str, Any], sources: dict[str, Any], index: dict[str, Any]) -> None:
    candidate, chash, cpath, cwer = sources[OPENTHAI]
    baseline, bhash, bpath, bwer = sources[TYPHOON]
    left, right = reconcile(candidate, baseline, manifest)
    prefix = 'fleurs-en' if selection['language'] == 'en' else selection['key']
    expected = {
        'cer': compare.compare_payloads(left, right, bootstrap_iterations=10000, seed=20260816),
        'wer': compare_wer({**cwer, 'summary': {**cwer['summary'], 'dataset_revision': manifest['dataset_revision']}},
                           {**bwer, 'summary': {**bwer['summary'], 'dataset_revision': manifest['dataset_revision']}},
                           bootstrap_iterations=10000, seed=20260816),
    }
    for metric in ('cer', 'wer'):
        filename = f'{prefix}-openthai-vs-typhoon-{metric}.json'
        payload, _ = read_json(ROOT / 'data/derived/comparisons' / filename)
        for key, value in expected[metric].items():
            same(payload.get(key), value, f'{filename} {key}')
        for key, value in [('candidate', OPENTHAI), ('baseline', TYPHOON), ('metric', metric),
                           ('candidate_model_revision', OPENTHAI_REVISION),
                           ('candidate_result_path', cpath.relative_to(ROOT).as_posix()), ('candidate_result_sha256', chash),
                           ('baseline_result_path', bpath.relative_to(ROOT).as_posix()), ('baseline_result_sha256', bhash)]:
            same(payload.get(key), value, f'{filename} {key}')
        note = payload['revision_reconciliation']
        same(note['candidate_recorded_revision'], candidate['summary'].get('dataset_revision'), 'Reconciliation candidate revision')
        same(note['baseline_recorded_revision'], baseline['summary'].get('dataset_revision'), 'Reconciliation baseline revision')
        same(note['historical_baseline_revision_unknown'], baseline['summary'].get('dataset_revision') is None, 'Historical revision limitation')
        same(note['manifest_revision'], manifest['dataset_revision'], 'Reconciliation manifest revision')
        same(note['audio_byte_identity_verified'], False, 'Audio identity limitation')
        entries = [entry for entry in index['comparisons'] if entry['file'] == filename]
        require(len(entries) == 1, f'{filename}: comparison index entry missing or duplicated')
        for key, value in entries[0].items():
            if key != 'file':
                same(payload.get(key), value, f'{filename} index {key}')


def main() -> None:
    # Cache identical character distances across validation and paired checks.
    distance = lru_cache(maxsize=30000)(scoring.edit_distance)
    scoring.edit_distance = compare.edit_distance = distance
    verify_hashes()
    verify_provenance()
    verify_environment()
    index, _ = read_json(ROOT / 'data/derived/comparisons/summary.json')
    same(index.get('pair_count'), 4, 'Paired selections')
    same(len(index['comparisons']), 8, 'Paired CER/WER artifacts')
    predictions = selected = 0
    expected_files, expected_raw = set(), set()
    for selection in SELECTIONS:
        print(f"Checking {selection['key']}: both models and paired CER/WER ...", flush=True)
        manifest = load_manifest(ROOT / 'data/manifests' / f"{selection['key']}.json", selection['dataset_key'])
        same(manifest['sample_count'], selection['count'], 'Manifest row count')
        same(manifest['seed'], 20260816, 'Manifest seed')
        same(manifest.get('dataset_revision'), DATASET_REVISIONS[selection['key']], 'Pinned manifest revision')
        selected += selection['count']
        if selection['language'] == 'en':
            indices = list(range(647))
            random.Random(20260816).shuffle(indices)
            same(manifest['indices'], indices[:100], 'English fixed random sample')
        sources = {}
        for model in (OPENTHAI, TYPHOON):
            raw_path, wer_path = paths_for(selection, model)
            expected_raw.add(raw_path.relative_to(ROOT).as_posix())
            raw, raw_hash = read_json(raw_path)
            wer, _ = read_json(wer_path)
            validate_run(raw, manifest, model, selection['language'])
            validate_wer(wer, raw_path, raw_hash, raw, manifest, model, selection['language'])
            sources[model] = (raw, raw_hash, raw_path, wer)
            predictions += len(raw['samples'])
            if selection['language'] == 'en' and model == TYPHOON:
                provenance = raw['selection_provenance']
                same(provenance['method'], 'first_100_rows_of_completed_647_row_run', 'Typhoon English subset method')
                same(provenance['parent_samples'], 647, 'Typhoon English parent count')
                require(re.fullmatch('[0-9a-f]{64}', provenance['parent_result_sha256']) is not None, 'Typhoon English parent hash')
        same(sources[OPENTHAI][3]['scoring_profile'], sources[TYPHOON][3]['scoring_profile'], 'Exact shared WER profile')
        same(sources[OPENTHAI][3]['scoring_profile_sha256'], sources[TYPHOON][3]['scoring_profile_sha256'], 'Exact shared WER profile hash')
        verify_pairs(selection, manifest, sources, index)
        prefix = 'fleurs-en' if selection['language'] == 'en' else selection['key']
        expected_files.update(f'{prefix}-openthai-vs-typhoon-{metric}.json' for metric in ('cer', 'wer'))
    actual_files = {p.name for p in (ROOT / 'data/derived/comparisons').glob('*.json') if p.name != 'summary.json'}
    same(actual_files, expected_files, 'Only the four declared model pairs')
    same(selected, 2691, 'Selected rows')
    same(predictions, 5382, 'Represented predictions')
    actual_raw = set()
    for folder in ('data/results', 'data/runs'):
        for path in (ROOT / folder).rglob('*.json'):
            payload, _ = read_json(path)
            if isinstance(payload.get('samples'), list) and isinstance(payload.get('summary'), dict):
                actual_raw.add(path.relative_to(ROOT).as_posix())
    same(actual_raw, expected_raw, 'Only eight declared inference runs')
    verify_links()
    print('Verified: 2 models, 3 source datasets, 4 selections, 2,691 selected rows, 8 runs / 5,382 predictions, exact profiles, paired CER/WER, hashes and links.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise SystemExit(f'Verification failed: {error}') from error

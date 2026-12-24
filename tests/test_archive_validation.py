"""Reject changes that would silently weaken a model-to-model comparison."""
from __future__ import annotations

import copy
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import verify_data as archive


def fixture(model: str = archive.OPENTHAI):
    rows = [{'position': 1, 'dataset_index': 7, 'reference': 'hello world',
             'hypothesis': 'hello world', 'duration_seconds': 1.0, 'latency_seconds': 0.2}]
    summary = {'model': model, 'dataset': 'google/fleurs', 'dataset_config': 'en_us',
               'dataset_split': 'test', 'dataset_revision': 'pinned-revision', 'language': 'en',
               'seed': 20260816, 'requested_samples': 1, 'successful_samples': 1, 'failed_samples': 0,
               'normalization': archive.scoring.NORMALIZATION, **archive.scoring.score_rows(rows)}
    manifest = {'dataset': 'google/fleurs', 'dataset_config': 'en_us', 'dataset_split': 'test',
                'dataset_revision': 'pinned-revision', 'sample_count': 1, 'seed': 20260816,
                'indices': [7], 'reference_sha256': [hashlib.sha256(b'hello world').hexdigest()]}
    return {'summary': summary, 'samples': rows}, manifest


class ArchiveValidationTests(unittest.TestCase):
    def test_complete_matching_source_is_accepted(self):
        payload, manifest = fixture()
        archive.validate_run(payload, manifest, archive.OPENTHAI, 'en')

    def test_model_identity_cannot_be_changed(self):
        payload, manifest = fixture()
        with self.assertRaisesRegex(ValueError, 'model'):
            archive.validate_run(payload, manifest, archive.TYPHOON, 'en')

    def test_reference_edit_is_rejected_even_when_summary_recomputed(self):
        payload, manifest = fixture()
        payload['samples'][0]['reference'] = 'another reference'
        payload['summary'].update(archive.scoring.score_rows(payload['samples']))
        with self.assertRaisesRegex(ValueError, 'reference hashes'):
            archive.validate_run(payload, manifest, archive.OPENTHAI, 'en')

    def test_failed_sample_is_never_silently_dropped(self):
        payload, manifest = fixture()
        payload['samples'][0]['error'] = 'request failed'
        with self.assertRaisesRegex(ValueError, 'Failed'):
            archive.validate_run(payload, manifest, archive.OPENTHAI, 'en')

    def test_supplied_accuracy_summary_is_not_trusted(self):
        payload, manifest = fixture()
        payload['summary']['normalized_cer'] = 0.5
        with self.assertRaisesRegex(ValueError, 'normalized_cer'):
            archive.validate_run(payload, manifest, archive.OPENTHAI, 'en')

    def test_new_model_must_record_dataset_pin(self):
        payload, manifest = fixture()
        payload['summary'].pop('dataset_revision')
        with self.assertRaisesRegex(ValueError, 'revision'):
            archive.validate_run(payload, manifest, archive.OPENTHAI, 'en')

    def test_unknown_historical_pin_only_changes_comparison_copy(self):
        candidate, manifest = fixture()
        baseline, _ = fixture(archive.TYPHOON)
        baseline['summary'].pop('dataset_revision')
        original = copy.deepcopy(baseline)
        _, compared = archive.reconcile(candidate, baseline, manifest)
        self.assertEqual(compared['summary']['dataset_revision'], 'pinned-revision')
        self.assertEqual(baseline, original)

    def test_reconciliation_rejects_conflicting_revision_and_duration(self):
        candidate, manifest = fixture()
        baseline, _ = fixture(archive.TYPHOON)
        baseline['summary']['dataset_revision'] = 'other-revision'
        with self.assertRaisesRegex(ValueError, 'Conflicting'):
            archive.reconcile(candidate, baseline, manifest)
        baseline['summary']['dataset_revision'] = manifest['dataset_revision']
        baseline['samples'][0]['duration_seconds'] = 0.5
        with self.assertRaisesRegex(ValueError, 'duration'):
            archive.reconcile(candidate, baseline, manifest)

    def test_hash_inventory_cannot_escape_data_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'data').mkdir()
            (root / 'outside.txt').write_text('not a data artifact')
            digest = hashlib.sha256(b'not a data artifact').hexdigest()
            (root / 'data/ARTIFACTS.sha256').write_text(f'{digest}  data/../outside.txt\n')
            with patch.object(archive, 'ROOT', root), self.assertRaisesRegex(ValueError, 'Unsafe'):
                archive.verify_hashes()


if __name__ == '__main__':
    unittest.main()

PYTHON ?= python3

.PHONY: test verify verify-wer
test:
	$(PYTHON) -m unittest discover -s tests -v

verify: test
	$(PYTHON) scripts/verify_data.py
	$(MAKE) verify-wer PYTHON="$(PYTHON)"
	$(PYTHON) scripts/render_results.py --check

verify-wer:
	$(PYTHON) benchmark/rescore_wer.py --input data/results/fleurs-th/typhoon-whisper-large-v3.json data/results/tvspeech/typhoon-whisper-large-v3.json data/results/lotusdis-1000/typhoon-whisper-large-v3.json --output-dir data/derived/wer-typhoon-thai --check
	$(PYTHON) benchmark/rescore_wer.py --language en --input data/runs/2026-12-24/fleurs-en-us/typhoon-whisper-large-v3.json --output-dir data/derived/wer-typhoon-english --check
	$(PYTHON) benchmark/rescore_wer.py --input data/runs/2026-12-24/openthai-2.1/fleurs-th.json data/runs/2026-12-24/openthai-2.1/tvspeech.json data/runs/2026-12-24/openthai-2.1/lotusdis-1000.json --output-dir data/derived/wer-openthai-thai --check
	$(PYTHON) benchmark/rescore_wer.py --language en --input data/runs/2026-12-24/openthai-2.1/fleurs-en-us.json --output-dir data/derived/wer-openthai-english --check
	$(PYTHON) scripts/validate_wer_jiwer.py --check

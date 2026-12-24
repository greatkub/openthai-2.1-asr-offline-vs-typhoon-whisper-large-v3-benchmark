# ตรวจซ้ำและทดลองด้วยตัวเอง

## ตรวจผลที่เผยแพร่โดยไม่ใช้ GPU

ใช้ Python 3.12 เพื่อให้ตรงกับ Unicode 15.0.0 ของโปรไฟล์ WER:

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements-wer.txt -r requirements-validation.txt
make verify PYTHON=.venv/bin/python
```

ตรวจ raw ทั้ง 8 ผล, 5,382 คำทำนาย, manifests, hashes, CER, WER, การจับคู่ 4 คู่ทั้ง CER/WER, bootstrap และตารางรายงาน โดยไม่โหลดเสียงหรือเรียกโมเดล JiWER ตรวจ word edit distance หลังตัดคำ ไม่ได้ตัดสินขอบเขตคำภาษาไทย

## คำนวณ WER ใหม่จากคำทำนายเดิม

เลือก output ใหม่เพื่อคงหลักฐานที่เผยแพร่ไว้:

```bash
.venv/bin/python benchmark/rescore_wer.py \
  --input data/results/fleurs-th/typhoon-whisper-large-v3.json \
          data/results/tvspeech/typhoon-whisper-large-v3.json \
          data/results/lotusdis-1000/typhoon-whisper-large-v3.json \
  --output-dir outputs/wer-typhoon-thai

.venv/bin/python benchmark/rescore_wer.py \
  --input data/runs/2026-12-24/openthai-2.1/fleurs-th.json \
          data/runs/2026-12-24/openthai-2.1/tvspeech.json \
          data/runs/2026-12-24/openthai-2.1/lotusdis-1000.json \
  --output-dir outputs/wer-openthai-thai

.venv/bin/python benchmark/rescore_wer.py --language en \
  --input data/runs/2026-12-24/fleurs-en-us/typhoon-whisper-large-v3.json \
  --output-dir outputs/wer-typhoon-english

.venv/bin/python benchmark/rescore_wer.py --language en \
  --input data/runs/2026-12-24/openthai-2.1/fleurs-en-us.json \
  --output-dir outputs/wer-openthai-english
```

การเปรียบเทียบใช้ source ที่เผยแพร่ ตรวจ reference และข้อจำกัด revision ตาม [provenance](data-provenance.md):

```bash
.venv/bin/python scripts/compare_openthai.py --output-dir outputs/comparisons
.venv/bin/python scripts/render_results.py --check
```

Output เดิมต้องใช้ `--check` เพื่อตรวจซ้ำ หรือเลือก directory ใหม่ ค่า default ไม่เขียนทับ หลักฐาน token และ S/D/I อยู่ใน JSON ของแต่ละโมเดล

## ทดลอง inference ใหม่

ต้องมี GPU/backend ที่รองรับ checkpoint และ endpoint `/v1/audio/transcriptions` ก่อน การตั้งค่า server ต้องใช้ greedy, `temperature=0`, language hint ที่ถูก และไม่ตัดคลิปยาวทิ้ง ดาวน์โหลด dependency ฝั่ง client แยกจากการตรวจผล:

```bash
.venv/bin/pip install -r requirements.txt
.venv/bin/python benchmark/run.py \
  --api-base http://127.0.0.1:8000/v1 \
  --model iapp/OpenThai2.1-ASR-Offline-20261212 \
  --dataset fleurs-en --language en \
  --manifest data/manifests/fleurs-en-us.json --samples 100 \
  --output outputs/new-run/openthai-english.json
```

ทำซ้ำอีกครั้งบน server ที่โหลด `typhoon-ai/typhoon-whisper-large-v3` โดยเปลี่ยน `--model` และชื่อ output ใช้ manifest เดียวกัน สำหรับภาษาไทยเลือกคู่ดังนี้:

| `--dataset` | `--language` | `--manifest` | คลิป |
|---|---|---|---:|
| `fleurs` | `th` | `data/manifests/fleurs-th.json` | 1,021 |
| `tvspeech` | `th` | `data/manifests/tvspeech.json` | 570 |
| `lotusdis` | `th` | `data/manifests/lotusdis-1000.json` | 1,000 |

เมื่อใช้ manifest ไม่ต้องระบุ `--samples`; runner ใช้จำนวนและ revision ใน manifest เอง ตรวจ reference ก่อนส่งเสียง เก็บทุกคลิปและปฏิเสธ paired comparison ที่มีคำขอล้มเหลว ไม่เลือกตัดคลิปที่ผิดออก

การรันใหม่ต้องบันทึก model revision, server image/library versions, dtype, chunking, hardware และโหลดร่วมด้วย เราสามารถทำซ้ำการคำนวณคะแนนจากข้อความเดิมได้ตรง แต่ไม่รับรองว่า inference บน runtime ใหม่จะให้คำทำนายเหมือนทุก byte โดยเฉพาะการรันไทยเก่าที่มีข้อจำกัดเรื่อง pin

Repo นี้ไม่มี server image หรือ model weights ให้ดาวน์โหลด ต้องใช้ distribution ที่เหมาะกับเครื่องและตรวจเงื่อนไขโมเดลต้นทาง [Notices](../THIRD_PARTY_NOTICES.md)

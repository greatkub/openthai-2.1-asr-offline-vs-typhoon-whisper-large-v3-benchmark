# OpenThai 2.1 ASR Offline vs Typhoon Whisper large-v3

Benchmark ถอดเสียง **ภาษาไทยและอังกฤษ** ของสองโมเดล โดยใช้เสียงชุดเดียวกันและสูตรคะแนนที่ตรึงไว้ พร้อมคำอธิบายว่าแต่ละชุดทดสอบช่วยตอบคำถามอะไร และข้อท้าทายที่พบจากผลจริง

| โมเดล | ชื่อ checkpoint เต็ม | แหล่งเผยแพร่ |
|---|---|---|
| OpenThai 2.1 | `iapp/OpenThai2.1-ASR-Offline-20261212` | [iApp Technology](https://huggingface.co/iapp/OpenThai2.1-ASR-Offline-20261212) |
| Typhoon | `typhoon-ai/typhoon-whisper-large-v3` | [Typhoon](https://huggingface.co/typhoon-ai/typhoon-whisper-large-v3) |

ใช้ผลคำทำนายที่บันทึกไว้แล้วมาจัดทำ repo นี้ คะแนนและคำทำนายเดิมยังอยู่ครบ [ผลเต็ม CER/WER](docs/results.md) · [แต่ละชุดทดสอบใช้ทำอะไร](docs/benchmarks-explained.md) · [ข้อท้าทายที่เจอ](docs/challenges.md)

## แต่ละชุดใช้ทดสอบอะไร

| ชุด | คลิป | ใช้ตอบคำถามอะไร | ขอบเขต |
|---|---:|---|---|
| FLEURS ไทย | 1,021 | ถอดเสียงคนอ่านประโยคไทยได้ดีแค่ไหน | ทั้ง test split; ยังไม่แทนเสียงประชุม |
| TVSpeech | 570 | รับมือเสียงวิดีโอไทย ชื่อเฉพาะ และศัพท์เฉพาะได้แค่ไหน | ทั้ง test split; เป็นอีกโดเมนจากเสียงอ่าน |
| [LOTUSDIS](docs/lotusdis-breakdown.md) | 1,000 | เสียงสนทนาจากไมค์ใกล้ปาก ไปถึงระยะ 2, 3 และ 10 เมตร รวมคนพูดซ้อน ทำให้ผลเปลี่ยนอย่างไร | 5 ป้ายไมค์; สุ่มบางส่วนของ test split; ถอดเสียงรายคลิป |
| FLEURS อังกฤษ | 100 | โมเดลไทยยังถอดเสียงอังกฤษเป็นอังกฤษได้หรือไม่ | ชุดเล็กแบบอ่านประโยค |

LOTUSDIS ชุดที่เลือกมีไมค์ใกล้ 403 คลิปและไมค์ไกล 597 คลิป แบ่งตามป้ายผู้พูดเป็นคนเดียว 728 คลิป, สองคน 222 คลิป และสามคน 50 คลิป [ดูระยะของแต่ละป้าย จำนวนจริง และผลแยกไมค์/ผู้พูด](docs/lotusdis-breakdown.md)

## ผล WER

**WER ต่ำกว่า = จำนวนการแก้คำที่น้อยกว่า** ไม่ใช่เปอร์เซ็นต์ประโยคที่ถูกทั้งหมด ควรเทียบโมเดลภายในชุดเดียวกัน

<!-- RESULTS:START -->
| ชุดทดสอบ | คลิป | OpenThai 2.1 WER ↓ | Typhoon WER ↓ |
|---|---|---|---|
| FLEURS ไทย | 1,021 | 16.053% | 16.620% |
| TVSpeech | 570 | 12.978% | 10.907% |
| LOTUSDIS | 1,000 | 41.667% | 59.735% |
| FLEURS อังกฤษ | 100 | 10.067% | 94.562% |

**3 แหล่งข้อมูล · 4 ชุดทดสอบ · 2 ภาษา · 2,691 คลิปที่เลือก · 8 ผลการรัน · 5,382 คำทำนาย** โดยใช้คลิปชุดเดียวกันทั้งสองโมเดล
<!-- RESULTS:END -->

OpenThai ได้ WER รวมต่ำกว่าใน LOTUSDIS และอังกฤษชุดนี้ ส่วน Typhoon ต่ำกว่าใน TVSpeech สำหรับ FLEURS ไทยผลต่าง WER ยังไม่ชัดเจนที่ช่วงความเชื่อมั่น 95% จึงควรเลือกตามชนิดเสียงและกลุ่มย่อย [ดู CER, S/D/I, ช่วงความเชื่อมั่น และเวลา](docs/results.md)

## ความเร็วและ log ที่เก็บไว้

มีเวลารายคลิปครบทั้ง **8 ผลการรัน / 5,382 คำทำนาย** ใน raw JSON พร้อมความยาวเสียง เวลาคำขอ median/p95 และ RTF ตัวเลขด้านล่างคือความยาวเสียงหารด้วยผลรวมเวลา HTTP requests หลัง warm-up; 10× realtime หมายถึงเสียง 60 วินาทีใช้เวลาคำขอประมาณ 6 วินาทีตามการวัดนี้

<!-- SPEED:START -->
| ชุดทดสอบ | OpenThai 2.1 · เท่า realtime ↑ | Typhoon · เท่า realtime ↑ |
|---|---|---|
| FLEURS ไทย | 31.27× | 8.39× |
| TVSpeech | 38.70× | 9.28× |
| LOTUSDIS | 11.46× | 5.01× |
| FLEURS อังกฤษ | 53.08× | 7.12× |
<!-- SPEED:END -->

ผลมาจากคำขอทีละคลิป ต่างช่วงเวลา และมีโหลดร่วม จึงควรอ่านเป็น **ความเร็วที่สังเกตได้** ควบคู่กับ WER/CER ยังไม่ใช่ผลทดสอบ concurrent users / streaming / SLA หรือการคุมตัวแปรเพื่อพิสูจน์ความเร็วของโมเดล

Client logs และ server logs บางรอบยังอยู่ในเครื่องต้นทาง ส่วน GPU utilization / VRAM / power แบบต่อเนื่องครบทุกชุดยังไม่มี [หลักฐานที่มีและวิธีอ่าน speed/log](docs/speed-and-logs.md) · [median/p95, RTF และเวลารวม](docs/results.md)

## สิ่งที่เรียนรู้จาก benchmark นี้

- **คะแนนรวมอาจซ่อนจุดอ่อน:** OpenThai ดีขึ้นใน LOTUSDIS โดยรวม แต่กลุ่มที่มีป้ายหลายผู้พูดยังยากและ WER สูงกว่า Typhoon
- **อังกฤษต้องตรวจจริง:** Typhoon มีตัวอักษรไทยใน 94 จาก 100 คำทำนายอังกฤษ ขณะที่ OpenThai ไม่มีในชุดนี้ แม้ส่ง `language=en` เหมือนกัน
- **ข้อความซ้ำทำให้ WER เกิน 100% ได้:** ทั้งสองโมเดลมีคลิป LOTUSDIS ที่ถอดซ้ำหลายครั้ง เราคงข้อผิดพลาดเหล่านี้ไว้ในคะแนนรวม
- **ภาษาไทยต้องนิยามคำก่อนวัด WER:** ใช้ PyThaiNLP `newmm` รุ่นและพจนานุกรมเดียวกัน ตัวเลขกับคำอ่านยังนับต่างกัน เช่น `34` กับ `สามสิบสี่`

[ข้อท้าทายพร้อมตัวอย่างจริง](docs/challenges.md) · [เข้าใจ CER/WER ด้วยตัวอย่างง่าย ๆ](docs/metrics-and-methodology.md)

## วิธีประเมินและข้อจำกัด

ใช้ CER เดิมและ WER ที่คำนวณจากข้อความจริง ตรึง normalization, Thai tokenizer และพจนานุกรม ใช้ `temperature=0`, greedy decoding และ language hint ตามชุดเสียง OpenThai รอบนี้จึงต่างจากการตั้งค่า beam-5 ที่ผู้พัฒนาแนะนำ

ผลเก่ากับผลใหม่ใช้ manifest เดียวกัน ตรวจลำดับ reference และความยาวตรงกัน แต่บาง revision ของการรัน Typhoon ภาษาไทยเดิมไม่ได้บันทึกไว้ เวลามาจากการรันต่างช่วงบนเครื่องที่มีโหลดร่วม [ที่มาและสิ่งที่ยืนยันได้](docs/data-provenance.md)

อังกฤษมีเพียง 100 คลิปแบบอ่านประโยค ส่วน LOTUSDIS วัดการถอดเสียงแต่ละคลิป ป้ายผู้พูดใช้วิเคราะห์ภายหลัง ผลนี้ยังไม่ครอบคลุมคุณภาพการแบ่งผู้พูดหรือ transcript ประชุมทั้งไฟล์

## ตรวจผลซ้ำได้โดยไม่ใช้ GPU

```bash
git clone https://github.com/greatkub/openthai-2.1-asr-offline-vs-typhoon-whisper-large-v3-benchmark.git
cd openthai-2.1-asr-offline-vs-typhoon-whisper-large-v3-benchmark
python3.12 -m venv .venv
.venv/bin/pip install -r requirements-wer.txt -r requirements-validation.txt
make verify PYTHON=.venv/bin/python
```

ตรวจ hashes, ชุดคลิป, สูตร CER/WER, การจับคู่, ช่วงความเชื่อมั่น, JiWER และตารางที่สร้างจาก JSON โดยไม่เรียกโมเดลหรือโหลดเสียง [วิธีคำนวณใหม่และทดลอง inference](docs/reproduce.md)

## โครงสร้าง repo

```text
benchmark/          ตัวรัน inference และสูตร CER/WER
scripts/            ตรวจข้อมูล คำนวณเปรียบเทียบ และสร้างตาราง
data/manifests/     คลิปที่เลือกและ checksum ของ reference
data/results/       ผล Typhoon ภาษาไทยเดิม
data/runs/          ผลอังกฤษและผล OpenThai ทั้งสี่ชุด
data/derived/       token, S/D/I, WER, กลุ่มย่อย และ paired comparisons
data/provenance/    source commit และบันทึกต้นทาง
docs/               คำอธิบาย ผลเต็ม และข้อท้าทาย
```

## แหล่งข้อมูลและสิทธิ์

โค้ดและเอกสารใช้ [MIT](LICENSE) ส่วน dataset ยังคงสิทธิ์ต้นทาง: FLEURS **CC BY 4.0**, LOTUSDIS **CC BY-SA 4.0**, TVSpeech **CC BY (ไม่ระบุรุ่นใน source card)** โมเดล OpenThai ใช้ **OpenThai Community License 1.1** แยกต่างหาก Repo นี้ไม่มีไฟล์เสียงหรือ model weights [Attribution และเงื่อนไขต้นทาง](THIRD_PARTY_NOTICES.md)

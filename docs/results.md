# ผล benchmark OpenThai 2.1 เทียบ Typhoon Whisper large-v3

| ชุดทดสอบ | คลิป | OpenThai 2.1 WER ↓ | Typhoon WER ↓ |
|---|---|---|---|
| FLEURS ไทย | 1,021 | 16.053% | 16.620% |
| TVSpeech | 570 | 12.978% | 10.907% |
| LOTUSDIS | 1,000 | 41.667% | 59.735% |
| FLEURS อังกฤษ | 100 | 10.067% | 94.562% |

**3 แหล่งข้อมูล · 4 ชุดทดสอบ · 2 ภาษา · 2,691 คลิปที่เลือก · 8 ผลการรัน · 5,382 คำทำนาย** โดยใช้คลิปชุดเดียวกันทั้งสองโมเดล

คำนวณจาก reference และคำทำนายที่เก็บไว้ด้วย metric เดียวกัน คะแนนต่ำกว่าหมายถึงข้อผิดพลาดน้อยกว่าในชุดนั้น ไม่ใช่เปอร์เซ็นต์ประโยคที่ถูกทั้งหมด

## WER และ normalized CER

| ชุด / โมเดล | WER | Normalized CER |
|---|---|---|
| FLEURS ไทย / OpenThai 2.1 | 16.053% | 7.965% |
| FLEURS ไทย / Typhoon | 16.620% | 9.201% |
| TVSpeech / OpenThai 2.1 | 12.978% | 7.200% |
| TVSpeech / Typhoon | 10.907% | 5.797% |
| LOTUSDIS / OpenThai 2.1 | 41.667% | 32.182% |
| LOTUSDIS / Typhoon | 59.735% | 49.223% |
| FLEURS อังกฤษ / OpenThai 2.1 | 10.067% | 5.735% |
| FLEURS อังกฤษ / Typhoon | 94.562% | 111.534% |

WER นับคำ ส่วน CER นับอักขระ ภาษาไทยใช้ PyThaiNLP `newmm` รุ่นและพจนานุกรมที่ตรึงไว้ [อ่านสูตรและตัวอย่าง](metrics-and-methodology.md)

## ความไม่แน่นอนของผลต่าง

ผลต่าง = Typhoon − OpenThai หน่วยจุดเปอร์เซ็นต์ ค่าบวกเข้าข้าง OpenThai ค่าลบเข้าข้าง Typhoon ช่วงที่คร่อมศูนย์ยังไม่ชี้ผลต่างชัดเจนตามวิธีนี้

| ชุด | Metric | ผลต่าง (จุด) | ช่วง 95% (จุด) | อ่านผล |
|---|---|---|---|---|
| FLEURS ไทย | Normalized CER | +1.235 | [+0.858, +1.624] | OpenThai ต่ำกว่า |
| FLEURS ไทย | WER | +0.567 | [-0.083, +1.226] | ผลต่างยังไม่ชัดเจน |
| TVSpeech | Normalized CER | -1.403 | [-1.902, -0.858] | Typhoon ต่ำกว่า |
| TVSpeech | WER | -2.070 | [-2.902, -1.153] | Typhoon ต่ำกว่า |
| LOTUSDIS | Normalized CER | +17.041 | [+6.928, +27.216] | OpenThai ต่ำกว่า |
| LOTUSDIS | WER | +18.068 | [+5.998, +29.800] | OpenThai ต่ำกว่า |
| FLEURS อังกฤษ | Normalized CER | +105.799 | [+89.899, +123.078] | OpenThai ต่ำกว่า |
| FLEURS อังกฤษ | WER | +84.494 | [+74.755, +95.840] | OpenThai ต่ำกว่า |

ใช้ paired bootstrap 10,000 ครั้ง seed `20260816` สุ่มคลิปเป็นคู่ คลิปอาจเกี่ยวข้องกันผ่านผู้พูด ห้องประชุม หรือไมโครโฟน ช่วงนี้ไม่ได้ปรับความสัมพันธ์ระดับ session และไม่ใช่หลักประกันกับข้อมูลใหม่

## LOTUSDIS: ดูกลุ่มย่อยก่อนสรุป

ใช้ label ในข้อมูลเพื่ออธิบายผลหลังถอดเสียง ไม่ได้ส่งให้โมเดล กลุ่มมีเนื้อหาและจำนวนต่างกัน จึงใช้พิสูจน์เหตุและผลจากชนิดไมค์หรือเสียงซ้อนไม่ได้ [ดูองค์ประกอบ 1,000 คลิป ความหมายป้ายไมค์ และระยะ](lotusdis-breakdown.md)

| กลุ่ม | คลิป | OpenThai WER | Typhoon WER |
|---|---|---|---|
| ผู้พูด: `overlap` | 272 | 81.914% | 75.079% |
| ผู้พูด: `single_speaker` | 728 | 25.247% | 53.475% |
| ไมค์: `bt10m` | 197 | 78.332% | 92.182% |
| ไมค์: `bt3m` | 196 | 68.000% | 93.440% |
| ไมค์: `con123` | 206 | 15.889% | 41.399% |
| ไมค์: `jbl` | 204 | 21.726% | 41.757% |
| ไมค์: `lav123` | 197 | 25.596% | 31.130% |

`overlap` คือ `speaker_id` ที่มี `&` ตามป้ายในข้อมูล ผลรวมที่ดีขึ้นอาจซ่อนกลุ่มที่ยังยากหรือแย่ลง [ดูตัวอย่างข้อท้าทายจริง](challenges.md)

## S / D / I ที่ประกอบเป็น WER

| ชุด / โมเดล | คำ reference | แทนคำ S | ขาดคำ D | เพิ่มคำ I |
|---|---|---|---|---|
| FLEURS ไทย / OpenThai 2.1 | 26,624 | 2,182 | 553 | 1,539 |
| FLEURS ไทย / Typhoon | 26,624 | 2,372 | 278 | 1,775 |
| TVSpeech / OpenThai 2.1 | 36,563 | 2,764 | 868 | 1,113 |
| TVSpeech / Typhoon | 36,563 | 2,281 | 589 | 1,118 |
| LOTUSDIS / OpenThai 2.1 | 6,564 | 1,407 | 427 | 901 |
| LOTUSDIS / Typhoon | 6,564 | 2,038 | 1,272 | 611 |
| FLEURS อังกฤษ / OpenThai 2.1 | 2,225 | 140 | 17 | 67 |
| FLEURS อังกฤษ / Typhoon | 2,225 | 538 | 1,371 | 195 |

## การถอดเสียงอังกฤษ

ในอังกฤษ 100 คลิป พบตัวอักษรไทยในคำทำนาย Typhoon **94/100** และ OpenThai **0/100** ทั้งที่ส่ง `language=en` และ reference ไม่มีตัวอักษรไทย เป็นข้อสังเกตของ checkpoint/backend ที่บันทึกไว้ ไม่ใช่ข้อสรุปสำหรับทุก runtime

อังกฤษชุดนี้เป็นเสียงอ่านเพียง 100 คลิป ยังไม่ครอบคลุมประชุม สำเนียงทุกกลุ่ม หรือการสลับไทย–อังกฤษ

## เวลาที่สังเกตได้

เก็บเวลารายคลิปครบทั้ง 8 ผลการรัน รวม 5,382 คำทำนาย ค่า median/p95 ด้านล่างเป็นเวลาของ HTTP request หนึ่งคลิปหลัง warm-up ไม่ใช่ latency ของการแสดงคำแรกหรือการสตรีมเสียง

| ชุด / โมเดล | Median ต่อคลิป (วินาที) | p95 ต่อคลิป (วินาที) |
|---|---|---|
| FLEURS ไทย / OpenThai 2.1 | 0.362 | 0.615 |
| FLEURS ไทย / Typhoon | 1.367 | 2.435 |
| TVSpeech / OpenThai 2.1 | 0.630 | 0.889 |
| TVSpeech / Typhoon | 2.677 | 3.919 |
| LOTUSDIS / OpenThai 2.1 | 0.141 | 0.206 |
| LOTUSDIS / Typhoon | 0.300 | 0.598 |
| FLEURS อังกฤษ / OpenThai 2.1 | 0.185 | 0.228 |
| FLEURS อังกฤษ / Typhoon | 1.036 | 5.174 |

### เวลาและความเร็วจากผลรวมทั้งชุด

`RTF = ผลรวมเวลาคำขอ / ผลรวมความยาวเสียง` ส่วนเท่า realtime เป็นส่วนกลับ เช่น RTF 0.1 คือถอดเสียงได้ 10× realtime ตามเวลาคำขอที่บันทึกไว้

| ชุด / โมเดล | เสียงรวม (นาที) | เวลา API รวม (วินาที) | RTF ↓ | เท่า realtime ↑ |
|---|---|---|---|---|
| FLEURS ไทย / OpenThai 2.1 | 205.31 | 393.99 | 0.0320 | 31.27× |
| FLEURS ไทย / Typhoon | 205.31 | 1468.88 | 0.1192 | 8.39× |
| TVSpeech / OpenThai 2.1 | 225.25 | 349.23 | 0.0258 | 38.70× |
| TVSpeech / Typhoon | 225.25 | 1456.64 | 0.1078 | 9.28× |
| LOTUSDIS / OpenThai 2.1 | 28.57 | 149.58 | 0.0873 | 11.46× |
| LOTUSDIS / Typhoon | 28.57 | 341.93 | 0.1995 | 5.01× |
| FLEURS อังกฤษ / OpenThai 2.1 | 16.79 | 18.98 | 0.0188 | 53.08× |
| FLEURS อังกฤษ / Typhoon | 16.79 | 141.50 | 0.1405 | 7.12× |

เวลา API รวมเป็นผลรวมเวลาคำขอ ไม่รวม warm-up, ดาวน์โหลดเสียง, โหลดโมเดล, scoring หรือเวลาทั้งหมดของงาน ชื่อ field `audio_seconds_per_wall_second` ใช้ตัวหารนี้ จึงไม่ใช่อัตราจาก stopwatch ตลอดทั้ง suite

เป็นคำขอเรียงทีละคลิปหลัง warm-up ผลเก่ากับผลใหม่รันต่างเวลาและมีโหลดร่วมบนเครื่อง จึงไม่ใช่การคุมตัวแปรเพื่อพิสูจน์ความเร็ว หรือการวัด concurrent users / streaming / SLA

Raw JSON และ timing เผยแพร่ใน repo ส่วน client/server stdout logs บางส่วนเก็บอยู่ในเครื่องต้นทาง ไม่ได้รวมใน repo นี้ และยังไม่มี continuous GPU utilization / VRAM / power monitoring ครบทั้งชุด [ดูชนิดหลักฐาน สูตร และขอบเขตของ log](speed-and-logs.md)

## หลักฐานรายคลิป

คัดจากการรันที่มีอยู่แล้ว ไม่ได้รัน inference ใหม่ตอนสร้าง repo นี้ [ที่มาและข้อจำกัด](data-provenance.md) · [วิธีตรวจสอบ](reproduce.md)

- [FLEURS ไทย / OpenThai 2.1](../data/runs/2026-12-24/openthai-2.1/fleurs-th.json) — SHA-256 `f399b21d77c4c203c514b65a4e92f6ea292ddbaa5f9e25fb300e276dbddd8198`
- [FLEURS ไทย / Typhoon](../data/results/fleurs-th/typhoon-whisper-large-v3.json) — SHA-256 `1d7c46a7400638d5c40dc46e05a3b085293f61e708cdb7cf1c542cc402348858`
- [TVSpeech / OpenThai 2.1](../data/runs/2026-12-24/openthai-2.1/tvspeech.json) — SHA-256 `494173b7aebadd7b3d9843f27270fd8c5563d3cb903371e1a632931ff46909f1`
- [TVSpeech / Typhoon](../data/results/tvspeech/typhoon-whisper-large-v3.json) — SHA-256 `ec2f636629640c8a9a9ad6e076e2817ad31a181ce22e1da3f83fcd0f3513c3ed`
- [LOTUSDIS / OpenThai 2.1](../data/runs/2026-12-24/openthai-2.1/lotusdis-1000.json) — SHA-256 `70fef6b4d5f125702df4c7edea195af2ff0f1598286b6df2cb785594e5cd9adc`
- [LOTUSDIS / Typhoon](../data/results/lotusdis-1000/typhoon-whisper-large-v3.json) — SHA-256 `e676036333f2f84117d52ebf77faf05be060c8a858d79c98b0859624ce022ab7`
- [FLEURS อังกฤษ / OpenThai 2.1](../data/runs/2026-12-24/openthai-2.1/fleurs-en-us.json) — SHA-256 `eafb6be6eecd097e6b4fe11aa15bc9a137f5281538cd3541e951ce90413d7e90`
- [FLEURS อังกฤษ / Typhoon](../data/runs/2026-12-24/fleurs-en-us/typhoon-whisper-large-v3.json) — SHA-256 `41fa49b0c6ebe73cc86c7b6bb2f0802f4147660eb08ee10bc6a7e889a44dcadf`

- [ดัชนีเปรียบเทียบ CER/WER](../data/derived/comparisons/summary.json)
- [ตรวจ edit distance ด้วย JiWER](../data/derived/wer-validation.json)
- [SHA-256 ของไฟล์ข้อมูล](../data/ARTIFACTS.sha256)

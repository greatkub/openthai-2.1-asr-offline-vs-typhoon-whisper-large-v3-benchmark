# ที่มาของข้อมูลและสิ่งที่ยืนยันได้

Repo นี้คัดผลเฉพาะสองโมเดลจาก [benchmark ต้นทาง](https://github.com/greatkub/typhoon-whisper-large-v3-benchmark/tree/c8407b63d0b26cba7195f09d5062061280d58cec) ที่ commit `c8407b63d0b26cba7195f09d5062061280d58cec` โดยไม่รัน inference เพิ่มหรือแก้คำทำนายเพื่อเปลี่ยนคะแนน

มี **3 แหล่งข้อมูล / 4 ชุดเลือก / 2,691 คลิป** แต่ละโมเดลมีผลครบทุกชุด จึงมี 8 ผลการรันที่นำเสนอ รวม 5,382 คำทำนาย ไม่รวม warm-up และ pilot คลิปไม่จำเป็นต้องเป็นผู้พูดหรือการประชุมที่เป็นอิสระต่อกัน

## ชุดเลือกที่คงไว้

| ชุด | จำนวนที่ใช้ / upstream test | Manifest | Dataset revision |
|---|---|---|---|
| FLEURS ไทย | 1,021 / 1,021 | [fleurs-th.json](../data/manifests/fleurs-th.json) | `70bb2e84b976b7e960aa89f1c648e09c59f894dd` |
| TVSpeech | 570 / 570 | [tvspeech.json](../data/manifests/tvspeech.json) | `b5cca17eb2933e96badabb96531545ed1f1bc318` |
| LOTUSDIS | 1,000 / 27,580 | [lotusdis-1000.json](../data/manifests/lotusdis-1000.json) | `45145d7ca2286498a31958b35628ab3c1969f808` |
| FLEURS อังกฤษ | 100 / 647 | [fleurs-en-us.json](../data/manifests/fleurs-en-us.json) | `70bb2e84b976b7e960aa89f1c648e09c59f894dd` |

Manifest เก็บ indices ตามลำดับ, seed `20260816` และ SHA-256 ของ reference การสุ่มส่วนย่อยทำก่อนวัดผลตาม manifest เดิม

## หลักฐานของสองโมเดล

- Typhoon ภาษาไทย: ผลเดิมอยู่ใน `data/results/{fleurs-th,tvspeech,lotusdis-1000}/typhoon-whisper-large-v3.json` การรันเก่าไม่ได้บันทึก model/dataset revision ทุกส่วน revision ที่กู้จาก cache ภายหลังจึงไม่ใช่หลักฐานว่าเคยตรึงไว้ตอนรัน
- Typhoon อังกฤษ: 100 คำทำนายแรกตามลำดับสุ่มจากการรัน 647 คลิปที่ทำเสร็จแล้ว คำทำนายและเวลาไม่เปลี่ยน `selection_provenance` ใน [raw JSON](../data/runs/2026-12-24/fleurs-en-us/typhoon-whisper-large-v3.json) เก็บ hash ของ parent และวิธีเลือก parent เต็มไม่ได้รวมใน repo นี้ Model revision อังกฤษที่บันทึกไว้คือ `748e8a418697d5920e62bced10590072dce90da5`
- OpenThai: รันครบทั้งสี่ชุดวันที่ 24 ธ.ค. 2026 ตรึง model revision `dc71e78f9f5b7e216bae785a13dab3f11266dda7` ไม่มีคลิปที่ล้มเหลว [Environment](../data/runs/2026-12-24/openthai-2.1/environment.json) · [Execution status](../data/runs/2026-12-24/openthai-2.1/execution-status.json)

ไฟล์ raw, manifest และ derived OpenThai ที่คัดมาคง byte ตรงกับต้นทาง ส่วนดัชนีเปรียบเทียบคัดเฉพาะคู่ OpenThai/Typhoon และดัชนี WER ของ Typhoon สร้างใหม่จาก raw เดิม [Source commit และ hash ของไฟล์ที่คัด](../data/provenance/source.json)

บันทึกอังกฤษต้นฉบับเก็บไว้ที่ [english-original/environment.json](../data/provenance/english-original/environment.json) โดยไม่แก้ประวัติไฟล์ บันทึกนั้นมีบริบทของโมเดลเปรียบเทียบเก่าอีกตัว แต่ไม่มีคำทำนายหรือคะแนนของโมเดลนั้นในชุดเปรียบเทียบของ repo นี้

## จับคู่ได้แค่ไหน

ตรวจ indices, ลำดับ, reference hash, ความยาวเสียง และ metadata ที่เกี่ยวข้องตรงกัน ผลใหม่ใช้ dataset revision ตาม manifest ส่วน Typhoon ไทยที่ไม่เคยบันทึก revision ใช้ revision ร่วมเฉพาะสำเนาชั่วคราวตอนคำนวณคู่เปรียบเทียบ metadata ทุกคู่ระบุข้อจำกัดนี้ไว้

การตรงกันของ reference/indices/ความยาว **ไม่พิสูจน์ว่า audio bytes ของการรันเก่าเหมือนกันทุก byte** และไม่ทำให้การรันเก่ากลายเป็นการตรึง revision ย้อนหลัง

## Runtime และ decoding

OpenThai และอังกฤษที่เพิ่มใหม่ใช้ NVIDIA GB10 / DGX Spark, vLLM `0.21.0+2325b6f0.dev`, Python 3.12.3 ใน server, bfloat16 และ image ID ที่บันทึกใน environment คำขอใช้ `temperature=0` กับภาษา `th`/`en` โดย vLLM ใช้ greedy

OpenThai server ใช้ `--generation-config auto` แต่ vLLM build นี้ไม่รับ `num_beams=5` และ `no_repeat_ngram_size=16` มาเป็น sampling parameters จึงไม่ใช่การทำซ้ำผล Transformers beam-5 ของผู้พัฒนา โมเดลส่งเสียงเต็มคลิป; server แบ่งที่ 30 วินาที overlap 1 วินาที [pilot คลิป 46.56 วินาที](../data/runs/2026-12-24/openthai-2.1/diagnostics.json) ไม่รวมในคะแนนหลัก

WER ใช้ Python 3.12 / Unicode 15.0.0; inference client รุ่นที่ใช้บันทึกไว้แยกต่างหาก CER/WER scorer ต้นฉบับไม่ได้เปลี่ยนเพื่อ repo ใหม่นี้ เวลาแต่ละรุ่นมาจากการรันคนละช่วงบน shared host จึงเป็นเวลาเชิงสังเกต

## หลักฐานความเร็วและ log

Raw JSON ทั้ง 8 ผลการรันเผยแพร่เวลา `latency_seconds` และ `duration_seconds` รายคลิปครบ 5,382 คำทำนาย พร้อม summary median/p95, เวลาคำขอรวม, RTF และเท่า realtime ตารางความเร็วสร้างจากค่าเหล่านี้โดยคงผลต้นฉบับไว้ [ผลเวลา](results.md)

Client stdout logs ของ OpenThai ทั้งสี่ชุด และ logs ของ Typhoon บางชุดยังอยู่ใน workspace ต้นทางนอก repo สาธารณะ Server log อังกฤษของ Typhoon เป็นบริบท parent run 647 คลิป ส่วนผลที่เผยแพร่มี 100 คลิปตาม provenance เดิม OpenThai มี metrics snapshots ก่อน/หลัง pilot คลิปยาว แต่ไม่ได้เป็น continuous monitoring ของทั้ง benchmark

ยังไม่พบ GPU utilization / VRAM / power logs แบบต่อเนื่องครบทั้งชุด Server token throughput และ GPU KV-cache usage ที่มีบางช่วงใช้แทน audio throughput หรือ GPU utilization ไม่ได้ [รายการหลักฐานที่มีและข้อจำกัด](speed-and-logs.md)

## การแจกจ่าย

มีเฉพาะข้อความอ้างอิง คำทำนาย metric metadata และโค้ด ไม่มีไฟล์เสียงหรือ weights Dataset ยังคง license ต้นทาง [Third-party notices](../THIRD_PARTY_NOTICES.md) · [ตรวจ hash ทุกไฟล์ข้อมูล](../data/ARTIFACTS.sha256)

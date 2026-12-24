# เราเก็บข้อมูลความเร็วและ log อะไรไว้บ้าง

มีข้อมูลเวลาใน raw JSON ที่เผยแพร่ครบ **8 ผลการรัน / 5,382 คำทำนาย** ของ OpenThai 2.1 และ Typhoon Whisper large-v3 โดยแต่ละแถวมีทั้งความยาวเสียงและเวลาคำขอ จึงตรวจและคำนวณตัวเลขความเร็วซ้ำได้จากไฟล์ใน repo นี้ [ตารางเวลาที่สังเกตได้](results.md)

## ข้อมูลเวลาที่อยู่ใน public repo

| ตำแหน่ง / field | หมายถึงอะไร |
|---|---|
| `samples[].duration_seconds` | ความยาวเสียงของคลิป หน่วยวินาที |
| `samples[].latency_seconds` | เวลาที่ client รอ HTTP transcription request ของคลิปนั้น หน่วยวินาที |
| `summary.total_audio_seconds` | ผลรวมความยาวเสียงของแถวที่นำเสนอ |
| `summary.total_request_seconds` | ผลรวม `latency_seconds` ของแถวที่นำเสนอ |
| `summary.latency_p50_seconds` | Median ของเวลาคำขอรายคลิป |
| `summary.latency_p95_seconds` | ค่าเปอร์เซ็นไทล์ 95 ของเวลาคำขอรายคลิปในชุดที่บันทึก |
| `summary.real_time_factor` | RTF = ผลรวมเวลาคำขอ ÷ ผลรวมความยาวเสียง; ต่ำกว่าเร็วกว่า |
| `summary.audio_seconds_per_wall_second` | ความยาวเสียงสะสม ÷ เวลาคำขอสะสม; เป็นค่ากลับของ RTF |

ตัวอย่าง raw ที่เปิดตรวจได้: [OpenThai / LOTUSDIS](../data/runs/2026-12-24/openthai-2.1/lotusdis-1000.json), [Typhoon / LOTUSDIS](../data/results/lotusdis-1000/typhoon-whisper-large-v3.json), [OpenThai / อังกฤษ](../data/runs/2026-12-24/openthai-2.1/fleurs-en-us.json) และ [Typhoon / อังกฤษ](../data/runs/2026-12-24/fleurs-en-us/typhoon-whisper-large-v3.json) [รายงานผล](results.md) เชื่อม raw ครบทั้งแปดผล

## อ่าน p50, p95 และ RTF ให้ถูกหน่วย

p50/p95 บอกการกระจายเวลาของ **หนึ่งคลิปต่อหนึ่งคำขอ** จึงขึ้นกับความยาวและเนื้อหาคลิปด้วย คลิปเสียงสั้นอาจมี latency ต่ำ แม้ใช้เวลาเป็นสัดส่วนต่อเสียงมากกว่าชุดคลิปยาว การเปรียบเทียบโมเดลควรใช้ชุดคลิปเดียวกัน

ตัวอย่างสมมติ: เสียงรวม 60 วินาที ใช้เวลาคำขอรวม 6 วินาที จะได้ RTF `0.10` และความเร็วเสียง `10× real time` หมายถึงประมวลผลเสียงสะสมได้ 10 วินาทีต่อเวลาคำขอ 1 วินาที ตัวเลขนี้ไม่ได้หมายถึงรองรับผู้ใช้พร้อมกัน 10 คน

ค่า RTF รวมคำนวณจาก **ผลรวมเวลา ÷ ผลรวมความยาวเสียง** ไม่ใช่ค่าเฉลี่ย RTF รายคลิป เช่นเดียวกัน ความเร็วเสียงรวมไม่ใช่ค่าเฉลี่ยความเร็วของแต่ละคลิป

## จับเวลาส่วนไหนของงาน

Runner ส่งคำขอเรียงทีละคลิป ใช้ `time.perf_counter()` รอบ HTTP POST ไปยัง `/v1/audio/transcriptions` จึงรวมเวลาส่งข้อมูล รอ server และรับคำตอบตามที่ client สังเกตได้ ไม่ใช่เวลา GPU kernel หรือ decoder เพียงอย่างเดียว [โค้ด runner](../benchmark/run.py)

คำขอ warm-up ถูกแยกออกจากแถวที่บันทึก และไม่รวมใน summary timing `total_request_seconds` จึงเป็นผลรวมเวลาของคำขอที่วัด **ไม่ใช่เวลาจบงานทั้งหมด** ตั้งแต่เริ่มดาวน์โหลด dataset โหลดโมเดล เตรียมไฟล์ ไปจนถึงคำนวณคะแนน ช่อง `audio_seconds_per_wall_second` ใน JSON ใช้ผลรวมเวลาคำขอนี้เป็นตัวหาร แม้ชื่อ field จะมีคำว่า `wall`

## Log ที่ยังเก็บไว้ในเครื่องต้นทาง

นอกจาก JSON ยังมีไฟล์ด้านล่างใน workspace ที่ใช้ทดลอง Path เหล่านี้อ้างจาก **workspace แม่ที่มี repo benchmark ต้นทางอยู่** ไม่ใช่ไฟล์ที่ได้เมื่อ clone repo สาธารณะนี้ และยังไม่ได้เผยแพร่ไฟล์ log เหล่านี้ใน repo นี้

| ประเภท | ตัวอย่าง path ภายใน workspace ต้นทาง | ใช้ยืนยันอะไรได้ |
|---|---|---|
| Client stdout ของ OpenThai | `typhoon-whisper-large-v3-benchmark/outputs/openthai/{fleurs-th,tvspeech,lotusdis-1000,fleurs-en-us}.log` | Progress ครบแต่ละชุดและ summary timing ตอนจบ |
| Client stdout ของ Typhoon ภาษาไทยบางชุด | `benchmark/results/lotusdis-typhoon-1000.log`, `benchmark/results/tvspeech-typhoon-whisper-large-v3-full.log` | Progress และ summary timing ของชุดที่ระบุ |
| Client stdout ของ Typhoon อังกฤษ | `typhoon-whisper-large-v3-benchmark/outputs/english/typhoon.log` | การรัน parent อังกฤษ 647 คลิปที่ทำเสร็จแล้ว |
| Server log ของรอบ Typhoon อังกฤษ | `typhoon-whisper-large-v3-benchmark/outputs/english/typhoon-tor-english-20261224-server.log` | vLLM token throughput, running/waiting requests และ KV-cache usage ที่รายงานเป็นช่วง ๆ |
| OpenThai server-metrics snapshots | `typhoon-whisper-large-v3-benchmark/outputs/openthai/metrics-before-long.txt`, `metrics-after-long.txt` ใน directory เดียวกัน | สถานะก่อน/หลัง pilot คลิปยาว ใช้ประกอบการตรวจ chunking |

ผล Typhoon อังกฤษที่เผยแพร่มีเฉพาะ **100 แถวแรกตามลำดับสุ่มของ parent 647 คลิป** โดยคงคำทำนายและเวลารายคลิปเดิมไว้ Client log ของ parent จึงมีขอบเขตกว้างกว่า 100 แถวที่นำเสนอ และ server log ที่เก็บไม่ได้สร้างใหม่เป็น log เฉพาะ 100 แถว อย่านำ summary เวลาของ parent ทั้งชุดมาแทน summary ของชุด 100 คลิป [รายละเอียดการเลือกและ provenance](data-provenance.md)

ไฟล์ stdout/server เป็นหลักฐานเสริมของบางรอบ **ไม่ได้มี server log ครบทั้งแปดผลการรัน** ส่วน JSON รายคลิปที่เผยแพร่เป็นหลักฐานเวลาที่ตรงกับชุดผลใน repo นี้โดยตรง

## สิ่งที่ข้อมูลเหล่านี้ยังตอบไม่ได้

- vLLM **tokens/s** วัด token throughput ของระบบ ไม่ใช่จำนวนวินาทีเสียงที่ประมวลผลต่อวินาที และไม่ควรใช้แทน audio speed จาก RTF
- **GPU KV-cache usage** เป็นการใช้ cache ตามที่ vLLM รายงาน ไม่ใช่ GPU compute utilization และไม่ใช่ VRAM ทั้งหมด
- OpenThai มี metrics snapshots ของ pilot คลิปยาว แต่ไม่ได้เป็น time series ต่อเนื่องตลอด benchmark ทั้งสี่ชุด และ pilot ไม่รวมในคะแนนหลัก [Diagnostics](../data/runs/2026-12-24/openthai-2.1/diagnostics.json)
- หลักฐาน benchmark ที่ตรวจรอบนี้ยังไม่มี continuous GPU utilization, VRAM และ power log ที่ครบและจับคู่กับทุกผลการรัน จึงยังรายงาน peak VRAM หรือพลังงานต่อชั่วโมงเสียงอย่างน่าเชื่อถือจากไฟล์ชุดนี้ไม่ได้

เครื่องมีบริการอื่นทำงานร่วม ผลเดิมกับผลใหม่มาจากต่างวัน/โหลด และการรัน Typhoon ไทยเก่าไม่ได้บันทึก immutable model revision กับ runtime ครบ การนำเวลามารายงานจึงควรเรียกว่า **เวลาที่สังเกตได้ภายใต้เงื่อนไขการรันที่บันทึกไว้** ยังไม่ใช่การทดลองคุมตัวแปรเพื่อพิสูจน์ความเร็วของโมเดล หรือการทดสอบ concurrent users, streaming latency และ SLA

[Environment ของ OpenThai](../data/runs/2026-12-24/openthai-2.1/environment.json) · [บันทึกอังกฤษต้นทาง](../data/provenance/english-original/environment.json) · [ที่มาและข้อจำกัด](data-provenance.md) · [วิธีตรวจและคำนวณซ้ำ](reproduce.md)

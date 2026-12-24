#!/usr/bin/env python3
"""Render the two-model educational report from saved measurements only."""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
import statistics

ROOT = Path(__file__).resolve().parents[1]
MODELS = [('OpenThai 2.1', 'iapp/OpenThai2.1-ASR-Offline-20261212', 'openthai-2.1-asr-offline', 'openthai'),
          ('Typhoon', 'typhoon-ai/typhoon-whisper-large-v3', 'typhoon-whisper-large-v3', 'typhoon')]
CASES = [('FLEURS ไทย', 'fleurs-th', 'fleurs-th', 'th', 1021), ('TVSpeech', 'tvspeech', 'tvspeech', 'th', 570),
         ('LOTUSDIS', 'lotusdis-1000', 'lotusdis-1000', 'th', 1000), ('FLEURS อังกฤษ', 'fleurs-en-us', 'fleurs-en', 'en', 100)]
START, END = '<!-- RESULTS:START -->', '<!-- RESULTS:END -->'
SPEED_START, SPEED_END = '<!-- SPEED:START -->', '<!-- SPEED:END -->'
MICROPHONES = [
    ('lav123', 'Lavalier / ไมค์หนีบปก', 'ประมาณ 12–15 ซม.', 'near'),
    ('con123', 'Condenser / ไมค์คอนเดนเซอร์', 'ประมาณ 0.5 เมตร*', 'near'),
    ('jbl', 'อุปกรณ์ JBL บนโต๊ะ', 'ประมาณ 2 เมตร', 'far'),
    ('bt3m', 'Bluetooth speakerphone', '3 เมตร', 'far'),
    ('bt10m', 'Bluetooth speakerphone', '10 เมตร', 'far'),
]


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def table(headers, rows):
    return '\n'.join(['| ' + ' | '.join(headers) + ' |', '|' + '---|' * len(headers)] +
                     ['| ' + ' | '.join(str(v) for v in row) + ' |' for row in rows])


def render_lotusdis(lookup):
    candidate, raw = lookup['lotusdis-1000', 'OpenThai 2.1']
    baseline = lookup['lotusdis-1000', 'Typhoon'][0]
    rows = raw['samples']
    expected_mics = {mic for mic, *_ in MICROPHONES}
    if len(rows) != 1000 or {row['mic'] for row in rows} != expected_mics:
        raise ValueError('LOTUSDIS breakdown requires the complete five-microphone selection')
    speaker_counts = Counter(len(row['speaker_id'].split('&')) for row in rows)
    if set(speaker_counts) != {1, 2, 3}:
        raise ValueError('Unexpected LOTUSDIS speaker-count label')
    speakers = {speaker for row in rows for speaker in row['speaker_id'].split('&')}
    total_seconds = math.fsum(row['duration_seconds'] for row in rows)
    minutes, seconds = divmod(total_seconds, 60)
    text = ['# เจาะ LOTUSDIS: 1,000 คลิปของเราประกอบด้วยอะไร', '',
            'LOTUSDIS ออกแบบให้มีเสียงสนทนาจากไมค์ใกล้และไกล จึงควรอ่านป้ายไมค์และกลุ่มผู้พูดประกอบคะแนนรวม หน้านี้นับจาก 1,000 แถวที่อยู่ใน manifest เดิม ไม่ได้สุ่มใหม่หรือรันโมเดลเพิ่ม', '',
            '## ป้ายไมค์หมายถึงระยะเท่าไร', '',
            'ระยะด้านล่างอ้างอิง [official LOTUSDIS repository: Device layout & splits](https://github.com/CAI-NECTEC/LOTUSDIS#device-layout--splits) เป็นระยะโดยประมาณของการจัดวางอุปกรณ์ ไม่ใช่ค่าที่วัดแยกทุกคลิปใน raw JSON ของเรา', '',
            table(['ป้ายในข้อมูล', 'อุปกรณ์', 'ระยะจากผู้พูดโดยประมาณ', 'กลุ่ม'],
                  [(f'`{mic}`', device, distance, 'ใกล้ / near-field' if zone == 'near' else 'ไกล / far-field')
                   for mic, device, distance, zone in MICROPHONES]), '',
            '*เอกสารต้นทางมีความต่างกัน: README ทางการระบุ condenser ประมาณ 0.5 เมตร แต่ [paper §3.2](https://arxiv.org/html/2509.18722v1#S3.SS2) เขียนรวม lavalier/condenser ว่า 12–15 ซม. เราจึงแสดง 0.5 เมตรตาม README พร้อมหมายเหตุ ไม่ถือว่าเป็นระยะที่ยืนยันจาก metadata รายคลิป', '',
            'Paper อธิบายอุปกรณ์จริง 9 ตัว แต่ข้อมูลที่เราใช้มี 5 ป้ายไมค์ เลข `123` ใน `lav123`/`con123` ไม่ใช่ระยะ 1–3 เมตร แหล่งที่ตรวจยังไม่อธิบายวิธีรวม/เลือกช่องเป็นสองป้ายนี้ละเอียดพอ จึงไม่สมมติว่าเป็นการเฉลี่ยหรือผสมเสียงแบบใด', '',
            '## จำนวนจริงในตัวอย่าง 1,000 คลิป', '']
    composition = []
    for mic, device, distance, zone in MICROPHONES:
        selected = [row for row in rows if row['mic'] == mic]
        single = sum('&' not in row['speaker_id'] for row in selected)
        composition.append((f'`{mic}`', len(selected), f'{len(selected)/len(rows)*100:.1f}%', single,
                            len(selected)-single, f"{math.fsum(row['duration_seconds'] for row in selected):.2f}"))
    text += [table(['ไมค์', 'คลิป', 'สัดส่วนคลิป', 'ป้ายคนเดียว', 'ป้ายหลายคน', 'ความยาวรวม (วินาที)'], composition), '']
    near = sum(row['mic'] in {mic for mic, _, _, zone in MICROPHONES if zone == 'near'} for row in rows)
    text += [f'รวมไมค์ใกล้ **{near:,} คลิป ({near/len(rows)*100:.1f}%)** และไมค์ไกล **{len(rows)-near:,} คลิป ({(len(rows)-near)/len(rows)*100:.1f}%)** ตัวอย่างนี้สุ่มแถวจาก test split ด้วย seed `20260816` ไม่ได้กำหนดให้แต่ละไมค์มี 200 คลิปเท่ากัน', '',
             f'ความยาวเสียงสะสม **{total_seconds:,.2f} วินาที ≈ {int(minutes)} นาที {seconds:.2f} วินาที** คลิปสั้นสุด {min(r["duration_seconds"] for r in rows):.2f} วินาที, มัธยฐาน {statistics.median(r["duration_seconds"] for r in rows):.2f} วินาที, ยาวสุด {max(r["duration_seconds"] for r in rows):.2f} วินาที เวลาสะสมนี้นับทุกแถวข้ามไมค์ ไม่ใช่ความยาวการประชุมที่เป็นอิสระ', '',
             '## จำนวนผู้พูดตามป้ายกำกับ', '',
             table(['จำนวนรหัสผู้พูดในคลิป', 'คลิป', 'สัดส่วนคลิป'],
                   [(count, speaker_counts[count], f'{speaker_counts[count]/len(rows)*100:.1f}%') for count in (1, 2, 3)]), '',
             f'พบ **{len(speakers)} รหัสผู้พูดที่ไม่ซ้ำกัน** โดยนับจาก `speaker_id` หลังแยกด้วย `&` กลุ่มหลายผู้พูดรวม {speaker_counts[2]+speaker_counts[3]} คลิป ({(speaker_counts[2]+speaker_counts[3])/len(rows)*100:.1f}%) ใช้ป้ายในข้อมูล ไม่ได้ตรวจเสียงซ้ำหรือวัดสัดส่วนเวลาที่พูดทับกันใหม่ ตัวเลขเปอร์เซ็นต์นี้เป็นสัดส่วนคลิป ไม่ใช่เปอร์เซ็นต์ระยะเวลา overlap', '',
             '## ผล WER ตามไมค์: คะแนนรวมซ่อนอะไร', '',
             table(['ไมค์', 'ระยะต้นทางโดยประมาณ', 'คลิป', 'OpenThai 2.1 WER', 'Typhoon WER'],
                   [(f'`{mic}`', distance, candidate['by_mic'][mic]['samples'],
                     f"{candidate['by_mic'][mic]['wer']*100:.3f}%", f"{baseline['by_mic'][mic]['wer']*100:.3f}%")
                    for mic, device, distance, zone in MICROPHONES]), '',
             'ในตัวอย่างนี้ Bluetooth 3/10 เมตรมี WER สูงกว่ากลุ่มไมค์ใกล้มาก แต่ไมค์/อุปกรณ์และเนื้อหาคลิปเปลี่ยนพร้อมกัน จึงยังสรุปไม่ได้ว่าเพิ่มระยะเพียงอย่างเดียวทำให้ผิดเพิ่มเท่าไร เช่น ระยะ 10 เมตรไม่จำเป็นต้องได้คะแนนแย่กว่า 3 เมตรทุกโมเดล', '',
             '## เมื่อแยกไมค์พร้อมกลุ่มผู้พูด', '',
             table(['ไมค์', 'กลุ่มตามป้าย', 'คลิป', 'OpenThai 2.1 WER', 'Typhoon WER'],
                   [(f'`{mic}`', 'คนเดียว' if group == 'single_speaker' else 'หลายคน',
                     candidate['by_mic_and_overlap'][f'{mic}/{group}']['samples'],
                     f"{candidate['by_mic_and_overlap'][f'{mic}/{group}']['wer']*100:.3f}%",
                     f"{baseline['by_mic_and_overlap'][f'{mic}/{group}']['wer']*100:.3f}%")
                    for mic, *_ in MICROPHONES for group in ('single_speaker', 'overlap')]), '',
             'ทุก WER เป็นผลรวม word edits หารจำนวนคำอ้างอิงของกลุ่ม ไม่ใช่ค่าเฉลี่ย WER รายคลิป ค่าเกิน 100% ได้เมื่อมีคำเพิ่ม/ข้อความซ้ำมาก โดยเฉพาะคลิปสั้น [ตัวอย่างจริงและวิธีอ่าน](challenges.md)', '',
             '## ขอบเขตที่ควรอธิบายเวลาใช้ผล', '',
             '- 1,000 แถวคือคลิปจากข้อมูลหลายไมค์ ไม่ใช่ 1,000 บทสนทนาหรือผู้พูดอิสระ บางเหตุการณ์อาจถูกบันทึกผ่านหลายอุปกรณ์',
             '- การสุ่มนี้ไม่ได้บังคับให้เป็นประโยคเดียวกันที่จับคู่ครบทุกไมค์ทุกระยะ จึงไม่ใช่การทดลองเปลี่ยนเฉพาะระยะโดยคุมตัวแปรอื่น',
             '- คะแนนแต่ละกลุ่มสะท้อนทั้งอุปกรณ์ ระยะ ห้อง สัญญาณรบกวน เนื้อหา และผู้พูดตามตัวอย่างที่เลือก',
             '- กลุ่ม `overlap` เป็น proxy จาก `speaker_id` ที่มี `&` และป้ายเหล่านี้ไม่ได้ส่งให้โมเดล; นี่เป็นการวัดถอดเสียงรายคลิป', '',
             '## หลักฐานและการสร้างตารางซ้ำ', '',
             '- [Manifest 1,000 คลิปเดิม](../data/manifests/lotusdis-1000.json)',
             '- [Raw OpenThai](../data/runs/2026-12-24/openthai-2.1/lotusdis-1000.json) · [Raw Typhoon](../data/results/lotusdis-1000/typhoon-whisper-large-v3.json)',
             '- [WER แยกกลุ่ม OpenThai](../data/derived/wer-openthai-thai/lotusdis-1000-openthai-2.1-asr-offline.json) · [Typhoon](../data/derived/wer-typhoon-thai/lotusdis-1000-typhoon-whisper-large-v3.json)',
             '- [ผลทั้งสี่ชุด](results.md) · [ที่มาของข้อมูลและข้อจำกัด](data-provenance.md)', '',
             'ตารางจำนวนคลิป เวลา รหัสผู้พูด และ WER ในหน้านี้สร้างจาก JSON ด้วย `python3 scripts/render_results.py` และตรวจความตรงด้วย `--check` ระยะอุปกรณ์เป็นคำอธิบายจากต้นทาง แยกจากสถิติที่นับจากไฟล์ของเรา', '']
    return '\n'.join(text)


def render():
    records, lookup = [], {}
    for label, key, slug, lang, count in CASES:
        manifest = read(f'data/manifests/{key}.json')
        for name, model, model_slug, family in MODELS:
            folder = f"data/derived/wer-{family}-{'thai' if lang == 'th' else 'english'}"
            wer = read(f'{folder}/{slug}-{model_slug}.json')
            path = wer['source_path']
            raw = read(path)
            if wer['source_sha256'] != hashlib.sha256((ROOT / path).read_bytes()).hexdigest():
                raise ValueError(f'Source checksum differs: {path}')
            if wer['summary']['model'] != model or raw['summary']['model'] != model:
                raise ValueError(f'Model differs: {path}')
            if wer['summary']['samples'] != count or raw['summary']['successful_samples'] != count or raw['summary']['failed_samples'] != 0:
                raise ValueError(f'Incomplete selection: {path}')
            if [r['dataset_index'] for r in raw['samples']] != manifest['indices']:
                raise ValueError(f'Selection differs: {path}')
            records.append((label, key, name, wer, raw))
            lookup[key, name] = (wer, raw)
    if len(records) != 8 or sum(w['summary']['samples'] for _, _, _, w, _ in records) != 5382:
        raise ValueError('Expected 8 runs / 5,382 predictions')
    pairs = read('data/derived/comparisons/summary.json')
    if pairs['pair_count'] != 4 or len(pairs['comparisons']) != 8:
        raise ValueError('Expected all four CER/WER pairs')
    main = table(['ชุดทดสอบ', 'คลิป', 'OpenThai 2.1 WER ↓', 'Typhoon WER ↓'],
                 [(label, f'{count:,}', *[f"{lookup[key, name][0]['summary']['wer']*100:.3f}%" for name, *_ in MODELS])
                  for label, key, slug, lang, count in CASES])
    main += '\n\n**3 แหล่งข้อมูล · 4 ชุดทดสอบ · 2 ภาษา · 2,691 คลิปที่เลือก · 8 ผลการรัน · 5,382 คำทำนาย** โดยใช้คลิปชุดเดียวกันทั้งสองโมเดล'
    speed = table(['ชุดทดสอบ', 'OpenThai 2.1 · เท่า realtime ↑', 'Typhoon · เท่า realtime ↑'],
                  [(label, *[f"{lookup[key, name][1]['summary']['audio_seconds_per_wall_second']:.2f}×"
                             for name, *_ in MODELS]) for label, key, slug, lang, count in CASES])
    report = ['# ผล benchmark OpenThai 2.1 เทียบ Typhoon Whisper large-v3', '', main, '',
              'คำนวณจาก reference และคำทำนายที่เก็บไว้ด้วย metric เดียวกัน คะแนนต่ำกว่าหมายถึงข้อผิดพลาดน้อยกว่าในชุดนั้น ไม่ใช่เปอร์เซ็นต์ประโยคที่ถูกทั้งหมด', '',
              '## WER และ normalized CER', '',
              table(['ชุด / โมเดล', 'WER', 'Normalized CER'],
                    [(f'{label} / {name}', f"{w['summary']['wer']*100:.3f}%", f"{raw['summary']['normalized_cer']*100:.3f}%")
                     for label, key, name, w, raw in records]), '',
              'WER นับคำ ส่วน CER นับอักขระ ภาษาไทยใช้ PyThaiNLP `newmm` รุ่นและพจนานุกรมที่ตรึงไว้ [อ่านสูตรและตัวอย่าง](metrics-and-methodology.md)', '',
              '## ความไม่แน่นอนของผลต่าง', '',
              'ผลต่าง = Typhoon − OpenThai หน่วยจุดเปอร์เซ็นต์ ค่าบวกเข้าข้าง OpenThai ค่าลบเข้าข้าง Typhoon ช่วงที่คร่อมศูนย์ยังไม่ชี้ผลต่างชัดเจนตามวิธีนี้', '']
    pair_rows = []
    for pair in pairs['comparisons']:
        if pair['candidate'] != MODELS[0][1] or pair['baseline'] != MODELS[1][1]:
            raise ValueError('Unexpected model pair')
        is_wer = pair['metric'] == 'wer'
        delta = 'wer_absolute_reduction' if is_wer else 'normalized_cer_absolute_reduction'
        ci = 'wer_reduction_bootstrap_95_ci' if is_wer else 'normalized_cer_reduction_bootstrap_95_ci'
        label = next(label for label, key, *_ in CASES if
                     lookup[key, 'OpenThai 2.1'][0]['summary']['dataset'] == pair['dataset'] and
                     lookup[key, 'OpenThai 2.1'][0]['summary'].get('dataset_config') == pair.get('dataset_config'))
        low, high = pair[ci]
        meaning = 'OpenThai ต่ำกว่า' if low > 0 else 'Typhoon ต่ำกว่า' if high < 0 else 'ผลต่างยังไม่ชัดเจน'
        pair_rows.append((label, 'WER' if is_wer else 'Normalized CER', f'{pair[delta]*100:+.3f}', f'[{low*100:+.3f}, {high*100:+.3f}]', meaning))
    report += [table(['ชุด', 'Metric', 'ผลต่าง (จุด)', 'ช่วง 95% (จุด)', 'อ่านผล'], pair_rows), '',
               'ใช้ paired bootstrap 10,000 ครั้ง seed `20260816` สุ่มคลิปเป็นคู่ คลิปอาจเกี่ยวข้องกันผ่านผู้พูด ห้องประชุม หรือไมโครโฟน ช่วงนี้ไม่ได้ปรับความสัมพันธ์ระดับ session และไม่ใช่หลักประกันกับข้อมูลใหม่', '',
               '## LOTUSDIS: ดูกลุ่มย่อยก่อนสรุป', '',
               'ใช้ label ในข้อมูลเพื่ออธิบายผลหลังถอดเสียง ไม่ได้ส่งให้โมเดล กลุ่มมีเนื้อหาและจำนวนต่างกัน จึงใช้พิสูจน์เหตุและผลจากชนิดไมค์หรือเสียงซ้อนไม่ได้ [ดูองค์ประกอบ 1,000 คลิป ความหมายป้ายไมค์ และระยะ](lotusdis-breakdown.md)', '']
    candidate, baseline = lookup['lotusdis-1000', 'OpenThai 2.1'][0], lookup['lotusdis-1000', 'Typhoon'][0]
    group_rows = [(f'{label}: `{key}`', f"{value['samples']:,}", f"{value['wer']*100:.3f}%", f"{baseline[group][key]['wer']*100:.3f}%")
                  for group, label in [('by_overlap', 'ผู้พูด'), ('by_mic', 'ไมค์')] for key, value in candidate[group].items()]
    report += [table(['กลุ่ม', 'คลิป', 'OpenThai WER', 'Typhoon WER'], group_rows), '',
               '`overlap` คือ `speaker_id` ที่มี `&` ตามป้ายในข้อมูล ผลรวมที่ดีขึ้นอาจซ่อนกลุ่มที่ยังยากหรือแย่ลง [ดูตัวอย่างข้อท้าทายจริง](challenges.md)', '',
               '## S / D / I ที่ประกอบเป็น WER', '',
               table(['ชุด / โมเดล', 'คำ reference', 'แทนคำ S', 'ขาดคำ D', 'เพิ่มคำ I'],
                     [(f'{label} / {name}', *[f"{w['summary'][key]:,}" for key in ['reference_words', 'substitutions', 'deletions', 'insertions']])
                      for label, selection, name, w, raw in records]), '', '## การถอดเสียงอังกฤษ', '']
    counts = {name: sum(any('\u0e01' <= c <= '\u0e2e' for c in row['hypothesis']) for row in lookup['fleurs-en-us', name][1]['samples']) for name, *_ in MODELS}
    report += [f"ในอังกฤษ 100 คลิป พบตัวอักษรไทยในคำทำนาย Typhoon **{counts['Typhoon']}/100** และ OpenThai **{counts['OpenThai 2.1']}/100** ทั้งที่ส่ง `language=en` และ reference ไม่มีตัวอักษรไทย เป็นข้อสังเกตของ checkpoint/backend ที่บันทึกไว้ ไม่ใช่ข้อสรุปสำหรับทุก runtime", '',
               'อังกฤษชุดนี้เป็นเสียงอ่านเพียง 100 คลิป ยังไม่ครอบคลุมประชุม สำเนียงทุกกลุ่ม หรือการสลับไทย–อังกฤษ', '', '## เวลาที่สังเกตได้', '',
               'เก็บเวลารายคลิปครบทั้ง 8 ผลการรัน รวม 5,382 คำทำนาย ค่า median/p95 ด้านล่างเป็นเวลาของ HTTP request หนึ่งคลิปหลัง warm-up ไม่ใช่ latency ของการแสดงคำแรกหรือการสตรีมเสียง', '',
               table(['ชุด / โมเดล', 'Median ต่อคลิป (วินาที)', 'p95 ต่อคลิป (วินาที)'],
                     [(f'{label} / {name}', f"{raw['summary']['latency_p50_seconds']:.3f}", f"{raw['summary']['latency_p95_seconds']:.3f}")
                      for label, key, name, w, raw in records]), '',
               '### เวลาและความเร็วจากผลรวมทั้งชุด', '',
               '`RTF = ผลรวมเวลาคำขอ / ผลรวมความยาวเสียง` ส่วนเท่า realtime เป็นส่วนกลับ เช่น RTF 0.1 คือถอดเสียงได้ 10× realtime ตามเวลาคำขอที่บันทึกไว้', '',
               table(['ชุด / โมเดล', 'เสียงรวม (นาที)', 'เวลา API รวม (วินาที)', 'RTF ↓', 'เท่า realtime ↑'],
                     [(f'{label} / {name}', f"{raw['summary']['total_audio_seconds']/60:.2f}",
                       f"{raw['summary']['total_request_seconds']:.2f}", f"{raw['summary']['real_time_factor']:.4f}",
                       f"{raw['summary']['audio_seconds_per_wall_second']:.2f}×")
                      for label, key, name, w, raw in records]), '',
               'เวลา API รวมเป็นผลรวมเวลาคำขอ ไม่รวม warm-up, ดาวน์โหลดเสียง, โหลดโมเดล, scoring หรือเวลาทั้งหมดของงาน ชื่อ field `audio_seconds_per_wall_second` ใช้ตัวหารนี้ จึงไม่ใช่อัตราจาก stopwatch ตลอดทั้ง suite', '',
               'เป็นคำขอเรียงทีละคลิปหลัง warm-up ผลเก่ากับผลใหม่รันต่างเวลาและมีโหลดร่วมบนเครื่อง จึงไม่ใช่การคุมตัวแปรเพื่อพิสูจน์ความเร็ว หรือการวัด concurrent users / streaming / SLA', '',
               'Raw JSON และ timing เผยแพร่ใน repo ส่วน client/server stdout logs บางส่วนเก็บอยู่ในเครื่องต้นทาง ไม่ได้รวมใน repo นี้ และยังไม่มี continuous GPU utilization / VRAM / power monitoring ครบทั้งชุด [ดูชนิดหลักฐาน สูตร และขอบเขตของ log](speed-and-logs.md)', '',
               '## หลักฐานรายคลิป', '', 'คัดจากการรันที่มีอยู่แล้ว ไม่ได้รัน inference ใหม่ตอนสร้าง repo นี้ [ที่มาและข้อจำกัด](data-provenance.md) · [วิธีตรวจสอบ](reproduce.md)', '']
    report += [f"- [{label} / {name}](../{w['source_path']}) — SHA-256 `{w['source_sha256']}`" for label, key, name, w, raw in records]
    report += ['', '- [ดัชนีเปรียบเทียบ CER/WER](../data/derived/comparisons/summary.json)',
               '- [ตรวจ edit distance ด้วย JiWER](../data/derived/wer-validation.json)', '- [SHA-256 ของไฟล์ข้อมูล](../data/ARTIFACTS.sha256)', '']
    readme = (ROOT / 'README.md').read_text(encoding='utf-8')
    if readme.count(START) != 1 or readme.count(END) != 1:
        raise ValueError('README needs exactly one RESULTS marker pair')
    if readme.count(SPEED_START) != 1 or readme.count(SPEED_END) != 1:
        raise ValueError('README needs exactly one SPEED marker pair')
    readme = re.sub(re.escape(START) + r'.*?' + re.escape(END), START + '\n' + main + '\n' + END, readme, flags=re.S)
    readme = re.sub(re.escape(SPEED_START) + r'.*?' + re.escape(SPEED_END), SPEED_START + '\n' + speed + '\n' + SPEED_END, readme, flags=re.S)
    return '\n'.join(report), readme, render_lotusdis(lookup)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    try:
        report, readme, lotusdis = render()
        for path, text in [(ROOT / 'docs/results.md', report), (ROOT / 'README.md', readme),
                           (ROOT / 'docs/lotusdis-breakdown.md', lotusdis)]:
            if args.check:
                if path.read_text(encoding='utf-8') != text:
                    raise ValueError(f'Generated report differs: {path.relative_to(ROOT)}')
            else:
                path.write_text(text, encoding='utf-8')
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise SystemExit(f'Report failed: {error}') from error
    print('Verified two-model report and README.' if args.check else 'Rendered two-model report and README from actual JSON.')


if __name__ == '__main__':
    main()

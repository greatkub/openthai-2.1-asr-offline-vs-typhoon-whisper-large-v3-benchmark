#!/usr/bin/env python3
"""Render the two-model educational report from saved measurements only."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
MODELS = [('OpenThai 2.1', 'iapp/OpenThai2.1-ASR-Offline-20261212', 'openthai-2.1-asr-offline', 'openthai'),
          ('Typhoon', 'typhoon-ai/typhoon-whisper-large-v3', 'typhoon-whisper-large-v3', 'typhoon')]
CASES = [('FLEURS ไทย', 'fleurs-th', 'fleurs-th', 'th', 1021), ('TVSpeech', 'tvspeech', 'tvspeech', 'th', 570),
         ('LOTUSDIS', 'lotusdis-1000', 'lotusdis-1000', 'th', 1000), ('FLEURS อังกฤษ', 'fleurs-en-us', 'fleurs-en', 'en', 100)]
START, END = '<!-- RESULTS:START -->', '<!-- RESULTS:END -->'


def read(path):
    return json.loads((ROOT / path).read_text(encoding='utf-8'))


def table(headers, rows):
    return '\n'.join(['| ' + ' | '.join(headers) + ' |', '|' + '---|' * len(headers)] +
                     ['| ' + ' | '.join(str(v) for v in row) + ' |' for row in rows])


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
               'ใช้ label ในข้อมูลเพื่ออธิบายผลหลังถอดเสียง ไม่ได้ส่งให้โมเดล กลุ่มมีเนื้อหาและจำนวนต่างกัน จึงใช้พิสูจน์เหตุและผลจากชนิดไมค์หรือเสียงซ้อนไม่ได้', '']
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
               table(['ชุด / โมเดล', 'Median (วินาที)', 'p95 (วินาที)', 'RTF ↓'],
                     [(f'{label} / {name}', f"{raw['summary']['latency_p50_seconds']:.3f}", f"{raw['summary']['latency_p95_seconds']:.3f}", f"{raw['summary']['real_time_factor']:.4f}")
                      for label, key, name, w, raw in records]), '',
               'เป็นคำขอเรียงทีละคลิปหลัง warm-up ผลเก่ากับผลใหม่รันต่างเวลาและมีโหลดร่วมบนเครื่อง จึงไม่ใช่การคุมตัวแปรเพื่อพิสูจน์ความเร็ว หรือการวัด concurrent users / streaming / SLA', '',
               '## หลักฐานรายคลิป', '', 'คัดจากการรันที่มีอยู่แล้ว ไม่ได้รัน inference ใหม่ตอนสร้าง repo นี้ [ที่มาและข้อจำกัด](data-provenance.md) · [วิธีตรวจสอบ](reproduce.md)', '']
    report += [f"- [{label} / {name}](../{w['source_path']}) — SHA-256 `{w['source_sha256']}`" for label, key, name, w, raw in records]
    report += ['', '- [ดัชนีเปรียบเทียบ CER/WER](../data/derived/comparisons/summary.json)',
               '- [ตรวจ edit distance ด้วย JiWER](../data/derived/wer-validation.json)', '- [SHA-256 ของไฟล์ข้อมูล](../data/ARTIFACTS.sha256)', '']
    readme = (ROOT / 'README.md').read_text(encoding='utf-8')
    if readme.count(START) != 1 or readme.count(END) != 1:
        raise ValueError('README needs exactly one RESULTS marker pair')
    readme = re.sub(re.escape(START) + r'.*?' + re.escape(END), START + '\n' + main + '\n' + END, readme, flags=re.S)
    return '\n'.join(report), readme


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    try:
        report, readme = render()
        for path, text in [(ROOT / 'docs/results.md', report), (ROOT / 'README.md', readme)]:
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

#!/usr/bin/env python3
import glob, re, csv
from lxml import etree
from pathlib import Path


def find_marker_in_text(txt: str):
    if not txt:
        return None
    m = re.search(r'(?:정답|답)\s*[:：]\s*([㉮-㉲①-⑤])', txt)
    if m:
        return m.group(1)
    # sometimes marker appears as '답: ㉮' without space or with trailing text
    m = re.search(r'([㉮-㉲①-⑤])\s*(?:[\)\.]|$)', txt)
    if m:
        return m.group(1)
    return None


def process_file(path: Path):
    tree = etree.parse(str(path))
    modified = False
    for q in tree.findall('.//question'):
        answers = q.findall('.//answer')
        # collect feedback texts
        fbs = [ (a.find('.//feedback//text').text or '').strip() if a.find('.//feedback//text') is not None else '' for a in answers ]
        empty_all = all((not fb or fb == '해설 없음') for fb in fbs)
        if answers and empty_all:
            # try to find marker in question text
            qt = q.find('.//questiontext//text')
            qt_txt = (qt.text or '') if qt is not None and qt.text else ''
            marker = find_marker_in_text(qt_txt)
            if not marker:
                # try scanning each answer text for trailing '답: X'
                for a in answers:
                    at = a.find('.//text')
                    at_txt = (at.text or '') if at is not None and at.text else ''
                    marker = find_marker_in_text(at_txt)
                    if marker:
                        break
            if marker:
                for a in answers:
                    fb = a.find('.//feedback')
                    if fb is None:
                        fb = etree.SubElement(a, 'feedback')
                    txt = fb.find('text')
                    if txt is None:
                        txt = etree.SubElement(fb, 'text')
                    txt.text = f'정답: {marker}'
                modified = True

    if modified:
        tree.write(str(path), encoding='utf-8', xml_declaration=True, pretty_print=True)
        # regenerate CSV
        rows = []
        for qi, q in enumerate(tree.findall('.//question'), 1):
            qtext_el = q.find('.//questiontext//text')
            qtext = (qtext_el.text or '').replace('\n', ' ').strip() if qtext_el is not None else ''
            answers = q.findall('.//answer')
            if answers:
                for ai, a in enumerate(answers, 1):
                    at = a.find('.//text')
                    ft = a.find('.//feedback//text')
                    rows.append({'Q': qi, 'Choice': ai, 'Question': qtext, 'Answer': (at.text or '').strip() if at is not None else '', 'Feedback': (ft.text or '').strip() if ft is not None else ''})
            else:
                gf = q.find('.//generalfeedback//text')
                rows.append({'Q': qi, 'Choice': '', 'Question': qtext, 'Answer': '', 'Feedback': (gf.text or '').strip() if gf is not None else ''})

        csv_path = path.with_suffix('.csv')
        with open(csv_path, 'w', encoding='utf-8-sig', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=['Q', 'Choice', 'Question', 'Answer', 'Feedback'])
            w.writeheader()
            w.writerows(rows)

    return modified


def main():
    base = Path('probs/moodle_xml_output')
    files = sorted(base.glob('*_merged.answered.xml'))
    total = 0
    changed_files = []
    for f in files:
        if process_file(f):
            changed_files.append(f.name)
            total += 1

    print(f'Processed {len(files)} files, updated {total} files:')
    for c in changed_files:
        print('-', c)


if __name__ == '__main__':
    main()

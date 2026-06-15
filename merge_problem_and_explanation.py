#!/usr/bin/env python3
"""Generate moodle XML for a problem PDF and its explanation PDF, then merge
explanations into the problem XML by question index.

Usage:
  python merge_problem_and_explanation.py <problem_pdf> <explanation_pdf> [out_dir]

Produces:
  <out_dir>/<problem_basename>.moodle.xml
  <out_dir>/<explanation_basename>.moodle.xml
  <out_dir>/<year>_merged.answered.xml
  <out_dir>/<year>_merged.answered.csv
"""
import sys
from pathlib import Path
import subprocess
from lxml import etree
import csv
import re


def run_pdf2moodle(pdf_path: Path, out_xml: Path, parser: str = None):
    # Use same python used to run this script
    cmd = [sys.executable, str(Path(__file__).resolve().parent / 'pdf2moodle.py'), '-i', str(pdf_path), '-o', str(out_xml)]
    if parser:
        cmd += ['-p', parser]
    subprocess.run(cmd, check=True)


def merge_xml(problem_xml: Path, expl_xml: Path, out_xml: Path, out_csv: Path):
    p_tree = etree.parse(str(problem_xml))
    e_tree = etree.parse(str(expl_xml))

    p_qs = [q for q in p_tree.findall('.//question') if q.get('type') != 'category']
    e_qs = [q for q in e_tree.findall('.//question') if q.get('type') != 'category']

    n = min(len(p_qs), len(e_qs))

    for i in range(n):
        qp = p_qs[i]
        qe = e_qs[i]

        # gather per-answer explanation text from explanation answers (answer text often holds explanation)
        per = []
        for a in qe.findall('.//answer'):
            at = a.find('.//text')
            # prefer answer text as explanation; fallback to feedback text if present
            if at is not None and at.text and at.text.strip():
                per.append(at.text.strip())
            else:
                ft = a.find('.//feedback//text')
                per.append((ft.text or '').strip() if ft is not None and ft.text else '')
        # general feedback: prefer explicit generalfeedback text, but also
        # fall back to the questiontext (some explanation PDFs store unified
        # explanations in the questiontext node rather than feedback)
        gen = qe.find('.//generalfeedback//text')
        gen_text = (gen.text or '').strip() if gen is not None and gen.text else ''
        if not gen_text:
            qt = qe.find('.//questiontext//text')
            if qt is not None and qt.text and qt.text.strip():
                # questiontext may contain HTML/CData; keep raw text
                gen_text = qt.text.strip()

        # Build a single "full explanation" for the question.
        # Preference order:
        # 1) general feedback if present
        # 2) concatenation of per-answer texts (joined by two newlines)
        # 3) empty -> treated as '해설 없음'
        if gen_text:
            full_expl = gen_text
            # if there are per-answer items that add information, append them
            extras = [p for p in per if p and p != gen_text]
            if extras:
                full_expl = full_expl + '\n\n' + '\n\n'.join(extras)
        else:
            # join non-empty per-answer parts into one block
            parts = [p for p in per if p]
            full_expl = '\n\n'.join(parts) if parts else ''

        # sanitize explanation: remove choice lists and explicit '답/정답' markers
        def _sanitize_expl(txt: str) -> str:
            if not txt:
                return txt
            # capture any '답: ㉮' or '정답: ㉮' patterns for fallback
            ans_markers = re.findall(r'(?m)\b(?:답|정답)\s*[:：]\s*([㉮-㉲①-⑤])\b', txt)
            # remove inline '답: ㉮' or '정답: ㉮' patterns
            txt = re.sub(r'(?m)\b(?:답|정답)\s*[:：]\s*[㉮-㉲①-⑤]\b', '', txt)
            # remove any lines that start with a choice marker (e.g., '㉮ ' or '① ')
            txt = re.sub(r'(?m)^\s*[①-⑩㉮-㉲]\s+.*$', '', txt)
            # remove lines that are just markers
            txt = re.sub(r'(?m)^\s*[①-⑩㉮-㉲]\s*$', '', txt)
            # trim excessive blank lines
            txt = re.sub(r'\n{3,}', '\n\n', txt)
            cleaned = txt.strip()
            if not cleaned and ans_markers:
                # return the first found answer marker as a minimal explanation
                return f'정답: {ans_markers[0]}'
            # if cleaned exists, append answer marker info if present
            if cleaned and ans_markers:
                return cleaned + '\n\n' + '정답: ' + ', '.join(ans_markers)
            return cleaned

        full_expl = _sanitize_expl(full_expl)
        # If explanation became empty, try to extract correct-answer marker from problem questiontext
        if not full_expl:
            pq_text_el = qp.find('.//questiontext//text')
            pq_text = (pq_text_el.text or '') if pq_text_el is not None and pq_text_el.text else ''
            m = re.search(r'\b(?:답|정답)\s*[:：]\s*([㉮-㉲①-⑤])', pq_text)
            if m:
                full_expl = f'정답: {m.group(1)}'

        answers = qp.findall('.//answer')
        if answers:
            for j, ans in enumerate(answers):
                # set every choice's feedback to the full explanation for the question
                new_fb = full_expl if full_expl else '해설 없음'

                fb = ans.find('.//feedback')
                if fb is None:
                    fb = etree.SubElement(ans, 'feedback')
                txt = fb.find('text')
                if txt is None:
                    txt = etree.SubElement(fb, 'text')
                txt.text = new_fb
        else:
            # non-multichoice -> set generalfeedback
            gf = qp.find('.//generalfeedback')
            if gf is None:
                gf = etree.SubElement(qp, 'generalfeedback')
            txt = gf.find('text')
            if txt is None:
                txt = etree.SubElement(gf, 'text')
            txt.text = full_expl or '해설 없음'

    # write merged xml and csv
    p_tree.write(str(out_xml), encoding='utf-8', xml_declaration=True, pretty_print=True)

    rows = []
    for qi, q in enumerate([q for q in p_tree.findall('.//question') if q.get('type') != 'category'], 1):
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

    with open(out_csv, 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=['Q', 'Choice', 'Question', 'Answer', 'Feedback'])
        w.writeheader()
        w.writerows(rows)


def main():
    if len(sys.argv) < 3:
        print('Usage: merge_problem_and_explanation.py <problem_pdf> <explanation_pdf> [out_dir]')
        sys.exit(2)
    prob_pdf = Path(sys.argv[1])
    expl_pdf = Path(sys.argv[2])
    out_dir = Path(sys.argv[3]) if len(sys.argv) > 3 else Path('probs') / 'moodle_xml_output'
    out_dir.mkdir(parents=True, exist_ok=True)

    prob_name = prob_pdf.stem
    expl_name = expl_pdf.stem

    prob_xml = out_dir / f'{prob_name}.moodle.xml'

    # If explanation PDF is the same as problem PDF or missing, try to
    # generate explanation XML from the problem PDF using the year-specific
    # explanation parser (parsers.YEAR_explanation). This covers cases where
    # the 해설 is embedded in the 문제집 PDF (2020-2023, etc.).
    year = ''.join([c for c in prob_name if c.isdigit()])[:4] or prob_name

    # plan explanation input and parser
    if expl_pdf.exists() and expl_pdf.resolve() != prob_pdf.resolve():
        expl_input = expl_pdf
        expl_xml = out_dir / f'{expl_name}.moodle.xml'
        expl_parser = None
    else:
        # use same PDF as explanation source and prefer year-specific explanation parser
        expl_input = prob_pdf
        expl_xml = out_dir / f'{prob_name}.explanation.moodle.xml'
        expl_parser = f'parsers.{year}_explanation'

    prob_parser = None
    if prob_pdf.resolve() == expl_input.resolve() or '해설' in prob_name or 'explanation' in prob_name.lower():
        prob_parser = f'parsers.{year}'

    print('Generating problem XML ->', prob_xml.name)
    run_pdf2moodle(prob_pdf, prob_xml, parser=prob_parser)
    print('Generating explanation XML ->', expl_xml.name)
    # pass parser hint when available (pdf2moodle will fall back if parser missing)
    run_pdf2moodle(expl_input, expl_xml, parser=expl_parser)

    out_xml = out_dir / f'{year}_merged.answered.xml'
    out_csv = out_dir / f'{year}_merged.answered.csv'
    print('Merging explanation into problem ->', out_xml.name)
    merge_xml(prob_xml, expl_xml, out_xml, out_csv)
    print('Applying answer key ->', out_xml.name)
    subprocess.run([
        sys.executable,
        str(Path(__file__).resolve().parent / 'apply_answers.py'),
        str(out_xml),
        str(expl_input),
        str(out_xml),
    ], check=True)
    print('Done. Wrote', out_xml, out_csv)


if __name__ == '__main__':
    main()

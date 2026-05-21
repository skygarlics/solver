#!/usr/bin/env python3
import re
import sys
from pathlib import Path
import pdfplumber
from lxml import etree


def split_questions_text(text):
    lines = text.splitlines()
    qindexes = []
    for i, ln in enumerate(lines):
        m = re.match(r'^\s{0,5}(\d{1,3})\.\s', ln)
        if m:
            qindexes.append((i, int(m.group(1))))
    questions = {}
    for idx, (start, num) in enumerate(qindexes):
        end = qindexes[idx+1][0] if idx+1 < len(qindexes) else len(lines)
        block = '\n'.join(lines[start:end]).strip()
        questions[num] = block
    return questions


def normalize(s):
    s = re.sub(r'[\W_]+', ' ', s)
    return s.lower()


def best_choice_match(solution, choices):
    sol = normalize(solution).split()
    solset = set(sol)
    best_idx = None
    best_score = 0.0
    for i, ch in enumerate(choices):
        chnorm = normalize(ch)
        tokens = [t for t in chnorm.split() if len(t) > 1]
        if not tokens:
            continue
        inter = solset.intersection(tokens)
        score = len(inter) / max(1, len(tokens))
        if score > best_score:
            best_score = score
            best_idx = i
    return best_idx, best_score


def extract_choices_from_xml(question_el):
    answers = question_el.findall('answer')
    choices = []
    for a in answers:
        t = a.find('text')
        txt = ''
        if t is not None and t.text:
            txt = t.text
        choices.append(txt)
    return choices


def parse_explicit_solution_keys(text):
    sol = {}
    lines = text.splitlines()
    same_re = re.compile(r'^\s*(\d{1,3})\.\s*([A-Za-z]|[①②③④⑤⑥⑦⑧⑨⑩㉮㉯㉰㉱㉲]|[0-9]{1,2})\b')
    key_re = re.compile(r'(?i)\b(?:정답|답|answer)[:：\s]*([A-Za-z①-⑩㉮-㉲0-9]{1,3})')
    for idx, ln in enumerate(lines):
        m = same_re.match(ln)
        if m:
            qnum = int(m.group(1))
            tok = m.group(2)
            sol[qnum] = tok
            continue
        m2 = key_re.search(ln)
        if m2:
            # look back for question number
            qnum = None
            for k in range(1, 4):
                if idx - k >= 0:
                    mh = re.match(r'^\s*(\d{1,3})\.', lines[idx - k])
                    if mh:
                        qnum = int(mh.group(1))
                        break
            if qnum:
                sol[qnum] = m2.group(1)
    return sol


def token_to_index(tok, choices):
    if not tok:
        return None
    t = str(tok).strip()
    # letters
    if re.match(r'^[A-Za-z]$', t):
        idx = ord(t.upper()) - ord('A')
        return idx if 0 <= idx < len(choices) else None
    # digits
    m = re.match(r'^(\d+)$', t)
    if m:
        n = int(m.group(1))
        idx = n - 1
        return idx if 0 <= idx < len(choices) else None
    # circled numbers ①-⑩
    circ = '①②③④⑤⑥⑦⑧⑨⑩'
    if t in circ:
        idx = circ.index(t)
        return idx if 0 <= idx < len(choices) else None
    # Korean circled ㉮..㉲ (5 choices)
    kor = ['㉮', '㉯', '㉰', '㉱', '㉲']
    if t in kor:
        idx = kor.index(t)
        return idx if 0 <= idx < len(choices) else None
    # fallback: single character mapped to 1..5 by order if possible
    return None


def apply_answers(xml_path, 해설_pdf_path, out_xml_path=None):
    tree = etree.parse(str(xml_path))
    root = tree.getroot()
    with pdfplumber.open(str(해설_pdf_path)) as p:
        pages = [pg.extract_text() or '' for pg in p.pages]
    text = '\n\n'.join(pages)
    sol_map = split_questions_text(text)
    explicit = parse_explicit_solution_keys(text)

    changed = 0
    for q in root.findall('question'):
        name = q.find('name')
        if name is None:
            continue
        t = name.find('text')
        if t is None or not t.text:
            continue
        m = re.search(r'Question\s*(\d+)', t.text)
        if not m:
            m2 = re.search(r'(\d{1,3})', t.text)
            if m2:
                qnum = int(m2.group(1))
            else:
                continue
        else:
            qnum = int(m.group(1))

        choices = extract_choices_from_xml(q)
        if not choices:
            continue

        # Prefer explicit key
        explicit_tok = explicit.get(qnum)
        if explicit_tok:
            idx_map = token_to_index(explicit_tok, choices)
            if idx_map is not None:
                for i, a in enumerate(q.findall('answer')):
                    a.set('fraction', '100' if i == idx_map else '0')
                changed += 1
                continue

        # fallback: use explanation text fuzzy matching
        solution = sol_map.get(qnum)
        if not solution:
            continue
        best_idx, score = best_choice_match(solution, choices)
        if best_idx is None:
            continue
        for i, a in enumerate(q.findall('answer')):
            a.set('fraction', '100' if i == best_idx else '0')
        changed += 1

    if out_xml_path is None:
        out_xml_path = xml_path
    tree.write(str(out_xml_path), encoding='utf-8', xml_declaration=True, pretty_print=True)
    return changed


def main():
    if len(sys.argv) < 3:
        print('Usage: apply_answers.py <moodle_xml> <해설_pdf> [out_xml]')
        sys.exit(2)
    xml = Path(sys.argv[1])
    sol = Path(sys.argv[2])
    out = Path(sys.argv[3]) if len(sys.argv) > 3 else None
    changed = apply_answers(xml, sol, out)
    print(f'Updated {changed} questions with inferred answers')


if __name__ == '__main__':
    main()

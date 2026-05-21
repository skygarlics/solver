import re

def split_questions(text):
    # fallback generic splitter: detect lines starting with 'N.'
    lines = text.splitlines()
    qindexes = []
    for i, ln in enumerate(lines):
        m = re.match(r'^\s{0,5}(\d{1,3})\.\s', ln)
        if m:
            qindexes.append((i, int(m.group(1))))
    questions = []
    for idx, (start, num) in enumerate(qindexes):
        end = qindexes[idx+1][0] if idx+1 < len(qindexes) else len(lines)
        block = '\n'.join(lines[start:end]).strip()
        questions.append((num, block))
    return questions


def extract_choices(block):
    lines = block.splitlines()
    body_lines = lines[1:]
    marker_re = re.compile(r'^\s*([A-Da-d]|[0-9]{1,2}|[①-⑩㉮-㉲])(?:[\)\.]|\s)')
    choice_lines = []
    i = 0
    while i < len(body_lines):
        ln = body_lines[i]
        m = marker_re.match(ln)
        if m:
            rest = ln[m.end():].strip()
            parts = [rest] if rest else []
            j = i+1
            while j < len(body_lines) and not marker_re.match(body_lines[j]) and body_lines[j].strip() != '':
                parts.append(body_lines[j].strip())
                j += 1
            choice_lines.append(' '.join(parts).strip())
            i = j
        else:
            i += 1
    # fallback
    if not choice_lines:
        candidates = [ln.strip() for ln in body_lines if ln.strip()]
        short = [c for c in candidates if len(c) < 120]
        if 2 <= len(short) <= 8:
            choice_lines = short
    return choice_lines

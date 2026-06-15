import re


_META_RE = re.compile(r'(?:정답|해설|참고문헌|답)\s*:?', re.M)
_QUESTION_RE = re.compile(r'^\s*문\s*(\d{1,3})\.?\s*')
_QUESTION_RANGE_RE = re.compile(r'^\s*문\s*\d+\s*[-–]\s*\d+')


def _cut_at_meta(block):
    m = _META_RE.search(block)
    if not m:
        return block
    return block[:m.start()].rstrip()


def _cut_at_choices(block):
    lines = block.splitlines()
    result = []
    for ln in lines:
        if re.match(r'^\s*[㉮-㉲]\s+', ln):
            break
        if re.match(r'^\s*(?:\d+|[A-Za-z])\s*$', ln):
            continue
        result.append(ln)
    return '\n'.join(result).rstrip()


def split_questions(text):
    """
    2023 exam PDF format:
    Questions start with "문 N. " (문 + space + number + period + space)
    Choices use Korean circle markers: ㉮㉯㉰㉱㉲
    """
    lines = text.splitlines()

    q_starts = []
    for i, ln in enumerate(lines):
        # Skip hyphenated ranges like '문 68-69.' or '68-69.'
        if _QUESTION_RANGE_RE.match(ln):
            continue
        m = _QUESTION_RE.match(ln)
        if m:
            q_num = int(m.group(1))
            q_starts.append((i, q_num))

    print(f"[DEBUG] Found {len(q_starts)} questions in '문 N. ' format")

    questions = []
    for idx, (start, num) in enumerate(q_starts):
        end = q_starts[idx + 1][0] if idx + 1 < len(q_starts) else len(lines)
        block = '\n'.join(lines[start:end]).strip()
        questions.append((num, block))

    return questions


def extract_question_text(block):
    """Return the problem stem without trailing '정답'/'해설' sections."""
    return _cut_at_choices(_cut_at_meta(block)).strip()


def extract_choices(block):
    """
    Extract choices from a question block.
    2023 uses Korean circle markers: ㉮㉯㉰㉱㉲
    """
    block = _cut_at_meta(block)
    lines = block.splitlines()

    choice_marker_re = re.compile(r'^\s*([㉮-㉲])\s+(.+)')
    inline_marker_re = re.compile(r'([㉮-㉲])')

    choices = []
    for ln in lines:
        marker_hits = inline_marker_re.findall(ln)
        if marker_hits and len(marker_hits) > 1:
            parts = inline_marker_re.split(ln)
            it = iter(parts)
            next(it, '')
            for part in it:
                marker = part
                text_part = next(it, '')
                text = re.sub(r'^[\s\.)]+', '', text_part).strip()
                if text:
                    choices.append(text)
                else:
                    choices.append("(empty)")
            continue
        m = choice_marker_re.match(ln)
        if m:
            text = m.group(2).strip()
            choices.append(text if text else "(empty)")
        elif ln.strip() and choices:
            if choices[-1] != "(empty)":
                choices[-1] += " " + ln.strip()
            else:
                choices[-1] = ln.strip()

    raw_choices = [c.strip() for c in choices if c is not None]
    filtered = [c for c in raw_choices if c and c != "(empty)"]
    if filtered:
        return filtered[:8]

    marker_only = re.findall(r'[㉮-㉲①-⑩]', block)
    if marker_only:
        return [m for m in marker_only]

    return []

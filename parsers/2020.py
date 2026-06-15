import re


_META_RE = re.compile(r'(?:정답|해설|참고문헌|답)\s*:?', re.M)


def _cut_at_meta(block):
    m = _META_RE.search(block)
    if not m:
        return block
    return block[:m.start()].rstrip()

def split_questions(text):
    """
    2020 exam PDF format:
    Questions start with "문 N. " (문 + space + number + period + space)
    Choices use Korean circle markers: ㉮㉯㉰㉱㉲
    """
    lines = text.splitlines()
    
    # Find all "문 N. " markers (with spaces)
    q_starts = []
    for i, ln in enumerate(lines):
        # Skip hyphenated ranges
        if re.match(r'^\s*문\s*\d+\s*[-–]\s*\d+', ln):
            continue
        # Match "문" followed by optional space, digits, optional period
        m = re.match(r'^\s*문\s*(\d{1,3})\.?\s*', ln)
        if m:
            q_num = int(m.group(1))
            q_starts.append((i, q_num))
    
    print(f"[DEBUG] Found {len(q_starts)} questions in '문 N. ' format")
    
    questions = []
    for idx, (start, num) in enumerate(q_starts):
        end = q_starts[idx+1][0] if idx+1 < len(q_starts) else len(lines)
        block = '\n'.join(lines[start:end]).strip()
        questions.append((num, block))
    
    return questions


def extract_question_text(block):
    """Return the problem stem without trailing '정답'/'해설' sections."""
    return _cut_at_meta(block).strip()


def extract_choices(block):
    """
    Extract choices from a question block.
    2020 uses Korean circle markers: ㉮㉯㉰㉱㉲
    """
    block = _cut_at_meta(block)
    lines = block.splitlines()
    inline_marker_re = re.compile(r'([㉮-㉲])')
    
    # Find choice markers
    choice_marker_re = re.compile(r'^\s*([㉮-㉲])\s+(.+)')
    
    choices = []
    for ln in lines:
        # handle inline multiple markers
        if inline_marker_re.search(ln) and len(inline_marker_re.findall(ln)) > 1:
            parts = inline_marker_re.split(ln)
            it = iter(parts)
            lead = next(it, '')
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
            marker = m.group(1)
            text = m.group(2).strip()
            if text:
                choices.append(text)
            else:
                choices.append("(empty)")
        elif ln.strip() and choices:
            # Continuation of previous choice
            if choices[-1] != "(empty)":
                choices[-1] += " " + ln.strip()
            else:
                choices[-1] = ln.strip()
    
    # Normalize
    raw_choices = [c.strip() for c in choices if c is not None]
    filtered = [c for c in raw_choices if c and c != "(empty)"]
    if filtered:
        return filtered[:6]

    marker_only = re.findall(r'[㉮-㉲①-⑤]', block)
    if marker_only:
        return [m for m in marker_only]

    return []

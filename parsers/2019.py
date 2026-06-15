import re


_END_MARKERS = re.compile(r'^\s*(?:정답|해설|참고문헌)\s*:?.*$')
_META_RE = re.compile(r'(?:정답|해설|참고문헌)\s*:?.*$')


def _cut_at_meta(block):
    matches = []
    for marker in ('정답', '해설', '참고문헌'):
        m = re.search(rf'{marker}\s*:?', block)
        if m:
            matches.append(m.start())
    if not matches:
        return block
    return block[:min(matches)].rstrip()


def extract_question_text(block):
    """Return only the problem stem and choices, excluding answer/explanation text."""
    lines = block.splitlines()
    result = []
    for ln in lines:
        if _END_MARKERS.match(ln):
            break
        result.append(ln)
    return _cut_at_meta(block).strip()

def split_questions(text):
    """
    2019 explanation PDF format:
    Questions start with "문 N. " (문 + space + number + period + space)
    Choices use Korean circle markers: ㉮㉯㉰㉱㉲
    Answer key marked: "정답: ㉮" (for example)
    """
    lines = text.splitlines()
    
    # Find all "문 N. " markers (with spaces)
    q_starts = []
    for i, ln in enumerate(lines):
        # Skip hyphenated ranges like '문 68-69.'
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


def extract_choices(block):
    """
    Extract choices from a question block.
    2019 uses Korean circle markers: ㉮㉯㉰㉱㉲
    """
    block = _cut_at_meta(block)
    # also guard against inline meta tokens inside lines
    # remove any trailing text after inline meta markers
    block = _META_RE.split(block)[0] if _META_RE.search(block) else block
    lines = block.splitlines()
    
    # Find choice markers
    choice_marker_re = re.compile(r'^\s*([㉮-㉲])\s+(.+)')
    
    choices = []
    # detect inline multiple markers in a single line
    inline_marker_re = re.compile(r'([㉮-㉲])')
    for ln in lines:
        m = choice_marker_re.match(ln)
        if m and inline_marker_re.search(ln):
            # if multiple markers on same line, split
            parts = inline_marker_re.split(ln)
            it = iter(parts)
            lead = next(it, '')
            for part in it:
                marker = part
                text_part = next(it, '')
                text = re.sub(r'^[\s\.)]+', '', text_part).strip()
                if text:
                    choices.append(f'{marker} {text}')
                else:
                    choices.append(marker)
        elif m:
            marker = m.group(1)
            text = m.group(2).strip()
            if text:
                choices.append(f'{marker} {text}')
            else:
                choices.append(marker)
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

    # Fallback to marker-only choices
    marker_only = re.findall(r'[㉮-㉲①-⑤]', block)
    if marker_only:
        return [m for m in marker_only]

    return []

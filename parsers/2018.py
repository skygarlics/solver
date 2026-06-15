import re


_META_RE = re.compile(r'(?:정답|해설|참고문헌|답)\s*:?', re.M)


def _cut_at_meta(block):
    m = _META_RE.search(block)
    if not m:
        return block
    return block[:m.start()].rstrip()


def split_questions(text):
    """
    2018 problem PDF format:
    - Uses "문 N. " format (with space after 문, period after number, space after)
    - Question text on same or next lines
    - Choices marked with ①-⑤ or ㉮-㉲
    """
    lines = text.splitlines()
    
    # Find all "문 N. " markers
    q_starts = []
    for i, ln in enumerate(lines):
        # Skip hyphenated range headers like '문 68-69.'
        if re.match(r'^\s*문\s*\d+\s*[-–]\s*\d+', ln):
            continue
        # Match "문" possibly with or without a space, digits, period, optional space
        # Examples to accept: '문 93. ', '문 93.72세', '문93.  ', '문99.MELD'
        m = re.match(r'^\s*문\s*(\d{1,3})\.\s*', ln)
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
    Extract choices from a problem block.
    Format: ①-⑤ for general type
    """
    # Remove any trailing meta (정답/해설) that may appear on same page
    block = _cut_at_meta(block)
    lines = block.splitlines()
    
    # Find choice markers (circled numbers)
    choice_patterns = [
        (r'^\s*([①-⑤])[\s\.)]', 'circle'),           # ① text
        (r'^\s*([㉮-㉲])[\s\.)]', 'korean'),          # ㉮ text
    ]
    
    choices = []
    current_marker = None
    current_text = []
    
    # Try to split inline markers if multiple appear on same line
    inline_marker_re = re.compile(r'([①-⑤㉮-㉲])')
    for ln in lines:
        # Try to find choice marker
        found = False
        for pattern, style in choice_patterns:
            m = re.match(pattern, ln)
            if m:
                # Save previous choice
                if current_marker and current_text:
                    choices.append(' '.join(current_text).strip())
                
                # Start new choice
                current_marker = m.group(1)
                rest = ln[m.end():].strip()
                current_text = [rest] if rest else []
                found = True
                break
        if not found:
            # detect inline multiple markers like '㉮ 17 ㉯ 22 ㉰ 27'
            if inline_marker_re.search(ln) and len(inline_marker_re.findall(ln)) > 1:
                parts = inline_marker_re.split(ln)
                # parts like ['', '㉮', ' 17 ', '㉯', ' 22', ...]
                it = iter(parts)
                leftover = []
                # if current_marker exists, append the leading text to it
                lead = next(it, '')
                if lead.strip() and current_marker:
                    current_text.append(lead.strip())
                for part in it:
                    marker = part
                    text_part = next(it, '')
                    if current_marker and current_text:
                        choices.append(' '.join(current_text).strip())
                    current_marker = marker
                    current_text = [text_part.strip()] if text_part.strip() else []
                continue
            
        if not found and current_marker and ln.strip():
            # Continuation of previous choice
            current_text.append(ln.strip())
    
    # Save last choice
    if current_marker and current_text:
        choices.append(' '.join(current_text).strip())
    
    # Normalize - expect 5 choices
    raw_choices = [c.strip() for c in choices if c is not None]
    filtered = [c for c in raw_choices if c and c != "(empty)"]
    if filtered:
        return filtered[:5]

    # Fallback: if markers exist but no text (image choices), return markers
    marker_only = re.findall(r'[①-⑤㉮-㉲]', block)
    if marker_only:
        return [m for m in marker_only]

    return []


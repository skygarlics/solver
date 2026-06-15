import re

def split_questions(text):
    """
    2015 problem book format:
    - OMR instruction section: "1. ", "2. ", ... "8. (OMR 카드)"
    - Actual exam section: "문1. propofol", "문2. 새로운 수면제", ..., "문100. ..."
    
    Extract questions from the actual exam section (starting with "문").
    """
    lines = text.splitlines()
    
    # Find all "문N. " markers - these are actual exam questions
    q_starts = []
    for i, ln in enumerate(lines):
        # Skip range markers like '문 68-69.' which may appear as section headers
        if re.match(r'^\s*문\s*\d+\s*[-–]\s*\d+', ln):
            continue
        # Match "문" followed by digits and optional period and optional spaces
        # Accepts: '문1. ', '문 1. ', '문1.내용', '문 1 내용'
        m = re.match(r'^\s*문\s*(\d{1,3})\.?\s*(.*)', ln)
        if m:
            q_num = int(m.group(1))
            q_starts.append((i, q_num))
    
    print(f"[DEBUG] Found {len(q_starts)} questions in 문N. format")
    
    questions = []
    for idx, (start, num) in enumerate(q_starts):
        end = q_starts[idx+1][0] if idx+1 < len(q_starts) else len(lines)
        block = '\n'.join(lines[start:end]).strip()
        questions.append((num, block))
    
    return questions


def extract_choices(block):
    """
    Extract choices from a question block.
    2015 uses circled numbers: ①②③④⑤ or Korean markers: ㉮㉯㉰㉱㉲
    """
    lines = block.splitlines()
    
    # Question text is on first line(s) until we hit a choice marker
    choice_marker_re = re.compile(r'^\s*([①-⑤㉮-㉲A-E])[\)\.:\s]')
    
    choices = []
    i = 0
    for i, ln in enumerate(lines):
        if choice_marker_re.match(ln):
            # Found first choice, extract from here
            break
    else:
        # No choices found
        return []
    
    # Extract choice lines from this point onwards
    for ln in lines[i:]:
        m = choice_marker_re.match(ln)
        if m:
            # Extract text after marker
            marker_end = m.end()
            text = ln[marker_end:].strip()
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
    
    # Normalize: limit to 5-6 choices
    choices = [c.strip() for c in choices if c and c != "(empty)"]
    if 2 <= len(choices) <= 10:
        return choices[:6]  # Cap at 6 choices

    # If we found fewer than 2 choices from line-based extraction,
    # attempt to parse inline markers that may be on the same line.
    inline_re = re.compile(r'([①-⑤㉮-㉲A-Ea-e])\s*([^①-⑤㉮-㉲A-Ea-e]+)')
    inline = inline_re.findall(block)
    if inline:
        choices = []
        for mark, txt in inline:
            t = txt.strip()
            if t:
                choices.append(f'{mark} {t}')
            else:
                choices.append(mark)
        choices = [c.strip() for c in choices if c]
        if 2 <= len(choices) <= 10:
            return choices[:6]

    # Fallback: choices may be inline on a single line like
    # '㉮ 17 ㉯ 22 ㉰ 27 ㉱ 31 ㉲ 36' — attempt to split by inline markers
    if not choices:
        inline_re = re.compile(r'([①-⑤㉮-㉲A-Ea-e])\s*([^①-⑤㉮-㉲A-Ea-e]+)')
        inline = inline_re.findall(block)
        if inline:
            choices = []
            for mark, txt in inline:
                t = txt.strip()
                if t:
                    choices.append(f'{mark} {t}')
                else:
                    choices.append(mark)
            choices = [c.strip() for c in choices if c]
            if 2 <= len(choices) <= 10:
                return choices[:6]

    return []

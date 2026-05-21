import re

def split_questions(text):
    """
    2021 explanation PDF format:
    - Uses "문 N. " format (with space after 문, before and after number)
    - Each explanation contains choices with ㉮㉯㉰㉱㉲ markers
    """
    lines = text.splitlines()
    
    # Find all "문 N. " markers (with space)
    q_starts = []
    for i, ln in enumerate(lines):
        # Skip hyphenated ranges
        if re.match(r'^\s*(?:文|문)\s*\d+\s*[-–]\s*\d+', ln):
            continue
        # Match "문" or '文' followed by optional space, digits, optional period
        m = re.match(r'^\s*(?:文|문)\s*(\d{1,3})\.?\s*', ln)
        if m:
            q_num = int(m.group(1))
            q_starts.append((i, q_num))
    
    print(f"[DEBUG] Found {len(q_starts)} explanations in '문 N. ' format")
    
    questions = []
    for idx, (start, num) in enumerate(q_starts):
        end = q_starts[idx+1][0] if idx+1 < len(q_starts) else len(lines)
        block = '\n'.join(lines[start:end]).strip()
        questions.append((num, block))
    
    return questions


def extract_choices(block):
    """
    Extract choices from an explanation block.
    Format: ㉮ text... ㉯ text... etc.
    """
    lines = block.splitlines()
    
    # Find choice markers
    choice_marker_re = re.compile(r'^\s*([㉮-㉲])\s+(.+)')
    
    choices = []
    for ln in lines:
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
    choices = [c.strip() for c in choices if c and c != "(empty)"]
    if 2 <= len(choices) <= 10:
        return choices[:6]
    
    return []

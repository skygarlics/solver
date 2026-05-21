import re

def split_questions(text):
    """
    2016 explanation PDF format:
    - General type: "문 N" format (no period in marker line)
    - R-type: "R N" format
    - Total: 94 general + 6 R-type = 100 explanations
    """
    lines = text.splitlines()
    
    # Find all question markers (both "문 N" and "R N")
    q_starts = []
    
    for i, ln in enumerate(lines):
        # Match "문" followed by digits with optional period/spaces
        m = re.match(r'^\s*문\s*(\d{1,3})\.?\s*$', ln)
        if m:
            q_num = int(m.group(1))
            q_starts.append((i, q_num, 'general'))
            continue
        
        # Match "R" followed by space and digits (no period)
        m = re.match(r'^\s*R\s+(\d{1,2})\s*$', ln)
        if m:
            q_num = 94 + int(m.group(1))  # R1-R6 become 95-100
            q_starts.append((i, q_num, 'r-type'))
    
    print(f"[DEBUG] Found {len(q_starts)} explanations: {sum(1 for t in q_starts if t[2]=='general')} general + {sum(1 for t in q_starts if t[2]=='r-type')} R-type")
    
    questions = []
    for idx, (start, num, qtype) in enumerate(q_starts):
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

import re

def split_questions(text):
    """
    2017 problem PDF format:
    - Uses "문 N. " format (with space after 문, period after number, space after)
    - Question text on same or next lines
    - Choices marked with ①-⑤ or ㉮-㉲
    """
    lines = text.splitlines()
    
    # Find all "문 N. " markers
    q_starts = []
    for i, ln in enumerate(lines):
        # Skip range markers like '문 68-69.' which denote a header for multiple questions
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
    Extract choices from a problem block.
    Format: ①-⑤ for general type
    """
    lines = block.splitlines()
    
    # Find choice markers (circled numbers)
    choice_patterns = [
        (r'^\s*([①-⑤])[\s\.)]', 'circle'),           # ① text
        (r'^\s*([㉮-㉲])[\s\.)]', 'korean'),          # ㉮ text
    ]
    
    choices = []
    current_marker = None
    current_text = []
    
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
        
        if not found and current_marker and ln.strip():
            # Continuation of previous choice
            current_text.append(ln.strip())
    
    # Save last choice
    if current_marker and current_text:
        choices.append(' '.join(current_text).strip())
    
    # Normalize - expect 5 choices
    choices = [c.strip() for c in choices if c.strip()]
    if 2 <= len(choices) <= 10:
        return choices[:5]
    
    return []


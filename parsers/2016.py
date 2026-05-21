import re

def split_questions(text):
    """
    2016 problem PDF format:
    - General type: "문 N. " format (94 questions)
    - R-type: "R N. " format with shared common choices
      * R 1~3 share common choices ①-⑧
      * R 4~6 share common choices ①-⑨
    - Total: 94 general + 6 R-type = 100 questions
    """
    lines = text.splitlines()
    
    # Pre-process: identify and remove common choice sections, extract them
    r_common_by_type = {}  # {1: choices_for_r1_3, 2: choices_for_r4_6}
    cleaned_lines = []
    
    i = 0
    while i < len(lines):
        ln = lines[i]
        
        # Detect R N~M header (common choices section)
        m = re.match(r'^\s*R\s+(\d{1,2})~(\d{1,2})\.\s+', ln)
        if m:
            r_start = int(m.group(1))
            r_end = int(m.group(2))
            common_section_type = 1 if r_start == 1 else 2  # Type 1 for R1-3, Type 2 for R4-6
            
            # Extract common choices from next lines
            common_choices_lines = []
            i += 1
            while i < len(lines):
                choice_ln = lines[i].strip()
                
                # Stop at first individual question marker
                if re.match(r'^R\s+\d+\.', choice_ln):
                    break
                
                # Collect choice lines (①-⑨)
                if re.match(r'^[①-⑨]\s+', choice_ln):
                    common_choices_lines.append(lines[i])
                
                i += 1
            
            r_common_by_type[common_section_type] = common_choices_lines
            # Continue processing from current i (which is at next question)
            continue
        
        # Regular line - keep it
        cleaned_lines.append(ln)
        i += 1
    
    # Now parse cleaned lines for questions
    q_starts = []
    
    for i, ln in enumerate(cleaned_lines):
        # Skip range markers like '문 68-69.' which are not individual question starts
        if re.match(r'^\s*문\s*\d+\s*[-–]\s*\d+', ln):
            continue
        # Match "문" followed by optional space, digits, optional period
        m = re.match(r'^\s*문\s*(\d{1,3})\.?\s*', ln)
        if m:
            q_num = int(m.group(1))
            q_starts.append((i, q_num, 'general', None))
            continue
        
        # Match "R" followed by space, digits, period (individual question)
        m = re.match(r'^\s*R\s+(\d{1,2})\.\s+', ln)
        if m:
            r_num = int(m.group(1))
            q_num = 94 + r_num  # R1-R6 become 95-100
            q_starts.append((i, q_num, 'r-type', r_num))
    
    print(f"[DEBUG] Found {len(q_starts)} questions: {sum(1 for t in q_starts if t[2]=='general')} general + {sum(1 for t in q_starts if t[2]=='r-type')} R-type")
    
    questions = []
    for idx, (start, num, qtype, r_num) in enumerate(q_starts):
        end = q_starts[idx+1][0] if idx+1 < len(q_starts) else len(cleaned_lines)
        block = '\n'.join(cleaned_lines[start:end]).strip()
        
        # For R-type questions, prepend the appropriate common choices
        if qtype == 'r-type':
            section_type = 1 if r_num <= 3 else 2
            if section_type in r_common_by_type:
                common_choices_lines = r_common_by_type[section_type]
                if common_choices_lines:
                    # Prepend the common choices BEFORE the block
                    choices_text = '\n'.join(common_choices_lines)
                    block = choices_text + '\n' + block
        
        questions.append((num, block))
    
    return questions


def extract_choices(block):
    """
    Extract choices from a problem block.
    Format: ①-⑧ for R-type, ①-⑤ for general, or ㉮-㉲ or A-E markers
    """
    lines = block.splitlines()
    
    # Find choice markers (supports up to 8 choices for R-type)
    choice_patterns = [
        (r'^\s*([①-⑧])[\s\.)\.]', 'circle_extended'),  # ①-⑧ for R-type
        (r'^\s*([①-⑤])[\s\.)]', 'circle'),             # ① text
        (r'^\s*([㉮-㉲])[\s\.)]', 'korean'),            # ㉮ text
        (r'^\s*([A-Ea-e])[\s\.)]', 'letter'),           # A text
    ]
    
    choices = []
    current_marker = None
    current_text = []
    
    for ln in lines:
        # Check for question marker (next question) - stop here
        if re.match(r'^\s*(R\s+\d+\.|文\s+\d+\.)', ln):
            if current_marker and current_text:
                choices.append(' '.join(current_text).strip())
            break
        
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
    
    # Normalize - keep up to 8 choices for R-type
    choices = [c.strip() for c in choices if c.strip()]
    if 2 <= len(choices) <= 10:
        return choices[:10]  # Allow up to 8 choices
    
    return []


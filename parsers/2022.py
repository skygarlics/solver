import re


def split_questions(text):
    """
    2022 exam PDF format:
    Questions start with "문 N. " (문 + space + number + period + space)
    Choices use Korean circle markers: ㉮㉯㉰㉱㉲
    """
    lines = text.splitlines()

    q_starts = []
    for i, ln in enumerate(lines):
        # Skip hyphenated ranges like '문 68-69.'
        if re.match(r'^\s*문\s*\d+\s*[-–]\s*\d+', ln):
            continue
        m = re.match(r'^\s*문\s*(\d{1,3})\.\s*', ln)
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


def extract_choices(block):
    """
    Extract choices from a question block.
    2022 uses Korean circle markers: ㉮㉯㉰㉱㉲
    """
    lines = block.splitlines()

    choice_marker_re = re.compile(r'^\s*([㉮-㉲])\s+(.+)')

    choices = []
    for ln in lines:
        m = choice_marker_re.match(ln)
        if m:
            text = m.group(2).strip()
            choices.append(text if text else "(empty)")
        elif ln.strip() and choices:
            if choices[-1] != "(empty)":
                choices[-1] += " " + ln.strip()
            else:
                choices[-1] = ln.strip()

    choices = [c.strip() for c in choices if c and c != "(empty)"]
    if 2 <= len(choices) <= 10:
        return choices[:6]

    return []

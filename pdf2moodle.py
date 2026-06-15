#!/usr/bin/env python3
import re
import sys
import argparse
from pathlib import Path
import pdfplumber
from lxml import etree
import importlib
from pathlib import Path


def _extract_year(stem):
    match = re.search(r'(19|20)\d{2}', stem)
    if match:
        return match.group(0)
    return stem.split('_')[0]


def split_questions(text):
    # Split by lines and locate question numbers like '1.' at line starts
    lines = text.splitlines()
    qindexes = []
    for i,ln in enumerate(lines):
        if re.match(r'^\s{0,5}(\d{1,3})\.\s', ln):
            num = int(re.match(r'^\s{0,5}(\d{1,3})\.', ln).group(1))
            qindexes.append((i, num))
    # build blocks
    questions = []
    for idx, (start, num) in enumerate(qindexes):
        end = qindexes[idx+1][0] if idx+1 < len(qindexes) else len(lines)
        block = '\n'.join(lines[start:end]).strip()
        questions.append((num, block))
    return questions


def extract_choices(block):
    # Improved heuristic: detect common choice markers including A., 1), ①, ㉮ etc.
    lines = block.splitlines()
    
    if not lines:
        return []
    
    choice_lines = []
    marker_re = re.compile(r'^\s*([A-Da-d]|[0-9]{1,2}|[①②③④⑤⑥⑦⑧⑨⑩㉮㉯㉰㉱㉲])(?:[\)\.]|\s)')
    
    i = 0
    while i < len(lines):
        ln = lines[i]
        m = marker_re.match(ln)
        if m:
            # capture the marker and the rest of this line after the marker
            # keep the marker (e.g., ㉮, ①, A) as part of the choice text
            marker = m.group(1)
            rest = ln[m.end():].strip()
            first = (marker + (' ' + rest if rest else '')).strip()
            parts = [first]
            j = i + 1
            # collect continuation lines until next marker or blank line indicating separation
            while j < len(lines) and not marker_re.match(lines[j]) and lines[j].strip() != '':
                parts.append(lines[j].strip())
                j += 1
            choice_lines.append(' '.join(parts).strip())
            i = j
        else:
            i += 1
    
    # fallback: short non-empty consecutive lines as choices
    if not choice_lines:
        candidates = [ln.strip() for ln in lines if ln.strip()]
        short = [c for c in candidates if len(c) < 120]
        if 2 <= len(short) <= 8:
            choice_lines = short
    
    return choice_lines


def make_quiz(questions, title="Imported quiz", question_text_extractor=None, choices_extractor=None, category_name=None):
    quiz = etree.Element('quiz')

    category_name = category_name or title
    category_question = etree.SubElement(quiz, 'question', type='category')
    category = etree.SubElement(category_question, 'category')
    category_text = etree.SubElement(category, 'text')
    category_text.text = f'$course$/{category_name}'

    for num, block in questions:
        if choices_extractor is not None:
            choices = choices_extractor(block)
        else:
            choices = extract_choices(block)
        
        # Remove choice lines from block to get clean question text
        if question_text_extractor is not None:
            block_without_choices = question_text_extractor(block)
        else:
            block_without_choices = _remove_choices_from_block(block)
        
        qtype = 'multichoice' if choices else 'description'
        q = etree.SubElement(quiz, 'question', type=qtype)
        name = etree.SubElement(q, 'name')
        t = etree.SubElement(name, 'text')
        t.text = f'Question {num}'
        qt = etree.SubElement(q, 'questiontext', format='html')
        text_el = etree.SubElement(qt, 'text')
        # Use CDATA for HTML-ish safe text
        text_el.text = etree.CDATA(block_without_choices.replace('\n','<br/>'))
        if qtype == 'multichoice':
            # default properties
            etree.SubElement(q, 'shuffleanswers').text = '1'
            etree.SubElement(q, 'single').text = 'true'
            etree.SubElement(q, 'answernumbering').text = 'abc'
            for ch in choices:
                ans = etree.SubElement(q, 'answer', fraction='0')
                atext = etree.SubElement(ans, 'text')
                atext.text = etree.CDATA(ch)
                feedback = etree.SubElement(ans, 'feedback', format='html')
                etree.SubElement(feedback, 'text').text = ''
        else:
            # description type: nothing more
            etree.SubElement(q, 'usecase').text = '0'
    return quiz


def _remove_choices_from_block(block):
    """Remove choice lines (①-⑨, ㉮-㉲, A-E) from block text"""
    lines = block.splitlines()
    result = []
    choice_re = re.compile(r'^\s*([①-⑨㉮-㉲A-Ea-e])\s+')
    
    for ln in lines:
        if not choice_re.match(ln):
            result.append(ln)
    
    # Join and clean up
    text = '\n'.join(result).strip()
    # Remove multiple blank lines
    while '\n\n\n' in text:
        text = text.replace('\n\n\n', '\n\n')
    return text


def write_xml(root, outpath):
    tree = etree.ElementTree(root)
    tree.write(outpath, encoding='utf-8', xml_declaration=True, pretty_print=True)


def main():
    ap = argparse.ArgumentParser(description='Convert PDF problems to Moodle XML (heuristic)')
    ap.add_argument('--input', '-i', required=True, help='Input PDF file')
    ap.add_argument('--output', '-o', required=True, help='Output XML file')
    ap.add_argument('--parser', '-p', required=False, help='Parser module name (parsers.YEAR) to use')
    args = ap.parse_args()

    pdf = Path(args.input)
    if not pdf.exists():
        print('Input PDF not found:', pdf)
        sys.exit(2)

    # extract text
    fulltext = []
    with pdfplumber.open(str(pdf)) as p:
        for pg in p.pages:
            txt = pg.extract_text() or ''
            fulltext.append(txt)
    text = '\n\n'.join(fulltext)

    # load parser
    parser = None
    if args.parser:
        try:
            parser = importlib.import_module(args.parser)
            print(f"[OK] Loaded explicit parser: {args.parser}")
        except Exception as e:
            print(f"[ERROR] Failed to load explicit parser {args.parser}: {e}")
            parser = None
    if parser is None:
        # try per-file parser by stem (e.g., '2015')
        stem = Path(args.input).stem
        year = _extract_year(stem)
        
        # Check if this is an explanation file (해설집)
        if '해설' in stem or 'explanation' in stem:
            # Try explanation-specific parser first
            modname = f'parsers.{year}_explanation'
            try:
                parser = importlib.import_module(modname)
                print(f"[OK] Loaded explanation parser: {modname}")
            except Exception as e:
                print(f"[INFO] No explanation parser for {year}, trying standard parser")
        
        if parser is None:
            modname = f'parsers.{year}'
            try:
                parser = importlib.import_module(modname)
                print(f"[OK] Loaded year-specific parser: {modname}")
            except Exception as e:
                print(f"[ERROR] Failed to load year parser {modname}: {e}")
                try:
                    parser = importlib.import_module('parsers.default_parser')
                    print(f"[OK] Loaded default parser")
                except Exception as e2:
                    print(f"[ERROR] Failed to load default parser: {e2}")
                    parser = None

    if parser and hasattr(parser, 'split_questions'):
        print(f"Using {parser.__name__} parser")
        questions = parser.split_questions(text)
    else:
        print("Using built-in default parser (pdf2moodle.py)")
        questions = split_questions(text)
    question_text_extractor = getattr(parser, 'extract_question_text', None) if parser else None
    choices_extractor = getattr(parser, 'extract_choices', None) if parser else None
    quiz = make_quiz(
        questions,
        title=pdf.stem,
        question_text_extractor=question_text_extractor,
        choices_extractor=choices_extractor,
        category_name=_extract_year(pdf.stem),
    )
    write_xml(quiz, args.output)
    print('Wrote', args.output, 'with', len(questions), 'questions')


if __name__ == '__main__':
    main()

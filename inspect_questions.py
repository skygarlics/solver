#!/usr/bin/env python3
"""
Simple script to inspect generated Moodle XML files and export to CSV for debugging.
"""
import os
import csv
from lxml import etree
from pathlib import Path

def inspect_xml_to_csv(xml_file, output_csv):
    """Extract questions and choices from Moodle XML and write to CSV."""
    try:
        tree = etree.parse(xml_file)
        root = tree.getroot()
    except Exception as e:
        print(f"Error parsing {xml_file}: {e}")
        return 0
    
    questions = root.findall('.//question')
    rows = []
    
    for idx, q in enumerate(questions, 1):
        q_type = q.get('type', 'unknown')
        
        # Extract question text
        qtext_elem = q.find('.//questiontext/text')
        qtext = qtext_elem.text if qtext_elem is not None and qtext_elem.text else "[no text]"
        # Truncate to 80 chars for readability
        qtext_short = qtext[:80].replace('\n', ' ').replace('<br/>', ' ')
        
        # Extract choices and correct answer (for multichoice)
        if q_type == 'multichoice':
            answers = q.findall('.//answer')
            for choice_idx, ans in enumerate(answers, ord('A')):
                ans_text = ans.find('.//text')
                ans_text_str = ans_text.text if ans_text is not None and ans_text.text else "[empty]"
                ans_text_str = ans_text_str[:60].replace('\n', ' ').replace('<br/>', ' ')
                
                fraction = ans.get('fraction', '0')
                is_correct = '✓' if fraction == '100' else ''
                
                rows.append({
                    'Num': idx,
                    'Type': q_type,
                    'Question': qtext_short,
                    'Choice': chr(choice_idx),
                    'Answer': ans_text_str,
                    'Correct': is_correct
                })
        else:  # description or other
            rows.append({
                'Num': idx,
                'Type': q_type,
                'Question': qtext_short,
                'Choice': '-',
                'Answer': '-',
                'Correct': '-'
            })
    
    # Write to CSV
    if rows:
        with open(output_csv, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['Num', 'Type', 'Question', 'Choice', 'Answer', 'Correct'])
            writer.writeheader()
            writer.writerows(rows)
        print(f"✓ {xml_file} → {output_csv} ({len(set(q['Num'] for q in rows))} questions)")
        return len(set(q['Num'] for q in rows))
    else:
        print(f"✗ {xml_file} → No questions found")
        return 0

def main():
    output_dir = Path('d:/coding/solver/probs/moodle_xml_output')
    if not output_dir.exists():
        print("Output directory not found!")
        return
    
    # Process all .moodle.xml files (excluding .answered.xml for now)
    xml_files = sorted(output_dir.glob('*.moodle.xml'))
    xml_files = [f for f in xml_files if '.answered' not in f.name]
    
    total_q = 0
    for xml_file in xml_files:
        csv_file = xml_file.with_name(xml_file.stem + '.csv')
        q_count = inspect_xml_to_csv(str(xml_file), str(csv_file))
        total_q += q_count
    
    print(f"\n📊 Total: {total_q} questions extracted to CSV files.")
    print("CSV files saved in probs/moodle_xml_output/ — open with Excel or text editor.")

if __name__ == '__main__':
    main()

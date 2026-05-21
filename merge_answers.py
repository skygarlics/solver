#!/usr/bin/env python3
"""
Merge answers from explanation PDF into problem XML.
Reads answer keys from explanation PDF and updates problem XML with correct answers.
"""

import pdfplumber
import re
from lxml import etree
from pathlib import Path
import argparse


def extract_answer_key(explanation_pdf_path):
    """
    Extract answer key from explanation PDF.
    Format: "1 ㉯ 26 ㉱ 51 ㉮..." (question_number + answer_marker on same line)
    
    Returns: {question_number: answer_marker}
    """
    answer_key = {}
    
    with pdfplumber.open(explanation_pdf_path) as pdf:
        text = ""
        for page in pdf.pages:
            text += page.extract_text() + "\n"
        
        lines = text.splitlines()
        
        # Find lines with answer key format (number + marker repeating)
        # Pattern: numbers and markers like "1 ㉯ 26 ㉱ ..."
        for line in lines[:100]:  # Answer key usually in first pages
            line = line.strip()
            if not line:
                continue
            
            # Match pattern like "1 ㉯ 26 ㉱ 51 ㉮"
            # Split by spaces and process in pairs
            parts = line.split()
            i = 0
            while i < len(parts) - 1:
                # Try to parse as number + marker
                if parts[i].isdigit():
                    q_num = int(parts[i])
                    marker = parts[i + 1]
                    
                    # Validate marker is one of the answer choices
                    if marker in ['㉮', '㉯', '㉰', '㉱', '㉲']:
                        answer_key[q_num] = marker
                        i += 2
                    else:
                        i += 1
                else:
                    i += 1
    
    print(f"[DEBUG] Extracted {len(answer_key)} answers from key")
    if answer_key:
        first_10 = [(q, a) for q, a in sorted(answer_key.items())[:10]]
        print(f"  Sample: {first_10}")
    
    return answer_key


def marker_to_index(marker):
    """Convert marker (㉮-㉲) to choice index (0-4)"""
    markers = ['㉮', '㉯', '㉰', '㉱', '㉲']
    try:
        return markers.index(marker)
    except ValueError:
        return None


def merge_answers(problem_xml_path, answer_key):
    """
    Update problem XML with answer key.
    Sets fraction="100" for correct answers, fraction="0" for others.
    """
    tree = etree.parse(str(problem_xml_path))
    root = tree.getroot()
    
    questions = root.findall('.//question')
    updated_count = 0
    
    for q_idx, question in enumerate(questions, 1):
        # Get question number from XML
        # Look for question text that starts with "문N."
        q_text_elem = question.find('.//questiontext//text')
        if q_text_elem is not None and q_text_elem.text:
            # Extract question number from text
            match = re.search(r'문(\d+)', q_text_elem.text)
            if match:
                q_num = int(match.group(1))
                
                if q_num in answer_key:
                    correct_marker = answer_key[q_num]
                    correct_idx = marker_to_index(correct_marker)
                    
                    if correct_idx is not None:
                        # Update answer fractions
                        answers = question.findall('.//answer')
                        for a_idx, answer in enumerate(answers):
                            if a_idx == correct_idx:
                                answer.set('fraction', '100')
                            else:
                                answer.set('fraction', '0')
                        
                        updated_count += 1
    
    print(f"[DEBUG] Updated {updated_count}/{len(questions)} questions with correct answers")
    return tree


def main():
    parser = argparse.ArgumentParser(
        description='Merge answers from explanation PDF into problem XML'
    )
    parser.add_argument('-p', '--problem', required=True, 
                       help='Problem PDF or XML file')
    parser.add_argument('-e', '--explanation', required=True,
                       help='Explanation PDF file')
    parser.add_argument('-o', '--output', required=True,
                       help='Output XML file (merged)')
    
    args = parser.parse_args()
    
    problem_path = Path(args.problem)
    explanation_path = Path(args.explanation)
    output_path = Path(args.output)
    
    # If problem_path is PDF, convert to XML first
    if problem_path.suffix.lower() == '.pdf':
        import subprocess
        temp_xml = problem_path.with_suffix('.temp.xml')
        print(f"Converting {problem_path.name} to XML...")
        subprocess.run(['python.exe', 'pdf2moodle.py', '-i', str(problem_path), '-o', str(temp_xml)], 
                      check=True)
        problem_xml_path = temp_xml
    else:
        problem_xml_path = problem_path
    
    # Extract answers from explanation PDF
    print(f"Extracting answers from {explanation_path.name}...")
    answer_key = extract_answer_key(explanation_path)
    
    # Merge into problem XML
    print(f"Merging answers into {problem_xml_path.name}...")
    tree = merge_answers(problem_xml_path, answer_key)
    
    # Write output
    tree.write(output_path, encoding='UTF-8', xml_declaration=True, pretty_print=True)
    print(f"✓ Wrote {output_path} with {len(answer_key)} answers")


if __name__ == '__main__':
    main()

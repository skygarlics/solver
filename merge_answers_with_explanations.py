#!/usr/bin/env python3
"""
Merge answers AND explanations from explanation PDF into problem XML.
- Reads answer key
- Extracts explanation for each choice (㉮-㉲)
- Updates problem XML with correct answers and choice explanations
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
        for line in lines[:100]:  # Answer key usually in first pages
            line = line.strip()
            if not line:
                continue
            
            parts = line.split()
            i = 0
            while i < len(parts) - 1:
                # Check for "N marker" pattern (both regular "N" and "R N" patterns)
                if parts[i].isdigit() or parts[i] == 'R':
                    if parts[i] == 'R' and i + 1 < len(parts) and parts[i + 1].isdigit():
                        # R-type: "R 1 ①" -> q_num = 94 + 1 = 95
                        r_num = int(parts[i + 1])
                        q_num = 94 + r_num
                        if i + 2 < len(parts):
                            marker = parts[i + 2]
                            if marker in ['①', '②', '③', '④', '⑤', '⑥', '⑦', '⑧']:
                                answer_key[q_num] = marker
                            i += 3
                        else:
                            i += 1
                    else:
                        # Regular: "1 ㉮" 
                        q_num = int(parts[i])
                        marker = parts[i + 1]
                        
                        if marker in ['㉮', '㉯', '㉰', '㉱', '㉲']:
                            answer_key[q_num] = marker
                            i += 2
                        else:
                            i += 1
                else:
                    i += 1
    
    print(f"[DEBUG] Extracted {len(answer_key)} answers from key")
    return answer_key


def extract_explanations(explanation_pdf_path):
    """
    Extract full explanations for each question including all choice descriptions.
    
    Returns: {question_number: {choice_marker: explanation_text}}
    """
    explanations = {}
    
    with pdfplumber.open(explanation_pdf_path) as pdf:
        text = ""
        for page in pdf.pages:
            text += page.extract_text() + "\n"
        
        lines = text.splitlines()
        
        # Find question sections - multiple formats
        q_starts = []
        for i, ln in enumerate(lines):
            ln_stripped = ln.strip()
            
            # Try exact formats: "문 3", "문3", "문1.", "文 3", etc.
            # Accept optional period/dot at end
            m = re.match(r'^(?:문|文)\s*(\d{1,3})\.?\s*$', ln_stripped)
            if m:
                q_num = int(m.group(1))
                # Only consider valid question numbers (1-100)
                if 1 <= q_num <= 100:
                    q_starts.append((i, q_num))
        
        print(f"[DEBUG] Found {len(q_starts)} explanation sections")
        
        # Extract each question's explanation
        for idx, (start, q_num) in enumerate(q_starts):
            # Find end: either next question or end of file
            end = q_starts[idx+1][0] if idx+1 < len(q_starts) else len(lines)
            section_lines = lines[start:end]
            
            # Extract choices and main explanation text
            explanations[q_num] = extract_choices_and_text(section_lines)
            
            # If no choice explanations found, try to extract as unified explanation
            if not explanations[q_num]:
                # Collect all non-empty, non-reference lines as unified explanation
                text_lines = []
                for ln in section_lines[1:]:  # Skip the question header line
                    ln_s = ln.strip()
                    if ln_s and not ln_s.startswith('참'):
                        text_lines.append(ln_s)
                    elif ln_s.startswith('참'):
                        break  # Stop at references
                
                if text_lines:
                    unified_text = ' '.join(text_lines)
                    # Store as generic explanation (use marker 'all' for display)
                    explanations[q_num] = {'all': unified_text}
    
    return explanations


def extract_choices_and_text(section_lines):
    """
    Extract choice explanations from a question section.
    Returns: {choice_marker: explanation_text}
    
    If no choice markers found (㉮-㉲), return empty dict and let caller handle unified text.
    """
    choices = {}
    current_marker = None
    current_text = []
    
    for ln in section_lines:
        # Check if line starts with a choice marker (㉮-㉲)
        m = re.match(r'^\s*([㉮-㉲])\s+(.+)', ln)
        if m:
            # Save previous choice
            if current_marker:
                choices[current_marker] = ' '.join(current_text).strip()
            
            # Start new choice
            current_marker = m.group(1)
            current_text = [m.group(2).strip()]
        elif current_marker and ln.strip() and not ln.strip().startswith('참'):
            # Continuation of current choice explanation
            current_text.append(ln.strip())
        elif not current_marker and ln.strip() and not ln.strip().startswith('문') and not ln.strip().startswith('参'):
            # This might be the main explanation text before choices
            if not ln.strip().startswith('참'):
                pass  # Will be collected as unified text by caller
    
    # Save last choice
    if current_marker:
        choices[current_marker] = ' '.join(current_text).strip()
    
    return choices


def marker_to_index(marker):
    """
    Convert marker (㉮-㉲ or ①-⑧) to choice index.
    - ㉮-㉲ (0-4) for general questions with 5 choices
    - ①-⑧ (0-7) for R-type questions with up to 8 choices
    """
    # General type markers
    general_markers = ['㉮', '㉯', '㉰', '㉱', '㉲']
    if marker in general_markers:
        return general_markers.index(marker)
    
    # R-type markers
    r_type_markers = ['①', '②', '③', '④', '⑤', '⑥', '⑦', '⑧']
    if marker in r_type_markers:
        return r_type_markers.index(marker)
    
    return None


def merge_answers_and_explanations(problem_xml_path, answer_key, explanations):
    """
    Update problem XML with answer keys and choice explanations.
    Sets fraction="100" for correct answers, adds explanations to feedback.
    """
    tree = etree.parse(str(problem_xml_path))
    root = tree.getroot()
    
    questions = root.findall('.//question')
    updated_count = 0
    
    for q_idx, question in enumerate(questions, 1):
        # Get question number from XML
        q_text_elem = question.find('.//questiontext//text')
        if q_text_elem is not None and q_text_elem.text:
            # Extract question number (supports "문N", "문 N", and "R N" formats)
            # First try R-type
            match = re.search(r'^R\s+(\d+)', q_text_elem.text)
            if match:
                r_num = int(match.group(1))
                q_num = 94 + r_num  # R1-R6 become 95-100
            else:
                # Try general type
                match = re.search(r'문\s*(\d+)', q_text_elem.text)
                if match:
                    q_num = int(match.group(1))
                else:
                    q_num = None
            
            if q_num is not None and q_num in answer_key:
                correct_marker = answer_key[q_num]
                correct_idx = marker_to_index(correct_marker)
                
                if correct_idx is not None:
                    # Update answers with fraction and feedback
                    answers = question.findall('.//answer')
                    
                    # Get choice explanations if available
                    choice_explanations = explanations.get(q_num, {})
                    
                    # Determine marker set based on question type
                    is_r_type = q_num > 94
                    if is_r_type:
                        markers = ['①', '②', '③', '④', '⑤', '⑥', '⑦', '⑧']
                    else:
                        markers = ['㉮', '㉯', '㉰', '㉱', '㉲']
                    
                    # Check if we have a unified explanation
                    unified_explanation = choice_explanations.get('all', '')
                    
                    for a_idx, answer in enumerate(answers):
                        marker = markers[a_idx] if a_idx < len(markers) else None
                        
                        # Set correct answer
                        if a_idx == correct_idx:
                            answer.set('fraction', '100')
                        else:
                            answer.set('fraction', '0')
                        
                        # Add explanation as feedback
                        feedback_elem = answer.find('.//feedback')
                        if feedback_elem is not None:
                            text_elem = feedback_elem.find('text')
                            if text_elem is None:
                                text_elem = etree.SubElement(feedback_elem, 'text')
                            
                            # Try to get explanation for this specific choice
                            if marker and marker in choice_explanations:
                                explanation = choice_explanations[marker]
                            elif unified_explanation:
                                # Use unified explanation for all choices when per-choice text is unavailable.
                                explanation = unified_explanation
                            else:
                                explanation = ''
                            
                            if explanation:
                                text_elem.text = explanation
                            else:
                                text_elem.text = ''
                        
                        updated_count += 1
    
    print(f"[DEBUG] Updated {updated_count}/{len(questions)} questions with answers and explanations")
    return tree


def main():
    parser = argparse.ArgumentParser(
        description='Merge answers and explanations from explanation PDF into problem XML'
    )
    parser.add_argument('-p', '--problem', required=True, 
                       help='Problem XML file')
    parser.add_argument('-e', '--explanation', required=True,
                       help='Explanation PDF file')
    parser.add_argument('-o', '--output', required=True,
                       help='Output XML file (merged)')
    
    args = parser.parse_args()
    
    problem_path = Path(args.problem)
    explanation_path = Path(args.explanation)
    output_path = Path(args.output)
    
    # Extract answers and explanations
    print(f"Extracting answers from {explanation_path.name}...")
    answer_key = extract_answer_key(explanation_path)
    
    print(f"Extracting explanations from {explanation_path.name}...")
    explanations = extract_explanations(explanation_path)
    
    # Merge into problem XML
    print(f"Merging answers and explanations into {problem_path.name}...")
    tree = merge_answers_and_explanations(problem_path, answer_key, explanations)
    
    # Write output
    tree.write(output_path, encoding='UTF-8', xml_declaration=True, pretty_print=True)
    print(f"[OK] Wrote {output_path} with {len(answer_key)} questions")


if __name__ == '__main__':
    main()

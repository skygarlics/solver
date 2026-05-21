#!/usr/bin/env python3
import glob
from pathlib import Path
import subprocess
import os

ROOT = Path(__file__).resolve().parent
PROBS = ROOT / 'probs'
OUT = PROBS / 'moodle_xml_output'

def run():
    pdfs = sorted(PROBS.glob('*.pdf'))
    for pdf in pdfs:
        name = pdf.stem
        # Process ALL PDFs - both problem books (문제집) and explanation books (해설집)
        out_xml = OUT / f'{name}.moodle.xml'
        print('Converting', pdf.name)
        subprocess.run([str(ROOT / '.venv' / 'Scripts' / 'python.exe'), str(ROOT / 'pdf2moodle.py'), '-i', str(pdf), '-o', str(out_xml)], check=True)
        
        # For problem books only, apply answers from corresponding explanation PDF
        if '해설' not in name:  # This is a problem book (문제집)
            # find corresponding explanation PDF (해설집)
            sol = PROBS / (name.replace('문제집','해설집') + '.pdf')
            if not sol.exists():
                # try substitute pattern for other year formats
                sol = PROBS / (name.split('_')[0] + '_전공의자율평가_해설집.pdf')
            if not sol.exists():
                # try other format variations
                parts = name.split('_')
                year = parts[0]
                sol = PROBS / (year + '_전공의_수련평가시험.pdf')
            if not sol.exists():
                sol = None
            
            if sol and sol.exists():
                answered = OUT / f'{name}.answered.xml'
                print(' Applying answers from', sol.name)
                subprocess.run([str(ROOT / '.venv' / 'Scripts' / 'python.exe'), str(ROOT / 'apply_answers.py'), str(out_xml), str(sol), str(answered)], check=True)
            else:
                print(' No solution PDF found for', pdf.name)
        # find 해설집 with similar year
        sol = PROBS / (name.replace('문제집','해설집') + '.pdf')
        if not sol.exists():
            # try substitute pattern
            sol = PROBS / (name.split('_')[0] + '_전공의자율평가_해설집.pdf')
        if sol.exists():
            answered = OUT / f'{name}.answered.xml'
            print(' Applying answers from', sol.name)
            subprocess.run([str(ROOT / '.venv' / 'Scripts' / 'python.exe'), str(ROOT / 'apply_answers.py'), str(out_xml), str(sol), str(answered)], check=True)
        else:
            print(' No solution PDF found for', pdf.name)

if __name__ == '__main__':
    run()

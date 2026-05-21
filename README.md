# PDF → Moodle XML converter

Simple heuristic converter to extract numbered questions from PDFs and produce Moodle XML.

Usage:

1. Create virtualenv and install dependencies:

```bash
d:/coding/solver/.venv/Scripts/python.exe -m pip install -r requirements.txt
```

2. Run converter:

```bash
d:/coding/solver/.venv/Scripts/python.exe pdf2moodle.py -i probs/2015_전공의자율평가_문제집.pdf -o probs/moodle_xml_output/2015.moodle.xml
```

Notes:
- This is a heuristic extractor; verify and correct generated XML in the output folder.

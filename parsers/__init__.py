"""Parsers package for per-PDF parsing rules.
Each parser module should expose two functions:
- split_questions(text) -> list of (number:int, block:str)
- extract_choices(block) -> list of choice strings

If a parser for a given PDF isn't found, pdf2moodle will use the default heuristics.
"""

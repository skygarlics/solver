import importlib


_base = importlib.import_module('parsers.2023')

split_questions = _base.split_questions
extract_question_text = _base.extract_question_text
extract_choices = _base.extract_choices
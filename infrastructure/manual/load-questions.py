"""Load the quiz bank into the two DynamoDB tables made by hand (Step 5).

Usage:
  python infrastructure/manual/load-questions.py --check-only
  python infrastructure/manual/load-questions.py quiz-questions quiz-answers
"""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
source = (root / 'data/quiz-data.js').read_text(encoding='utf-8-sig')
assignment = source.split('window.QUIZ_DATA', 1)[1].split('=', 1)[1]
bank, _ = json.JSONDecoder().raw_decode(assignment.lstrip())

questions, answers = [], []
for quiz_set in bank['sets']:
    for q in quiz_set['questions']:
        key = {'setId': quiz_set['id'], 'number': q['number']}
        # Questions table: everything EXCEPT the correct answer and explanation
        questions.append({**{k: v for k, v in q.items() if k not in {'correct', 'explanation'}}, **key})
        # Answers table: only the correct answer, allowed letters, explanation
        answers.append({**key, 'correct': q['correct'],
                        'allowedChoices': [o['letter'] for o in q['options']],
                        'explanation': q.get('explanation', '')})

if len({(q['setId'], q['number']) for q in questions}) != len(questions):
    raise SystemExit('Duplicate question keys; nothing written.')

args = sys.argv[1:]
if args == ['--check-only']:
    print(f'OK: {len(questions)} questions in {len(bank["sets"])} sets. No AWS calls made.')
    raise SystemExit(0)
if len(args) != 2:
    raise SystemExit(__doc__)

import boto3
db = boto3.resource('dynamodb', region_name='us-east-1')
for name, items in [(args[0], questions), (args[1], answers)]:
    table = db.Table(name)
    table.wait_until_exists()
    with table.batch_writer() as batch:
        for item in items:
            batch.put_item(Item=item)
    print(f'Loaded {len(items)} items into {name}')

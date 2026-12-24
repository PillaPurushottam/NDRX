import json
with open('backend/evaluation/evaluation_report.json', 'r', encoding='utf-8') as f:
    r = json.load(f)
print('Total:', r['total'], 'Correct:', r['correct'], 'Accuracy:', r['accuracy'])
print('Per language:', {k: round(v['accuracy'],1) for k,v in r['per_language'].items()})
print('Per action:', {k: round(v['accuracy'],1) for k,v in r['per_action'].items()})
print('no_reply:', r['no_reply'])
print('stop:', r['stop'])
print('abuse_closed:', r['abuse_closed'])
print('Failure cases:', len(r['failure_cases']))
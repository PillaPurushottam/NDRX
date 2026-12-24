with open('backend/app/agents/workflows/address_issue.py', 'r', encoding='utf-8') as f:
    content = f.read()
start = content.find('"ta": {')
if start != -1:
    depth = 0
    end = start
    for i in range(start, len(content)):
        if content[i] == '{':
            depth += 1
        elif content[i] == '}':
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    from pathlib import Path
    output_path = Path('artifacts/logs/ta_section.txt')
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open('w', encoding='utf-8') as out:
        out.write(content[start:end])
    print(f'Found ta section, length: {end - start}')
else:
    print('Not found')

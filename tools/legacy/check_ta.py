with open('backend/app/agents/workflows/not_reachable.py', 'r', encoding='utf-8') as f:
    content = f.read()
idx = content.find('"ta":')
if idx != -1:
    print(content[idx:idx+200])
else:
    print("Not found")
with open('frontend/src/i18n.ts', 'r', encoding='utf-8') as f:
    content = f.read()
idx = content.find('"ta"')
if idx == -1:
    print("Not found")
else:
    print(f"Found at {idx}")
    print(repr(content[idx:idx+50]))
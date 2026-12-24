with open('backend/app/api/middleware/auth.py', 'r', encoding='utf-8') as f:
    content = f.read()
print(f"File length: {len(content)}")
print(f"Contains 'provided_key': {'provided_key' in content}")
print(f"Contains 'request.body': {'request.body()' in content}")
print(f"Contains '_json.loads': {'_json.loads' in content}")
print("--- First 100 chars after 'api_key = settings':")
idx = content.find('api_key = settings')
if idx >= 0:
    print(repr(content[idx:idx+200]))
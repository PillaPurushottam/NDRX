with open('backend/app/api/middleware/auth.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()
for i, line in enumerate(lines, 1):
    if 'provided_key' in line or 'api_key' in line or 'raise HTTPException' in line or 'await call_next' in line:
        print(f"{i}: {line.rstrip()}")
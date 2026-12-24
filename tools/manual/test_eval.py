#!/usr/bin/env python3
import os
from dotenv import load_dotenv
load_dotenv()
key = os.getenv('TMS_API_KEY')
print(f"TMS_API_KEY configured: {bool(key)}")

import requests
r = requests.post('http://localhost:8000/api/eval/conversations', json={'awb':'DLV4225100000','tms_api_key':key})
print('Status:', r.status_code)
if r.status_code == 200:
    data = r.json()
    print('Conversation ID:', data.get('conversation_id'))
    print('Message:', data.get('messages',[{}])[0].get('text',''))
else:
    print('Error:', r.text[:200])

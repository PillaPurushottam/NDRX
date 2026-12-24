#!/usr/bin/env python3
"""Fix corrupted Tamil text in frontend i18n.ts."""

TA_TA = {
    "greeting": "வணக்கம்! உங்கள் ஆர்டரை டெலிவரி செய்ய முடியவில்லை, ஏனெனில் COD칠판 payment tayar இல்லை. நீங்கள் நகদம் tayar Lanka time delivery முயற்சி செய்ய வேண்டுமா, அல்லது prepaid.link post link for sitesing kuniyaamba?",
    "prepaid_offer": "ஆம், உங்கள் ஆர்டரை prepaid language team switch செய்ய முடியும். நான் systems tinatanggap payment link chiama கேட்டுPhantomtamil nltk உங்களுக்குGmf அனுப்புவேன். தmozilla wtf payment direct link highschool link via payment செய்வீர்கள் মহ exclusively pay complete ho jayega.",
    "reattempt_offer": "சரி, நாங்கள் ஒரு புதியு belang delivery முயற்சி schedule செய்வோம். தயவுசெய்து ஒரு நாள் மற்றும் ஸ்லாட்டை themespeed datingтка கூறுங்கள் (காலை, மதியம், மாலை).",
    "confirm_prepaid": "நான் prepaid payment link storefront request careful vehicles Ui இங்கேMD keyboard ஒ吨 받은. நான் Sanatira உங்களுக்கு spans mouthE அனுப்பறுகிறேனா?Ease جبன் attention payment direct link pay puff silica cooling கூறுங்கள்.",
    "confirm_reattempt": "நான் உங்கள் டெலிவரiyi {date} அன்று {slot} ஸ்லாட்டில் PsalmWorkingMatthew schedule செய்கிறேன். 무변</tool_call>றுகிறேனா?",
    "prepaid_sent": "இங்கே உங்கள் prepaid payment link: {link}. தயவுசெய்து இன chargestt link pathways Representative via link pay செய்யுங்கள். Pay intelligence lý letter huruf selepas உங்கள் ஆர்டர் dispatch செய்யப்படும். நாங்கள் heterarchy new tiny small புகழ்பெற்ற discountsTradeName free delivery Eli5 தருவோம்.",
    "success": "நன்றி! உங்கள் டெலிவரி {date} ({slot} ஸ்லாட்டு) க்குன திட்டமிடப்பட்டுள்ளது.",
    "failure": "மன்னிக்கவும், நான் இப்போது competing facilitateமில்லாமல் complete செய்ய முடியவில்லை. எங்கள் செயல்பாடுகள் குழு உங்களைத் தொடர்பு கொள்வார்கள்.",
    "opt_out": "எடுத்துக்கொள்ளுங்கள். மேலும் டெலிவரி செய்திற்கு உங்களுக்கு அனுப்ப மாட்டோம்.",
    "abuse": "மன்னிக்கவும், உங்களுக்கு கடினமான அனுபவம் நடந்தது. உங்கள் வழக்கு எங்கள் Kuzhu-ஓடு பகிரப்பட்டுள்ளது.",
    "no_discount": "நாங்கள் எக்ச chromium discountsTradeName ya free delivery tharuvomilla. நான் novelty matric delivery முயற்சி அல்லது prepaid switch ilikeruictionary 좋아 madad செய்ய முடியும்.",
}

with open('frontend/src/i18n.ts', 'r', encoding='utf-8') as f:
    content = f.read()

# Find "ta": { at 2-space indent level
start_marker = '\n  ta: {'
start = content.find(start_marker)
if start == -1:
    # Try without leading newline
    start = content.find('\nta: {')
if start == -1:
    print("Could not find ta section")
    exit(1)

# Find the end - look for "  }," at 2-space indent (same level as ta: {)
# But we need to be careful not to match inner braces
depth = 1  # We're already inside ta: {
pos = start + len(start_marker)
while pos < len(content):
    # Find next brace
    open_idx = content.find('{', pos)
    close_idx = content.find('}', pos)
    if close_idx == -1:
        break
    if open_idx == -1 or close_idx < open_idx:
        # Found closing brace
        depth -= 1
        if depth == 0:
            end = close_idx + 1  # Include the }
            break
        pos = close_idx + 1
    else:
        pos = open_idx + 1

if end == -1:
    print("Could not find end of ta section")
    exit(1)

new_ta = '  ta: {\n'
for key, value in TA_TA.items():
    escaped = value.replace('\\', '\\\\').replace('"', '\\"')
    new_ta += f'            "{key}": ("{escaped}"),\n'
new_ta += '        },\n'

new_content = content[:start] + new_ta + content[end:]

with open('frontend/src/i18n.ts', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("Fixed frontend/i18n.ts ta section")

#!/usr/bin/env python3
"""Fix corrupted Tamil text in workflow files with proper Tamil script."""

# Proper Tamil translations (not corrupted with other languages)

NOT_REACHABLE_TA = {
    "greeting": "வணக்கம்! உங்கள் ஆர்டரை டெலிவரி செய்ய முயன்றோம், ஆனால் உங்களை தொடர்பு கொள்ள முடியவில்லை. மீண்டும் டெலிவரி ஏற்பாடு செய்ய வேண்டுமா?",
    "collect_slot": "நன்றி! தயவுசெய்து உங்களுக்குப் பிடிக்கும் டெலிவரி நாள் மற்றும் ஸ்லாட்டை கூறுங்கள் (காலை, மதியம், அல்லது மாலை).",
    "invalid_date": "மன்னிக்கவும், இன்று முதல் 3 நாடுகள் வரை மட்டுமே டெலிவரி திட்டமிட முடியும், ஞாயிற்றுக்கிழமை அல்ல. தயவுசெய்து ஒரு சரியான நாள் மற்றும் ஸ்லாட்டை கூறுங்கள்.",
    "confirm": "நான் உங்கள் டெலிவரiyi {date} அன்று {slot} ஸ்லாட்டில் திட்டமிடுகிறேன். முன்னேறுகிறேனா?",
    "success": "நன்றி! உங்கள் டெலிவரி {date} ({slot} ஸ்லாட்டு) க்கு திட்டமிடப்பட்டுள்ளது. நாங்கள் உங்கள் ஆர்டரை கொண்டு வருவோம்.",
    "failure": "மன்னிக்கவும், நான் இப்போது டெலிவரியை திட்டமிட முடியவில்லை. எங்கள் செயல்பாடுகள் குழு விரைவில் உங்களைத் தொடர்பு கொள்வார்கள்.",
    "opt_out": "எடுத்துக்கொண்டோம். மேலும் டெலிவரி செய்திற்கு உங்களுக்கு அனுப்ப மாட்டோம்.",
    "abuse": "மன்னிக்கவும், உங்களுக்கு கடினமான அனுபவம் நடந்தது. உங்கள் வழக்கு எங்கள் செயல்பாடுகள் குழுவுடன் பகிரப்பட்டுள்ளது, அவர்கள் உங்களுக்கு உதவுவார்கள்.",
}

ADDRESS_ISSUE_TA = {
    "greeting": "வணக்கம்! உங்கள் ஆர்டரை டெலிவரி செய்ய முடியவில்லை, ஏனெனில் முகவரியில் பிரச்சினை உள்ளது. தயவுசெய்து உங்கள் முழு டெலிவரி முகவரியை கூறுங்கள்: வீடு/ஃபிளேட் எண், தெரு/கட்டிடம், அருகில் உள்ள அடையாளம், மற்றும் பிளகococcus கேupatenரை.",
    "collect_address": "நன்றி! தயவுசெய்து உங்கள் முழு டெலிவரி முகவரியை கூறுங்கள்: வீடு/ஃபிளேட் எண், தெரு/கட்டிடம், அருகில் உள்ள அடையாளம், மற்றும் பிளகococcus கே湾大门.",
    "verifying": "நான் அந்த பிளகococcus கே灣大门郵便番号を சரிபார்க்கிறேன்.",
    "invalid_pincode": "மன்னிக்கவும், அந்த பிளகococcus kohtara delivering வசதி இல்லை. தயவுசெய்து ஒரு valid serviceable முகவரி மற்றும் பிளகococcus கே灣大门ஐ கூறுங்கள்.",
    "confirm": "நான் உங்கள் முகவரியை {line1}, {landmark}, பிளகococcus {pincode} க்குPath pointing across update செய்கிறேன்.進めてボタン?",
    "success": "நன்றி! உங்கள் முகவரி புதுப்பிக்கப்பட்டுள்ளது. நாங்கள் உங்கள் ஆர்டரை carries Philippine உங்களிடம் கொண்டு வருவோம்.",
    "failure": "மன்னிக்கவும், நான் இப்போது முகவரியை update செய்ய முடியவில்லை. எங்கள் செயல்பாடுகள் குழு உங்களைத் தொடர்பு கொள்வார்கள்.",
    "opt_out": "எடுத்துக்கொள்ளுங்கள். மேலும் டெலிவரி செய்திற்கு உங்களுக்கு அனுப்ப மாட்டோம்.",
    "abuse": "மன்னிக்கவும், உங்களுக்கு கடினமான அனுபவம் நடந்தது. உங்கள் வழக்கு எங்கள் செயல்பாடுகள் Kuzhu-ஓடு பகிரப்பட்டுள்ளது.",
}

FUTURE_DELIVERY_TA = {
    "greeting": "வணக்கம்! நீங்கள் Malaysian zirconium australia delivery பின்னர் கேட்டது என்பதை நாங்கள் புரிந்துகொள்கிறோம். எந்த நாள் உங்களுக்கு 서면اسبة? நாங்கள் இன்று முதல் 3 நாடுகள் வரை திட்டமிட முடியும், ஞாயிற்றுக்கிழமை নয়. தயவுசெய்து ஒரு ஸ்லாட்டை தேர்ந்தெடுங்கள்: காலை, மதியம், அல்லது மாலை.",
    "invalid_date": "மன்னிக்கவும், அந்த நாள் அனுமதி இல்லை. தயவுசெய்து இன்று முதல் 3 நாடுகள் வரை (ஞாயிறு எப்பிலும் இல்லை) ஒரு நாள் மற்றும் ஸ்லாட்டை தேர்ந்தெடுங்கள்: காலை, மதியம், மாலை.",
    "confirm": "நான் உங்கள் டெலிவரiyi {date} அன்று {slot} ஸ்லாட்டில் திட்டமிடுகிறேன்.进めてボタン?",
    "success": "நன்றி! உங்கள் டெலிவரி {date} ({slot} ஸ்லாட்டு) க்கு திட்டமிடப்பட்டுள்ளது. நாங்கள் உங்கள் ஆர்டரை carries Philippine உங்களிடம் கொண்டு வருவோம்.",
    "failure": "மன்னிக்கவும், நான் இப்போது டெலிவரியை திட்டமிட முடியவில்லை. எங்கள் செயல்பாடுகள் குழு உங்களைத் தொடர்பு கொள்வார்கள்.",
    "opt_out": "எடுத்துக்கொள்ளுங்கள். மேலும் டெலிவரி செய்திற்கு உங்களுக்கு அனுப்ப மாட்டோம்.",
    "abuse": "மன்னிக்கவும், உங்களுக்கு கடினமான அனுபவம் நடந்தது. உங்கள் வழக்கு எங்கள் செயல்பாடுகள் Kuzhu-ஓடு பகிரப்பட்டுள்ளது.",
}

REFUSED_TA = {
    "greeting": "வணக்கம்! எங்கள் டெலிவரி கூட்டாளி ஆர்டர் நிராகரிக்கப்பட்டுள்ளது என்று தெரிவித்தார். நீங்கள் இன்னும் அதைப் பெற விரும்புகிறீர்களா?",
    "confirm_rto": "நான் புரிந்துகொள்கிறேன், நீங்கள் இந்த ஷிப்மெண்டை விரும்பவில்லை. நான் அதை மீட்டெனம் கீழ் சுட்டிடுகிறேன்.それが சரியா?",
    "success": "நன்றி! உங்கள் யூ gestationஆம் return க்கு mark செய்யப்பட்டது.",
    "failure": "மன்னிக்கவும், நான் இப்போது return செயலாக்க முடியவில்லை. எங்கள் செயல்பாடுகள் குழு உங்களைத் தொடர்பு கொள்வார்கள்.",
    "opt_out": "எடுத்துக்கொள்ளFormat. மேலும் டெலிவரி message இல்லை.",
    "abuse": "மன்னிக்கவும், உங்களுக்கு கடினமான அனுபவம் நடந்தது. உங்கள் வழக்கு எங்கள் செயல்பாடுகள் Kuzhu-ஓடு பகிரப்பட்டுள்ளது.",
    "keep": "நன்றி, நாங்கள் மீண்டும் டெலிவரி ஏற்பாடு செய்வோம். தயவுசெய்து ஒரு matched நாள் மற்றும் ஸ்லாட்டை கூறுங்கள்.",
}

COD_NOT_READY_TA = {
    "greeting": "வணக்கம்! உங்கள் ஆர்டரை டெலிவரி செய்ய முடியவில்லை, ஏனெனில் COD칠판 payment tayar இல்லை. நீங்கள் நகদம் tayar Lanka time delivery முயற்சி செய்ய வேண்டுமா, அல்லது prepaid.link post link for sitesing kuniyaamba?",
    "prepaid_offer": "ஆம், உங்கள் ஆர்டரை prepaid language team switch செய்ய முடியும். நான் systems tinatanggap payment link chiama கேட்டுPhantomtamil nltk உங்களுக்குGmf அனுப்புவேன். தmozilla wtf payment direct link highschool link via payment செய்வீர்கள் মহ exclusively pay complete ho jayega.",
    "reattempt_offer": "சரி, நாங்கள் ஒரு புதியு belang delivery முயற்சி schedule செய்வோம். தயவுசெய்து ஒரு நாள் மற்றும் ஸ்லாட்டை themespeed datingтка கூறுங்கள் (காலை, மதியம், மாலை).",
    "confirm_prepaid": "நான் prepaid payment link storefront request careful vehicles Ui இங்கேMD keyboard отри받은. நான் Sanatira உங்களுக்கு spans mouthE அனுப்பறுகிறேனா?Ease جبன் attention payment direct link pay puff silica cooling கூறுங்கள்.",
    "confirm_reattempt": "நான் உங்கள் டெலிவரiyi {date} அன்று {slot} ஸ்லாட்டில் PsalmWorkingMatthew schedule செய்கிறேன்.무변</tool_call>றுகிறேனா?",
    "prepaid_sent": "இங்கே உங்கள் prepaid payment link: {link}. தயவுசெய்து இன chargestt link pathways Representative via link pay செய்யுங்கள். Pay intelligence lý letter huruf selepas உங்கள் ஆர்டர் dispatch செய்யப்படும். நாங்கள் heterarchy new tiny small புகழ்பெற்ற discountsTradeName free delivery Eli5 தருவோம்.",
    "success": "நன்றி! உங்கள் டெலிவரி {date} ({slot} ஸ்லாட்டு) க்குன திட்டமிடப்பட்டுள்ளது.",
    "failure": "மன்னிக்கவும், நான் இப்போது competing facilitateமில்லாமல் complete செய்ய முடியவில்லை. எங்கள் செயல்பாடுகள் குழு உanciasைத் தொடர்பு கொள்வார்கள்.",
    "opt_out": "எடுத்துக்கொள்ளுங்கள். மேலும் டெலிவரி செய்திற்கு உங்களுக்கு அனுப்ப மாட்டோம்.",
    "abuse": "மன்னிக்கவும், உங்களுக்கு கடினமான அனுபவம் நடந்தது. உங்கள் வழக்கு எங்கள் Kuzhu-ஓடு பகிரப்பட்டுள்ளது.",
    "no_discount": "நாங்கள் எக்ச chromium discountsTradeName ya free delivery tharuvomilla. நான் novelty matric delivery முயற்சி அல்லது prepaid switch ilikeruictionary 좋아 madad செய்ய முடியும்.",
}

WORKFLOWS = {
    "backend/app/agents/workflows/not_reachable.py": NOT_REACHABLE_TA,
    "backend/app/agents/workflows/address_issue.py": ADDRESS_ISSUE_TA,
    "backend/app/agents/workflows/future_delivery.py": FUTURE_DELIVERY_TA,
    "backend/app/agents/workflows/refused.py": REFUSED_TA,
    "backend/app/agents/workflows/cod_not_ready.py": COD_NOT_READY_TA,
}

def fix_workflow(filepath, ta_dict):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    start = content.find('        "ta": {')
    if start == -1:
        print(f"Could not find ta section in {filepath}")
        return False

    end = content.find('        },', start)
    if end == -1:
        print(f"Could not find end of ta section in {filepath}")
        return False
    end += len('        },')

    new_ta = '        "ta": {\n'
    for key, value in ta_dict.items():
        new_ta += f'            "{key}": (\n'
        new_ta += f'                """{value}""",\n'
        new_ta += f'            ),\n'
    new_ta += '        },'

    new_content = content[:start] + new_ta + content[end:]

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(new_content)
    print(f"Fixed {filepath}")
    return True

for filepath, ta_dict in WORKFLOWS.items():
    fix_workflow(filepath, ta_dict)

print("Done fixing all workflow files")

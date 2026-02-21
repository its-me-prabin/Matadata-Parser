"""
Field extractor for Nepal voter registry cards.
Simplified: extracts only name, gender, age, voter_id.
"""
import re
import logging

logger = logging.getLogger(__name__)

# Nepali digit map
_NEP_DIGITS = str.maketrans('०१२३४५६७८९', '0123456789')


def _to_ascii(text):
    return text.translate(_NEP_DIGITS)


def _clean_num(text):
    """Extract first integer from mixed text."""
    s = _to_ascii(text)
    m = re.search(r'\d+', s)
    return int(m.group()) if m else None


# ── Label variants for each field ────────────────────────────
LABELS = {
    'name': [
        'नाम', 'मतदाताको नाम', 'name',
    ],
    'gender': [
        'लिङ्ग', 'लिग', 'ling', 'gender', 'sex',
        'पुरुष', 'महिला', 'अन्य',
    ],
    'age': [
        'उमेर', 'उमेर', 'age', 'उमेर (वर्ष)',
    ],
    'voter_id': [
        'मतदाता नं', 'मतदाता नम्बर', 'मतदाता सं', 'voter id',
        'voter no', 'मतदाता न', 'मतदाता',
    ],
}

GENDER_MAP = {
    'पुरुष':  'male',
    'महिला': 'female',
    'male':   'male',
    'female': 'female',
    'पु':     'male',
    'म':      'female',
    'अन्य':  'other',
    'other':  'other',
}


def extract_fields(text):
    """
    Parse raw OCR text from a voter card.
    Returns dict with keys: name, gender, age, voter_id
    """
    if not text or not text.strip():
        return {}

    lines = [l.strip() for l in text.splitlines() if l.strip()]
    result = {}

    # Try label-based extraction first
    for i, line in enumerate(lines):
        line_lower = line.lower()

        # voter_id — look for long number sequence
        if 'voter_id' not in result:
            for lbl in LABELS['voter_id']:
                if lbl in line or lbl in line_lower:
                    val = _extract_after(line, lbl)
                    if not val and i + 1 < len(lines):
                        val = lines[i + 1]
                    if val:
                        num = re.sub(r'[^\d]', '', _to_ascii(val))
                        if 4 <= len(num) <= 20:
                            result['voter_id'] = num

        # name
        if 'name' not in result:
            for lbl in LABELS['name']:
                if lbl in line:
                    val = _extract_after(line, lbl)
                    if not val and i + 1 < len(lines):
                        val = lines[i + 1]
                    if val and _has_devanagari(val):
                        result['name'] = val.strip()

        # gender
        if 'gender' not in result:
            for lbl in LABELS['gender']:
                if lbl in line or lbl in line_lower:
                    # Check if the label itself is a gender value
                    if lbl in GENDER_MAP:
                        result['gender'] = GENDER_MAP[lbl]
                        break
                    val = _extract_after(line, lbl)
                    if val:
                        g = _parse_gender(val)
                        if g:
                            result['gender'] = g
                            break

        # age
        if 'age' not in result:
            for lbl in LABELS['age']:
                if lbl in line:
                    val = _extract_after(line, lbl)
                    if val:
                        age = _clean_num(val)
                        if age and 5 <= age <= 120:
                            result['age'] = age

    # Fallback: scan for standalone long numbers as voter_id
    if 'voter_id' not in result:
        for line in lines:
            num = re.sub(r'[^\d]', '', _to_ascii(line))
            if 7 <= len(num) <= 12:
                result['voter_id'] = num
                break

    # Fallback: scan for gender keywords anywhere
    if 'gender' not in result:
        full_text = ' '.join(lines)
        for kw, g in GENDER_MAP.items():
            if kw in full_text:
                result['gender'] = g
                break

    # Fallback: scan for age pattern "NN वर्ष" or "age: NN"
    if 'age' not in result:
        m = re.search(r'(\d{2,3})\s*वर्ष', _to_ascii(text))
        if not m:
            m = re.search(r'(?:age|उमेर)[^\d]*(\d{2,3})', _to_ascii(text.lower()))
        if m:
            age = int(m.group(1))
            if 5 <= age <= 120:
                result['age'] = age

    logger.debug(f"Extracted: {result}")
    return result


def _extract_after(line, label):
    """Get text after a label, handling common separators."""
    for sep in [':', '।', '-', ' ']:
        idx = line.find(label)
        if idx >= 0:
            after = line[idx + len(label):].strip(' :।-')
            if after:
                return after
    return ''


def _has_devanagari(text):
    return bool(re.search(r'[\u0900-\u097F]', text))


def _parse_gender(val):
    val = val.strip().lower()
    for kw, g in GENDER_MAP.items():
        if kw in val or kw.lower() in val:
            return g
    return None


# ── Header extractor ─────────────────────────────────────────

HEADER_PATTERNS = {
    'district':       [r'जिल्लाः?\s*([\u0900-\u097F\w\s]+?)(?:\s{2,}|$|प्रतिनिधि|प्रदेश)'],
    'province':       [r'प्रदेश\s*([\u0900-\u097F\w\s]+?)(?:\s{2,}|\()'],
    'municipality':   [r'पालिकाः?\s*([\u0900-\u097F\w\s]+?)(?:\s{2,}|वडा|$)'],
    'ward_no':        [r'वडा\s*नं\.?\s*(\d+|[\u0966-\u096F]+)', r'ward\s*no\.?\s*(\w+)'],
    'polling_center': [r'मतदान\s*केन्द्रः?\s*([\u0900-\u097F\w\s\.\,]+?)(?:\s{2,}|पेज|$)'],
}


def extract_header(text):
    """
    Parse the page header text to get district, ward, polling center etc.
    Returns dict with header fields.
    """
    result = {'raw': text.strip()}
    text_single = ' '.join(text.split())

    for field, patterns in HEADER_PATTERNS.items():
        for pat in patterns:
            m = re.search(pat, text_single)
            if m:
                val = m.group(1).strip()
                # Convert Nepali digits
                val = _to_ascii(val).strip()
                if val:
                    result[field] = val
                    break

    logger.debug(f"Header extracted: {result}")
    return result

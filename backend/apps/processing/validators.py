"""
Validators for the simplified 4-field voter card record.
Fields: name, gender, age, voter_id
"""
import re
import logging

logger = logging.getLogger(__name__)

VALID_GENDERS = {'male', 'female', 'other'}
_NEP_DIGITS = str.maketrans('०१२३४५६७८९', '0123456789')


def validate_record(extracted):
    """
    Validate extracted fields. Returns (cleaned, errors, field_score).
    field_score: 0.0–1.0 fraction of key fields that pass.
    """
    cleaned = dict(extracted)
    errors = []
    passed = 0
    total = 4  # name, gender, age, voter_id

    # ── Name ─────────────────────────────────────────────────
    name = cleaned.get('name', '').strip()
    if name and _has_devanagari(name) and len(name) >= 2:
        passed += 1
    else:
        errors.append('name_missing_or_invalid')
        cleaned['name'] = name

    # ── Gender ───────────────────────────────────────────────
    gender = cleaned.get('gender', '').strip().lower()
    if gender in VALID_GENDERS:
        passed += 1
    else:
        errors.append('gender_missing')
        cleaned['gender'] = ''

    # ── Age ──────────────────────────────────────────────────
    age = cleaned.get('age')
    if age is not None:
        try:
            age = int(str(age).translate(_NEP_DIGITS))
            if 15 <= age <= 110:
                cleaned['age'] = age
                passed += 1
            else:
                errors.append('age_out_of_range')
                cleaned['age'] = None
        except (ValueError, TypeError):
            errors.append('age_not_parseable')
            cleaned['age'] = None
    else:
        errors.append('age_missing')

    # ── Voter ID ─────────────────────────────────────────────
    voter_id = str(cleaned.get('voter_id', '')).strip()
    voter_id = re.sub(r'[^\d]', '', voter_id.translate(_NEP_DIGITS))
    if 4 <= len(voter_id) <= 12:
        cleaned['voter_id'] = voter_id
        passed += 1
    else:
        errors.append('voter_id_invalid')
        cleaned['voter_id'] = ''

    field_score = passed / total
    if errors:
        logger.debug(f"Validation errors: {errors}")

    return cleaned, errors, field_score


def _has_devanagari(text):
    return bool(re.search(r'[\u0900-\u097F]', text))

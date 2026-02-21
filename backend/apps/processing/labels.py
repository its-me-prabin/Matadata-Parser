"""
Multilingual label dictionary for Nepal voter registry cards.
Each key is the canonical field name.
Values are all Nepali and English label variants that may appear on a card.
"""

LABEL_MAP = {
    'card_serial_no': [
        'क्र.सं', 'क्र.सं.', 'क्रमसंख्या', 'क्र .सं', 'क्र. सं',
        'S.N', 'S.N.', 'Serial', 'Sr. No', 'Sl.No',
    ],
    'name': [
        'नाम', 'नाम:', 'नाम :', 'Name', 'Full Name',
        'पुरा नाम', 'पूरा नाम',
    ],
    'father_name': [
        'बाबुको नाम', 'बाबु/पतिको नाम', 'पिताको नाम', 'बाबु को नाम',
        "Father's Name", "Father Name", 'पिता',
    ],
    'husband_name': [
        'श्रीमानको नाम', 'पतिको नाम', 'श्रीमान को नाम',
        "Husband's Name", "Husband Name",
    ],
    'age': [
        'उमेर', 'उमेर:', 'उमेर :', 'उमेर (वर्ष)', 'Age', 'Age (Years)',
        'वर्ष', 'उमेर/Age',
    ],
    'gender': [
        'लिङ्ग', 'लिङ्ग:', 'लिङ्ग :', 'Gender', 'Sex',
        'लिङ्ग/Gender',
    ],
    'voter_id': [
        'मतदाता नं', 'मतदाता नं.', 'मतदाता नम्बर', 'मतदाता क्रमसंख्या',
        'Voter No', 'Voter No.', 'Voter ID', 'Voter Number',
        'मतदाता नं/Voter No',
    ],
    'ward_no': [
        'वडा नं', 'वडा नं.', 'वडा नम्बर', 'Ward No', 'Ward No.',
        'Ward Number', 'वडा',
    ],
    'house_no': [
        'घर नं', 'घर नं.', 'घर नम्बर', 'House No', 'House No.',
        'House Number', 'घर',
    ],
}

# Nepali gender values → canonical
GENDER_MAP = {
    'पुरुष': 'Male',
    'महिला': 'Female',
    'अन्य': 'Other',
    'male': 'Male',
    'female': 'Female',
    'm': 'Male',
    'f': 'Female',
    'पु': 'Male',
    'म': 'Female',
}

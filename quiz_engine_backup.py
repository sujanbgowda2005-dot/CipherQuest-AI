
QUESTIONS_PER_LEVEL = 5

LEVEL_TOPICS = [
    "Cybersecurity Fundamentals",
    "Password Security",
    "Networking Basics",
    "Internet Safety",
    "Cryptography Basics",
    "Encoding and Ciphers",
    "Malware and Threats",
    "Authentication Security",
    "Web Application Security",
    "SQL Injection and Databases",
    "Cross-Site Scripting",
    "Steganography",
    "Linux Security",
    "Digital Forensics",
    "CTF Problem Solving",
    "Network Attacks",
    "Advanced Cryptography",
    "Incident Response",
    "Ethical Hacking",
    "Cybersecurity Challenges"
]

QUIZ_LEVELS = [
    {
        "id": index + 1,
        "title": topic,
        "difficulty": (
            "Easy" if index < 4
            else "Medium" if index < 12
            else "Hard"
        ),
        "description": f"Complete 5 questions about {topic}."
    }
    for index, topic in enumerate(LEVEL_TOPICS)
]


def get_quiz_levels():
    return QUIZ_LEVELS


def get_level_questions(level_id):
    if not isinstance(level_id, int):
        return []

    if not 1 <= level_id <= len(QUIZ_LEVELS):
        return []

    start = (level_id - 1) * QUESTIONS_PER_LEVEL
    end = start + QUESTIONS_PER_LEVEL

    return QUIZ_QUESTIONS[start:end]

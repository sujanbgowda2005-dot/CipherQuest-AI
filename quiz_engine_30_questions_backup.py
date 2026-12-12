

QUIZ_QUESTIONS = [
    {"question": "What is Base64?", "options": ["Encryption", "Encoding", "Malware", "Firewall"], "answer": 1, "explanation": "Base64 is an encoding format."},
    {"question": "What is ROT13?", "options": ["13-letter shift", "Hash function", "Password", "Network"], "answer": 0, "explanation": "ROT13 shifts letters by 13 positions."},
    {"question": "What is steganography?", "options": ["Virus removal", "Hiding information", "Data deletion", "Scanning"], "answer": 1, "explanation": "Steganography hides information inside another file."},
    {"question": "Which password is strongest?", "options": ["123456", "password", "MyName123", "R7!kP2#vL9"], "answer": 3, "explanation": "Long, unpredictable passwords are stronger."},
    {"question": "What is a Caesar cipher?", "options": ["Letter shifting", "Antivirus", "Firewall", "Database"], "answer": 0, "explanation": "A Caesar cipher shifts letters by a fixed number of positions."},

    {"question": "What does HTTPS provide?", "options": ["Faster CPU", "Encrypted connection", "Free storage", "Antivirus"], "answer": 1, "explanation": "HTTPS encrypts web traffic using TLS."},
    {"question": "What is phishing?", "options": ["Fishing game", "Stealing information using deception", "Programming", "Data compression"], "answer": 1, "explanation": "Phishing tricks people into revealing sensitive information."},
    {"question": "What does VPN stand for?", "options": ["Virtual Private Network", "Visual Public Network", "Verified Password Number", "Virtual Program Node"], "answer": 0, "explanation": "VPN means Virtual Private Network."},
    {"question": "What is malware?", "options": ["Security software", "Malicious software", "Cloud storage", "Hardware"], "answer": 1, "explanation": "Malware is software designed to cause harm."},
    {"question": "What does MFA mean?", "options": ["Multi-Factor Authentication", "Main File Access", "Memory File Allocation", "Multiple Firewall Access"], "answer": 0, "explanation": "MFA uses multiple authentication factors."},

    {"question": "What is SQL injection?", "options": ["Database backup", "Injecting malicious SQL into queries", "Encryption", "Database indexing"], "answer": 1, "explanation": "SQL injection exploits unsafe database queries."},
    {"question": "What is a firewall?", "options": ["Network traffic filter", "Password generator", "Virus", "Cipher"], "answer": 0, "explanation": "A firewall filters network traffic according to rules."},
    {"question": "What is ransomware?", "options": ["Backup software", "Malware demanding payment", "Browser", "Firewall"], "answer": 1, "explanation": "Ransomware commonly encrypts files and demands payment."},
    {"question": "What is brute-force password guessing?", "options": ["Trying many password combinations", "Encrypting files", "Scanning images", "Encoding text"], "answer": 0, "explanation": "Brute-force attacks attempt many possible passwords."},
    {"question": "What is a hash function?", "options": ["A one-way mapping to a fixed-size digest", "A web browser", "A password hint", "A network cable"], "answer": 0, "explanation": "Cryptographic hash functions produce fixed-size digests."},

    {"question": "What is a digital signature used for?", "options": ["Proving authenticity and integrity", "Increasing RAM", "Compressing video", "Changing IP"], "answer": 0, "explanation": "Digital signatures help verify authenticity and integrity."},
    {"question": "What is two-factor authentication?", "options": ["Two passwords", "Two distinct authentication factors", "Two usernames", "Two devices only"], "answer": 1, "explanation": "2FA uses two different authentication factors."},
    {"question": "What does XSS stand for?", "options": ["Cross-Site Scripting", "Extra Secure Server", "XML Secure System", "Cross Server Storage"], "answer": 0, "explanation": "XSS stands for Cross-Site Scripting."},
    {"question": "What is a security patch?", "options": ["Software update fixing vulnerabilities", "New wallpaper", "Network cable", "Password"], "answer": 0, "explanation": "Security patches fix known software vulnerabilities."},
    {"question": "What is social engineering?", "options": ["Manipulating people to gain access or information", "Designing websites", "Building networks", "Writing CSS"], "answer": 0, "explanation": "Social engineering exploits human trust and behavior."},

    {"question": "What is a public key?", "options": ["A shareable key in asymmetric cryptography", "A secret password", "A USB key", "An OTP"], "answer": 0, "explanation": "A public key can be shared openly."},
    {"question": "What is a private key?", "options": ["A secret cryptographic key", "A public URL", "A username", "A browser cookie"], "answer": 0, "explanation": "Private keys must be kept confidential."},
    {"question": "What does DNS do?", "options": ["Translates domain names into IP addresses", "Encrypts passwords", "Deletes malware", "Creates databases"], "answer": 0, "explanation": "DNS resolves domain names to IP addresses."},
    {"question": "What is a botnet?", "options": ["A network of compromised devices", "A secure VPN", "A password manager", "A coding language"], "answer": 0, "explanation": "Botnets are groups of compromised devices under coordinated control."},
    {"question": "What is a zero-day vulnerability?", "options": ["A vulnerability without an available fix when discovered", "A deleted file", "An expired password", "A backup"], "answer": 0, "explanation": "Zero-day vulnerabilities are flaws for which defenders have had no time to prepare a fix."},

    {"question": "What is encryption?", "options": ["Transforming data to protect confidentiality", "Deleting data", "Changing file names", "Compressing files"], "answer": 0, "explanation": "Encryption protects information using cryptographic algorithms and keys."},
    {"question": "What is a CTF?", "options": ["Capture The Flag", "Computer Transfer File", "Code Testing Format", "Central Task Function"], "answer": 0, "explanation": "CTF stands for Capture The Flag."},
    {"question": "What is hexadecimal?", "options": ["Base 16", "Base 2", "Base 8", "Base 10"], "answer": 0, "explanation": "Hexadecimal uses sixteen symbols: 0-9 and A-F."},
    {"question": "What is a password manager?", "options": ["A tool for storing and generating passwords", "A firewall", "A virus scanner", "A compiler"], "answer": 0, "explanation": "Password managers help users maintain unique passwords."},
    {"question": "What is the principle of least privilege?", "options": ["Give only necessary access", "Give everyone admin access", "Disable passwords", "Share all files"], "answer": 0, "explanation": "Least privilege limits access to what is necessary."}
]


def get_quiz_questions():
    return [
        {
            "question": item["question"],
            "options": item["options"],
            "explanation": item["explanation"]
        }
        for item in QUIZ_QUESTIONS
    ]



def get_quiz_questions():
    return [
        {
            "question": item["question"],
            "options": item["options"],
            "explanation": item["explanation"]
        }
        for item in QUIZ_QUESTIONS
    ]

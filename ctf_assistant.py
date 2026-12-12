
import re


def get_assistant_response(message):
    """
    Local CTF learning assistant.
    Explains cybersecurity concepts without
    revealing challenge answers.
    """

    message = message.strip()

    if not message:
        return "Please enter a cybersecurity question."

    if len(message) > 1000:
        return "Please keep your question under 1000 characters."

    text = message.casefold()

    # Greetings
    if re.search(r"\b(hi|hello|hey)\b", text):
        return (
            "Hello, Cyber Explorer! I'm your CipherQuest "
            "CTF Assistant. Ask me about Caesar ciphers, "
            "ROT13, Atbash, Base64, hexadecimal encoding, "
            "steganography, or cybersecurity."
        )

    # Caesar cipher
    if "caesar" in text or "shift cipher" in text:
        return (
            "A Caesar cipher shifts each alphabetic letter "
            "by a fixed number of positions.\n\n"
            "Example: HELLO shifted forward by 3 becomes KHOOR.\n\n"
            "To decode:\n"
            "1. Identify the shift value.\n"
            "2. Move each letter backward by that value.\n"
            "3. Wrap around the alphabet when necessary.\n"
            "4. Verify the result in Cipher Lab."
        )

    # ROT13
    if "rot13" in text:
        return (
            "ROT13 replaces each letter with the letter "
            "13 positions away.\n\n"
            "It is a special Caesar cipher.\n\n"
            "Applying ROT13 twice restores the original "
            "message. Try a short word in Cipher Lab."
        )

    # Atbash
    if "atbash" in text:
        return (
            "Atbash reverses the alphabet:\n\n"
            "A becomes Z, B becomes Y, C becomes X.\n\n"
            "To decode, replace each letter with its "
            "opposite alphabet position."
        )

    # Base64
    if "base64" in text:
        return (
            "Base64 is an encoding format, not encryption.\n\n"
            "It represents binary data using a set of "
            "64 characters.\n\n"
            "To investigate Base64:\n"
            "1. Look for letters, digits, +, /, and =.\n"
            "2. Check whether the input has valid padding.\n"
            "3. Decode using a trusted local tool.\n"
            "4. Inspect the decoded result."
        )

    # Hexadecimal
    if "hex" in text or "hexadecimal" in text:
        return (
            "Hexadecimal uses digits 0-9 and letters A-F.\n\n"
            "Each pair of hex digits represents one byte.\n\n"
            "For text challenges:\n"
            "1. Group the characters into pairs.\n"
            "2. Convert each pair into a byte.\n"
            "3. Interpret the bytes as text.\n"
            "4. Check whether the result is meaningful."
        )

    # Steganography
    if "stego" in text or "hidden message" in text:
        return (
            "Steganography hides information inside "
            "another file, such as an image.\n\n"
            "In CipherQuest AI, the Steganography Lab "
            "can hide and reveal messages in PNG images.\n\n"
            "Start with a PNG image and experiment with "
            "a short message."
        )

    # Password security
    if "password" in text:
        return (
            "Strong passwords should be long, unique, "
            "and difficult to predict.\n\n"
            "Use a password manager to generate and "
            "store unique passwords.\n\n"
            "Try the Password Security Analyzer to "
            "explore password-strength concepts. "
            "Do not enter real passwords into a demo."
        )

    # Challenge guidance
    if any(word in text for word in (
        "hint", "challenge", "stuck", "solve", "flag"
    )):
        return (
            "Let's approach the challenge step by step.\n\n"
            "1. Read the challenge description carefully.\n"
            "2. Identify the likely cipher or encoding.\n"
            "3. Look for recognizable patterns.\n"
            "4. Test your hypothesis using Cipher Lab.\n"
            "5. Use the challenge's built-in hint system "
            "if you need more guidance.\n\n"
            "I won't reveal the final flag directly."
        )

    # General cybersecurity
    if "cybersecurity" in text or "security" in text:
        return (
            "Cybersecurity protects systems, networks, "
            "and information from unauthorized access "
            "and attacks.\n\n"
            "CipherQuest AI helps you practice "
            "cryptography, encoding, password awareness, "
            "and cybersecurity problem-solving."
        )

    # Fallback
    return (
        "I can help you learn CTF concepts!\n\n"
        "Try asking:\n"
        "- How does a Caesar cipher work?\n"
        "- Explain ROT13.\n"
        "- What is Base64?\n"
        "- How does image steganography work?\n"
        "- Give me a hint for a CTF challenge."
    )

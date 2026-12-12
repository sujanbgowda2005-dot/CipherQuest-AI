
import base64
import binascii
import hashlib
import string
from collections import Counter


def caesar_cipher(text, shift=3, decode=False):
    if decode:
        shift = -shift

    result = ""

    for char in text:
        if "A" <= char <= "Z":
            result += chr(
                (ord(char) - 65 + shift) % 26 + 65
            )
        elif "a" <= char <= "z":
            result += chr(
                (ord(char) - 97 + shift) % 26 + 97
            )
        else:
            result += char

    return result


def rot13_cipher(text):
    return caesar_cipher(text, 13)


def atbash_cipher(text):
    lower = string.ascii_lowercase
    upper = string.ascii_uppercase

    translation = str.maketrans(
        lower + upper,
        lower[::-1] + upper[::-1]
    )

    return text.translate(translation)


def encode_message(text, method, shift=3):
    if method == "caesar":
        return caesar_cipher(text, shift)

    if method == "rot13":
        return rot13_cipher(text)

    if method == "atbash":
        return atbash_cipher(text)

    if method == "base64":
        return base64.b64encode(
            text.encode("utf-8")
        ).decode("ascii")

    if method == "hex":
        return text.encode("utf-8").hex()

    raise ValueError("Unsupported method")


def decode_message(text, method, shift=3):
    try:
        if method == "caesar":
            return caesar_cipher(text, shift, True)

        if method == "rot13":
            return rot13_cipher(text)

        if method == "atbash":
            return atbash_cipher(text)

        if method == "base64":
            return base64.b64decode(
                text.strip(), validate=True
            ).decode("utf-8")

        if method == "hex":
            return bytes.fromhex(text).decode("utf-8")

        raise ValueError("Unsupported method")

    except (
        ValueError,
        UnicodeDecodeError,
        binascii.Error
    ) as error:
        raise ValueError(f"Decoding failed: {error}")


def generate_hash(text, algorithm="sha256"):
    if algorithm == "sha256":
        return hashlib.sha256(
            text.encode("utf-8")
        ).hexdigest()

    if algorithm == "sha512":
        return hashlib.sha512(
            text.encode("utf-8")
        ).hexdigest()

    raise ValueError("Unsupported hash algorithm")


def frequency_analysis(text):
    letters = [
        c.upper() for c in text
        if c in string.ascii_letters
    ]

    total = len(letters)

    if total == 0:
        return {}

    counts = Counter(letters)

    return {
        letter: round(count * 100 / total, 2)
        for letter, count in counts.most_common()
    }


def analyze_cipher(text):
    text = text.strip()
    suggestions = []

    if not text:
        return ["Enter text to analyze"]

    if (
        len(text) % 2 == 0
        and all(c in string.hexdigits for c in text)
    ):
        suggestions.append("Possible hexadecimal encoding")

    try:
        base64.b64decode(text, validate=True)
        suggestions.append("Possible Base64 encoding")
    except (ValueError, binascii.Error):
        pass

    if any(c in string.ascii_letters for c in text):
        suggestions.extend([
            "Possible Caesar cipher",
            "Possible ROT13 cipher",
            "Possible Atbash cipher"
        ])

    return suggestions or ["Unknown encoding or cipher"]

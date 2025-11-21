# Compatible with monolith's utils/security.py (reverse + Caesar shift)
def encrypt(inputText: str, n: int = 3, d: int = 1) -> str:
    reversed_text = inputText[::-1]
    encryptedText = ""
    for letter in reversed_text:
        coded = ord(letter) + n * d
        if 34 <= coded <= 126:
            encryptedText += chr(coded)
    return encryptedText

def decrypt(inputText: str, n: int = 3, d: int = 1) -> str:
    reversed_text = inputText[::-1]
    decryptedText = ""
    for letter in reversed_text:
        coded = ord(letter) - n * d
        if 34 <= coded <= 126:
            decryptedText += chr(coded)
    return decryptedText

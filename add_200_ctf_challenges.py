"""Add 200 deterministic, solvable challenges to CipherQuest AI SQLite.
Run from project root using the project Python virtual environment.
"""
import base64
import hashlib
import sqlite3
from pathlib import Path

DB = Path(__file__).resolve().parent / 'cipherquest.db'
START_ID = 10001


def caesar(s, n):
    return ''.join(chr((ord(c)-65+n)%26+65) if 'A'<=c<='Z' else c for c in s)


def atbash(s):
    return ''.join(chr(90-(ord(c)-65)) if 'A'<=c<='Z' else c for c in s)


def xorhex(s, key):
    return bytes(ord(c)^key for c in s).hex().upper()


def make():
    result=[]
    def add(category, title, difficulty, question, answer):
        idx=len(result)+1
        points={'easy':100,'medium':200,'hard':300}[difficulty]
        result.append((START_ID+idx-1,f'{category} {idx:03d}: {title}',difficulty,question,str(answer),points))
    # 45 cryptography: 15 Caesar, 10 ROT13, 10 Atbash, 10 Vigenere (key provided)
    words=['ORBIT','CIPHER','VECTOR','SHIELD','GALAXY','PUZZLE','MATRIX','ROCKET','PLANET','SIGNAL','BINARY','HUNTER','SECRET','FUSION','PHOTON']
    for i,word in enumerate(words):
        shift=(i%12)+2
        add('Crypto','Caesar shift', 'easy' if i<8 else 'medium', f'Decrypt the Caesar ciphertext {caesar(word,shift)} using shift {shift} (shift letters backward). Answer in uppercase.',word)
    for i in range(10):
        word=words[(i+3)%len(words)]
        add('Crypto','ROT13 decode','easy',f'Decode ROT13 text {caesar(word,13)}. Answer in uppercase.',word)
    for i in range(10):
        word=words[(i+5)%len(words)]
        add('Crypto','Atbash decode','medium',f'Decode the Atbash ciphertext {atbash(word)}. Answer in uppercase.',word)
    def vig(text,key):
        return ''.join(chr((ord(c)-65+ord(key[i%len(key)])-65)%26+65) for i,c in enumerate(text))
    keys=['KEY','CODE','LIME','MOON','STAR','BYTE','SAFE','LOCK','DATA','NODE']
    for i,key in enumerate(keys):
        word=words[(i+2)%len(words)]
        add('Crypto','Vigenere decrypt','hard',f'Decrypt Vigenere ciphertext {vig(word,key)} using key {key} (A=0, repeat key). Answer in uppercase.',word)
    assert len(result)==45
    # 35 encoding: 12 base64, 12 hex, 11 binary
    terms=['firewall','network','router','packet','browser','malware','phishing','cipher','hashing','session','forensic','payload']
    for term in terms:
        add('Encoding','Base64 decode','easy',f'Decode Base64: {base64.b64encode(term.encode()).decode()}. Answer in lowercase.',term)
    for term in terms:
        add('Encoding','Hex decode','easy',f'Decode this ASCII hexadecimal string: {term.encode().hex()}. Answer in lowercase.',term)
    for term in terms[:11]:
        binary=' '.join(format(c,'08b') for c in term.encode())
        add('Encoding','Binary decode','medium',f'Decode these 8-bit ASCII binary bytes: {binary}. Answer in lowercase.',term)
    assert len(result)==80
    # 25 steganography: LSB extraction from explicitly supplied bits, no external image needed
    stego_words=['CAT','DOG','SUN','MAP','KEY','LOG','WEB','NET','CPU','RAM','ZIP','PNG','GIF','DNS','SSH','TLS','AES','RSA','HEX','BIN','USB','URL','API','BOT','BUG']
    for i,word in enumerate(stego_words):
        bits=' '.join(format(ord(c),'08b') for c in word)
        carrier=' '.join(str(100+(i+j)*2+int(bit)) for j,bit in enumerate(''.join(format(ord(c),'08b') for c in word)))
        # carrier values intentionally encode bits via parity
        add('Stego','Pixel LSB extraction','medium' if i<15 else 'hard',f'Each number is a pixel channel value. Read its least significant bit (even=0, odd=1), group bits into 8, decode ASCII. Values: {carrier}. Answer in uppercase.',word)
    assert len(result)==105
    # 20 password security: deterministic rule-based analysis, unambiguous answer
    passwords=['password','12345678','qwerty12','letmein1','admin123','welcome1','monkey12','football','iloveyou','abc12345', 'T7!mQ9#vL2@p','F8@xR3!mN5','G4#sV7!pQ2','K9@tL3#zW6','P5!hD8@vM4','R2#jY6!qA9','B7@cX4#nZ1','N3!wF8@rJ5','U6#eS2!kH9','Q8@bT4#yL7']
    for i,pw in enumerate(passwords):
        if i >= 10:
            pw = pw + 'Z' * max(0, 12-len(pw))
        answer = 'MEETS' if (len(pw) >= 12 and any(c.isupper() for c in pw) and any(c.islower() for c in pw) and any(c.isdigit() for c in pw) and any(not c.isalnum() for c in pw)) else 'WEAK'
        add('Password','Password policy check','easy' if i<10 else 'medium',f'Classify password {pw} under this *toy policy only*: MEETS if at least 12 characters with uppercase, lowercase, digit, and symbol; otherwise WEAK. Reply MEETS or WEAK. This is not a real-world security rating.',answer)
    assert len(result)==125
    # 25 web security: multiple-choice knowledge with explicit options, canonical single letter
    web_q=[
      ('Which HTTP status means Not Found? A) 200 B) 404 C) 201','B'),
      ('Which HTTP status means Forbidden? A) 403 B) 301 C) 202','A'),
      ('Which HTTP method usually retrieves a page? A) DELETE B) PATCH C) GET','C'),
      ('Which HTTP method commonly submits a form? A) POST B) HEAD C) TRACE','A'),
      ('Which cookie attribute blocks JavaScript access? A) Secure B) HttpOnly C) SameSite','B'),
      ('Which cookie attribute requires HTTPS transmission? A) Secure B) Path C) Domain','A'),
      ('Which cookie attribute helps mitigate cross-site requests? A) Expires B) SameSite C) Max-Age','B'),
      ('Which header helps prevent MIME sniffing? A) X-Content-Type-Options B) Accept C) Host','A'),
      ('Which defense prevents SQL injection? A) String concatenation B) Parameterized queries C) Hiding errors only','B'),
      ('Which output defense helps prevent HTML injection? A) HTML escaping B) More cookies C) GET only','A'),
      ('What is CSRF? A) Cross-Site Request Forgery B) Client-Side Render Format C) Cached Server Response File','A'),
      ('What is XSS? A) XML Site Storage B) Cross-Site Scripting C) Extended Secure Socket','B'),
      ('Which protocol protects HTTP in transit? A) FTP B) SMTP C) TLS','C'),
      ('Which URL scheme generally uses TLS? A) https B) http C) file','A'),
      ('Which status code usually means Unauthorized? A) 500 B) 401 C) 204','B'),
      ('Which status code means Internal Server Error? A) 500 B) 302 C) 201','A'),
      ('What is the default HTTPS port? A) 22 B) 443 C) 25','B'),
      ('What is the default HTTP port? A) 80 B) 110 C) 53','A'),
      ('Which HTTP header sets a content security policy? A) Cache-Control B) Content-Security-Policy C) Referer','B'),
      ('Which principle gives users only necessary permissions? A) Least privilege B) Open access C) Shared admin','A'),
      ('Which attack tricks a victim into sending an authenticated request? A) CSRF B) DNS caching C) Compression','A'),
      ('Which defense helps slow brute-force login attempts? A) Rate limiting B) Disabling logs C) Plaintext passwords','A'),
      ('What should password storage use? A) Plain SHA-1 B) Plaintext C) Salted adaptive password hash','C'),
      ('Which technique helps prevent session fixation? A) Reuse same session ID B) Rotate session ID on login C) Put ID in URL','B'),
      ('Which is safer for sensitive tokens? A) URL query strings B) Server-side sessions C) Public HTML comments','B'),
    ]
    for i,(q,a) in enumerate(web_q): add('Web','Web security basics','medium' if i<15 else 'hard',q+' Reply with the option letter only.',a)
    assert len(result)==150
    # 20 forensics: checksum / magic bytes / logs / timestamps with deterministic answers
    for i in range(10):
        data=f'ctf-evidence-{i+1:02d}'
        add('Forensics','SHA-256 prefix','hard',f'Compute SHA-256 of the exact UTF-8 string {data} (without quotes). Return the first 8 lowercase hexadecimal characters.',hashlib.sha256(data.encode()).hexdigest()[:8])
    magic=[('PNG','89504E470D0A1A0A'),('PDF','25504446'),('ZIP','504B0304'),('GIF','47494638'),('JPEG','FFD8FF'),('ELF','7F454C46'),('GZIP','1F8B'),('7Z','377ABCAF271C'),('RAR','526172211A07'),('BMP','424D')]
    for name,signature in magic:
        add('Forensics','File signature','medium',f'Identify the file format from leading hexadecimal magic bytes {signature}. Reply with the uppercase format label (PNG, PDF, ZIP, GIF, JPEG, ELF, GZIP, 7Z, RAR, BMP).',name)
    assert len(result)==170
    # 15 logic: explicit arithmetic modular puzzles
    for i in range(15):
        a=13+i*7;b=5+i*3;m=11+i
        add('Logic','Modular arithmetic','medium' if i<8 else 'hard',f'Compute ({a} * {b} + {i+2}) mod {m}. Answer with the nonnegative integer only.',str((a*b+i+2)%m))
    assert len(result)==185
    # 15 cybersecurity basics
    basics=[
      ('What does DNS stand for? A) Domain Name System B) Data Network Service C) Dynamic Node Security','A'),
      ('What does IP stand for in networking? A) Internal Process B) Internet Protocol C) Input Port','B'),
      ('What does VPN stand for? A) Virtual Private Network B) Verified Public Node C) Visual Packet Number','A'),
      ('What does MFA stand for? A) Multi-Factor Authentication B) Main File Access C) Managed Firewall API','A'),
      ('What does CIA stand for in information security? A) Code Integrity Audit B) Confidentiality Integrity Availability C) Central Internet Authority','B'),
      ('What does SSH stand for? A) Secure Shell B) Simple Socket Header C) Shared System Host','A'),
      ('What does TLS stand for? A) Transport Layer Security B) Trusted Local Storage C) Token Login System','A'),
      ('What does IDS stand for? A) Intrusion Detection System B) Internet Domain Service C) Identity Data Socket','A'),
      ('What does IPS stand for in network security? A) Internet Proxy Standard B) Intrusion Prevention System C) Internal Port Service','B'),
      ('Which port is usually used for DNS? A) 53 B) 443 C) 3389','A'),
      ('Which port is usually used for SSH? A) 80 B) 22 C) 110','B'),
      ('Which principle verifies every access request? A) Trust all B) Zero Trust C) Shared secrets publicly','B'),
      ('Which technique checks file integrity? A) Hash comparison B) Rename extension C) Hide file','A'),
      ('Which is an example of a symmetric cipher? A) RSA B) AES C) DSA','B'),
      ('Which is an example of an asymmetric algorithm? A) AES B) ChaCha20 C) RSA','C'),
    ]
    for i,(q,a) in enumerate(basics):add('Basics','Cybersecurity concepts','easy' if i<10 else 'medium',q+' Reply with the option letter only.',a)
    assert len(result)==200
    assert len({r[0] for r in result})==200
    assert len({r[3] for r in result})==200
    return result


def main():
    if not DB.exists():
        raise SystemExit(f'Database not found: {DB}. Run from your project folder.')
    rows=make()
    with sqlite3.connect(DB) as conn:
        columns={row[1] for row in conn.execute('PRAGMA table_info(challenges)')}
        expected={'id','title','difficulty','question','answer','points'}
        if not expected.issubset(columns):
            raise SystemExit(f'Unexpected challenges schema: {columns}')
        existing=conn.execute('SELECT COUNT(*) FROM challenges').fetchone()[0]
        collisions=conn.execute('SELECT COUNT(*) FROM challenges WHERE id BETWEEN ? AND ?', (START_ID,START_ID+199)).fetchone()[0]
        if collisions:
            old=conn.execute('SELECT id,title,difficulty,question,answer,points FROM challenges WHERE id BETWEEN ? AND ? ORDER BY id',(START_ID,START_ID+199)).fetchall()
            expected_by_id={r[0]:r for r in rows}
            mismatch=[r[0] for r in old if tuple(r)!=expected_by_id.get(r[0])]
            if mismatch:
                raise SystemExit(f'ID conflict at {mismatch[:10]}. No changes made.')
        conn.executemany('INSERT OR IGNORE INTO challenges (id,title,difficulty,question,answer,points) VALUES (?,?,?,?,?,?)',rows)
        after=conn.execute('SELECT COUNT(*) FROM challenges').fetchone()[0]
        seeded=conn.execute('SELECT COUNT(*) FROM challenges WHERE id BETWEEN ? AND ?',(START_ID,START_ID+199)).fetchone()[0]
        print('Before:',existing,'After:',after,'New challenge IDs present:',seeded)
        for diff,n in conn.execute('SELECT difficulty,COUNT(*) FROM challenges WHERE id BETWEEN ? AND ? GROUP BY difficulty',(START_ID,START_ID+199)):
            print(diff,n)
        if seeded!=200:raise SystemExit('ERROR: not all 200 inserted')
        print('PASS: 200 unique challenges seeded; existing challenges preserved.')

if __name__=='__main__':main()

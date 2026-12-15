"""WebAuthn/passkeys на чистій стандартній бібліотеці (помічник №56).

Атестація лише `none` (приватність, без трекінгу пристроїв), алгоритм
ES256 (COSE -7, P-256) — його підтримують Face ID/Touch ID/Android і
апаратні ключі. Перевіряємо: challenge (одноразовий, у базі хешем),
origin, RP ID hash, прапорці UP/UV, підпис ECDSA, лічильник підписів
(клонований автентифікатор). Жодних зовнішніх залежностей.
"""

from __future__ import annotations

import hashlib
import json

# P-256 (ті самі параметри, що й VAPID ES256 у app.py).
_P = 0xFFFFFFFF00000001000000000000000000000000FFFFFFFFFFFFFFFFFFFFFFFF
_A = _P - 3
_N = 0xFFFFFFFF00000000FFFFFFFFFFFFFFFFBCE6FAADA7179E84F3B9CAC2FC632551
_G = (
    0x6B17D1F2E12C4247F8BCE6E563A440F277037D812DEB33A0F4A13945D898C296,
    0x4FE342E2FE1A7F9B8EE7EB4A7C0F9E162BCE33576B315ECECBB6406837BF51F5)


def _add(p1, p2):
    if p1 is None:
        return p2
    if p2 is None:
        return p1
    x1, y1 = p1
    x2, y2 = p2
    if x1 == x2 and (y1 + y2) % _P == 0:
        return None
    if p1 == p2:
        slope = (3 * x1 * x1 + _A) * pow(2 * y1, -1, _P) % _P
    else:
        slope = (y2 - y1) * pow(x2 - x1, -1, _P) % _P
    x3 = (slope * slope - x1 - x2) % _P
    return x3, (slope * (x1 - x3) - y1) % _P


def _mul(k: int, point=_G):
    result, addend = None, point
    while k:
        if k & 1:
            result = _add(result, addend)
        addend = _add(addend, addend)
        k >>= 1
    return result


def ecdsa_verify(pub_x: int, pub_y: int, message: bytes,
                 der_signature: bytes) -> bool:
    """ECDSA P-256/SHA-256, підпис у DER (як дає WebAuthn)."""
    try:
        if len(der_signature) < 8 or der_signature[0] != 0x30:
            return False
        idx = 2
        if der_signature[1] & 0x80:
            idx += der_signature[1] & 0x7F
        if der_signature[idx] != 0x02:
            return False
        r_len = der_signature[idx + 1]
        r = int.from_bytes(der_signature[idx + 2:idx + 2 + r_len], "big")
        idx += 2 + r_len
        if der_signature[idx] != 0x02:
            return False
        s_len = der_signature[idx + 1]
        s = int.from_bytes(der_signature[idx + 2:idx + 2 + s_len], "big")
    except (IndexError, ValueError):
        return False
    if not (1 <= r < _N and 1 <= s < _N):
        return False
    # Точка на кривій: y^2 = x^3 - 3x + b (mod p).
    b = 0x5AC635D8AA3A93E7B3EBBD55769886BC651D06B0CC53B0F63BCE3C3E27D2604B
    if (pub_y * pub_y - (pow(pub_x, 3, _P) + _A * pub_x + b)) % _P != 0:
        return False
    z = int.from_bytes(hashlib.sha256(message).digest(), "big")
    w = pow(s, -1, _N)
    point = _add(_mul(z * w % _N), _mul(r * w % _N, (pub_x, pub_y)))
    return point is not None and point[0] % _N == r


# -- Мінімальний CBOR-декодер (типи, що трапляються в attestation) ---------

def cbor_decode(data: bytes, pos: int = 0):
    """Повертає (значення, наступна позиція). Кидає ValueError на смітті."""
    if pos >= len(data):
        raise ValueError("cbor_eof")
    initial = data[pos]
    pos += 1
    major, minor = initial >> 5, initial & 0x1F
    if minor < 24:
        arg = minor
    elif minor == 24:
        arg = data[pos]; pos += 1
    elif minor == 25:
        arg = int.from_bytes(data[pos:pos + 2], "big"); pos += 2
    elif minor == 26:
        arg = int.from_bytes(data[pos:pos + 4], "big"); pos += 4
    elif minor == 27:
        arg = int.from_bytes(data[pos:pos + 8], "big"); pos += 8
    else:
        raise ValueError("cbor_indefinite")
    if major == 0:
        return arg, pos
    if major == 1:
        return -1 - arg, pos
    if major == 2:
        end = pos + arg
        if end > len(data):
            raise ValueError("cbor_eof")
        return data[pos:end], end
    if major == 3:
        end = pos + arg
        if end > len(data):
            raise ValueError("cbor_eof")
        return data[pos:end].decode("utf-8"), end
    if major == 4:
        items = []
        for _ in range(arg):
            value, pos = cbor_decode(data, pos)
            items.append(value)
        return items, pos
    if major == 5:
        result = {}
        for _ in range(arg):
            key, pos = cbor_decode(data, pos)
            value, pos = cbor_decode(data, pos)
            result[key] = value
        return result, pos
    if major == 7:
        if minor == 20:
            return False, pos
        if minor == 21:
            return True, pos
        if minor == 22:
            return None, pos
        raise ValueError("cbor_simple")
    raise ValueError("cbor_major")


def parse_auth_data(auth_data: bytes) -> dict:
    """authenticatorData: rpIdHash(32) | flags(1) | signCount(4) |
    [attestedCredentialData: aaguid(16) credIdLen(2) credId COSE-key]."""
    if len(auth_data) < 37:
        raise ValueError("auth_data_short")
    flags = auth_data[32]
    parsed = {
        "rp_id_hash": auth_data[:32],
        "user_present": bool(flags & 0x01),
        "user_verified": bool(flags & 0x04),
        "sign_count": int.from_bytes(auth_data[33:37], "big"),
        "credential_id": None,
        "public_key": None,  # (x, y) для ES256
    }
    if flags & 0x40:  # AT: є attested credential data
        if len(auth_data) < 55:
            raise ValueError("auth_data_short")
        cred_len = int.from_bytes(auth_data[53:55], "big")
        cred_id = auth_data[55:55 + cred_len]
        if len(cred_id) != cred_len:
            raise ValueError("auth_data_short")
        cose, _ = cbor_decode(auth_data, 55 + cred_len)
        if not isinstance(cose, dict) or cose.get(3) != -7:
            raise ValueError("only_es256")
        x, y = cose.get(-2), cose.get(-3)
        if not (isinstance(x, bytes) and isinstance(y, bytes)
                and len(x) == 32 and len(y) == 32):
            raise ValueError("bad_cose_key")
        parsed["credential_id"] = cred_id
        parsed["public_key"] = (int.from_bytes(x, "big"),
                                int.from_bytes(y, "big"))
    return parsed


def check_client_data(client_data_json: bytes, expected_type: str,
                      expected_challenge_b64url: str,
                      allowed_origins: set[str]) -> bool:
    """clientDataJSON: тип, challenge, origin — усе має збігатися."""
    try:
        data = json.loads(client_data_json.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return False
    return (
        data.get("type") == expected_type
        and data.get("challenge") == expected_challenge_b64url
        and data.get("origin") in allowed_origins
        and not data.get("crossOrigin", False)
    )

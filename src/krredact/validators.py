"""공개된 검증식만 쓴다. 번호가 「실제로 존재한다」는 뜻이 아니라 「형식·검증 숫자가 맞는다」는 뜻이다."""
from __future__ import annotations

import calendar


def luhn_ok(digits: str) -> bool:
    """Luhn(mod 10) 검증. ISO/IEC 7812 카드 번호에 쓰이는 공개 알고리즘."""
    if not digits.isdigit() or len(digits) < 2:
        return False
    total = 0
    for i, ch in enumerate(reversed(digits)):
        n = int(ch)
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def rrn_birth_ok(d: str) -> bool:
    """주민등록번호 13자리의 생년월일·성별 칸이 달력상 말이 되는지. 7번째 자리 1·2·5·6=1900년대, 3·4·7·8=2000년대, 9·0=1800년대."""
    if len(d) != 13 or not d.isdigit():
        return False
    yy, mm, dd, g = int(d[0:2]), int(d[2:4]), int(d[4:6]), int(d[6])
    century = {1: 1900, 2: 1900, 5: 1900, 6: 1900, 3: 2000, 4: 2000, 7: 2000, 8: 2000, 9: 1800, 0: 1800}[g]
    year = century + yy
    if not 1 <= mm <= 12:
        return False
    return 1 <= dd <= calendar.monthrange(year, mm)[1]


def rrn_checksum_ok(d: str) -> bool:
    """주민등록번호 검증 숫자: 앞 12자리에 2,3,4,5,6,7,8,9,2,3,4,5 를 곱해 더하고 (11 - 합 mod 11) mod 10 이 13번째 자리.
    참고: 2020-10 이후 발급분은 뒤 6자리가 무작위라 이 검증식이 맞지 않을 수 있다."""
    if len(d) != 13 or not d.isdigit():
        return False
    w = (2, 3, 4, 5, 6, 7, 8, 9, 2, 3, 4, 5)
    s = sum(int(a) * b for a, b in zip(d[:12], w))
    return (11 - s % 11) % 10 == int(d[12])


def brn_checksum_ok(d: str) -> bool:
    """사업자등록번호 10자리 검증: 앞 9자리에 1,3,7,1,3,7,1,3,5 를 곱해 더하고, 9번째 자리×5 의 십의 자리를 더한 뒤
    (10 - 합 mod 10) mod 10 이 10번째 자리."""
    if len(d) != 10 or not d.isdigit():
        return False
    w = (1, 3, 7, 1, 3, 7, 1, 3, 5)
    s = sum(int(a) * b for a, b in zip(d[:9], w)) + (int(d[8]) * 5) // 10
    return (10 - s % 10) % 10 == int(d[9])

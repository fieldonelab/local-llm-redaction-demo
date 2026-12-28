"""검증식 시험. 값은 모두 검증식만 맞춘 가짜 생성값(실존 번호 아님)."""
from krredact import brn_checksum_ok, luhn_ok, rrn_birth_ok, rrn_checksum_ok

FAKE_RRN = "0001013991234"      # 생년월일 2000-01-01, 지역 칸 99(쓰이지 않는 값), 검증 숫자 맞음
FAKE_RRN2 = "9001011991232"     # 1990-01-01
FAKE_BRN = "9991234561"         # 세무서 코드 999(쓰이지 않는 값)


def test_rrn_checksum_hand_computed():
    # 0001013991234: 0*2+0*3+0*4+1*5+0*6+1*7+3*8+9*9+9*2+1*3+2*4+3*5 = 5+7+24+81+18+3+8+15 = 161; 161%11=7; (11-7)%10=4
    assert rrn_checksum_ok(FAKE_RRN)
    assert rrn_checksum_ok(FAKE_RRN2)
    assert not rrn_checksum_ok("0001013991235")
    assert not rrn_checksum_ok("900101199123")  # 12자리


def test_rrn_birth_dates():
    assert rrn_birth_ok(FAKE_RRN) and rrn_birth_ok(FAKE_RRN2)
    assert not rrn_birth_ok("0013013991234")  # 13월
    assert not rrn_birth_ok("0102303991234")  # 2월 30일
    assert rrn_birth_ok("0002293991234")      # 2000-02-29 윤년
    assert not rrn_birth_ok("0102293991234")  # 2001 평년의 2월 29일
    assert not rrn_birth_ok("9001011991234".replace("1991234", "X991234"))  # 숫자 아님


def test_brn_checksum_hand_computed():
    # 999123456: 9*1+9*3+9*7+1*1+2*3+3*7+4*1+5*3+6*5 = 9+27+63+1+6+21+4+15+30 = 176, + 6*5//10 = 3 → 179; (10-9)%10 = 1
    assert brn_checksum_ok(FAKE_BRN)
    assert not brn_checksum_ok("9991234562")
    assert not brn_checksum_ok("999123456")


def test_luhn_public_test_numbers():
    assert luhn_ok("4111111111111111")   # 카드사 공개 시험 번호
    assert luhn_ok("5500000000000004")
    assert not luhn_ok("4111111111111112")
    assert not luhn_ok("abcd")

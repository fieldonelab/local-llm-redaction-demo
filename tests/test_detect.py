"""찾기 시험: 맞게 찾기 + 변형 표기 + 이름 후보. 값은 모두 가짜."""
import pytest

from krredact import detect

RRN, BRN = "000101-3991234", "999-12-34561"


def kinds(text, **kw):
    return [(f.kind, f.text) for f in detect(text, **kw)]


def test_rrn_variants():
    assert kinds(f"주민번호 {RRN}") == [("주민번호", RRN)]
    assert kinds("0001013991234") == [("주민번호", "0001013991234")]
    assert kinds("000101 3991234") == [("주민번호", "000101 3991234")]


def test_rrn_checksum_failure_is_medium_unless_strict():
    f = detect("900101-1991234")
    assert len(f) == 1 and f[0].confidence == "medium"
    assert detect("900101-1991234", strict_rrn=True) == []
    assert detect("9001011991234") == []  # 하이픈도 없고 검증도 안 맞으면 찾지 않음


def test_brn():
    assert kinds(f"사업자등록번호 {BRN}") == [("사업자번호", BRN)]
    assert kinds("9991234561") == [("사업자번호", "9991234561")]
    assert detect("999-12-34562") == []  # 검증 숫자 불일치


@pytest.mark.parametrize("card", ["4111 1111 1111 1111", "4111-1111-1111-1111", "4111111111111111", "5500-0000-0000-0004"])
def test_cards(card):
    assert kinds(f"카드 {card} 결제") == [("카드번호", card)]


def test_card_luhn_failure_not_flagged():
    assert detect("4111 1111 1111 1112") == []


@pytest.mark.parametrize("p", ["010-1234-5678", "010 1234 5678", "010.1234.5678", "01012345678", "+82 10-1234-5678",
                               "+82-10-1234-5678", "02-123-4567", "(02) 123-4567", "031-123-4567", "070-1234-5678", "010-123-4567"])
def test_phone_variants(p):
    assert kinds(f"전화 {p} 로 연락") == [("전화번호", p)]


def test_phone_same_number_same_token():
    from krredact import redact
    r = redact("010-1234-5678 / 010 1234 5678 / +82 10-1234-5678")
    assert r.text.count("[전화번호_1]") == 3 and "[전화번호_2]" not in r.text


def test_email():
    assert kinds("보낸 사람 a.b+c@example.co.kr 입니다") == [("이메일", "a.b+c@example.co.kr")]


def test_account_needs_context():
    acct = "000-000000-00-000"
    assert kinds(f"국민은행 계좌 {acct} 로 입금") == [("계좌번호", acct)]
    assert kinds(f"입금계좌: {acct}") == [("계좌번호", acct)]
    assert detect(f"문서번호 {acct}") == []  # 맥락 없으면 찾지 않음(오탐 방지)


def test_names_by_context():
    assert kinds("담당자: 김민수") == [("이름", "김민수")]
    assert kinds("박지훈 팀장님께 전달") == [("이름", "박지훈")]
    assert kinds("이영희 고객님") == [("이름", "이영희")]
    assert kinds("김민수 씨가 왔다") == [("이름", "김민수")]
    assert detect("담당자: 김민수", names="off") == []


def test_names_not_flagged_without_context():
    # 이름처럼 보여도 라벨·호칭이 없으면 찾지 않는다(오탐 방지).
    assert detect("김치찌개와 박스 포장, 이번 달 정리") == []
    assert detect("이사회 의결과 사원증 발급") == []


def test_overlap_priority():
    # 주민번호 안의 숫자가 전화번호·계좌로 중복 잡히지 않는다.
    assert [f.kind for f in detect(f"국민은행 계좌 {RRN}")] == ["주민번호"]


@pytest.mark.parametrize("s,name", [
    ("담당자: 김민수입니다.", "김민수"),
    ("박지훈 팀장님께도 전달", "박지훈"),
    ("박지훈 팀장님께서도 확인", "박지훈"),
    ("예금주 최서연이고 계좌는", "최서연"),
    ("이영희 고객님은 오늘", "이영희"),
])
def test_names_with_particles(s, name):
    assert [f.text for f in detect(s) if f.kind == "이름"] == [name]

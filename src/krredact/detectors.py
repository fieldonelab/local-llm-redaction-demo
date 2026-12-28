"""한국어 개인정보 후보 찾기. 정규식으로 후보를 찾고, 가능한 것은 검증식으로 걸러 오탐을 줄인다.

종류(kind): 주민번호 · 사업자번호 · 카드번호 · 계좌번호 · 전화번호 · 이메일 · 이름
신뢰도(confidence): high(검증식 통과), medium(형식만 맞음 — 맥락이 근거), low
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .validators import brn_checksum_ok, luhn_ok, rrn_birth_ok, rrn_checksum_ok


@dataclass(frozen=True)
class Finding:
    kind: str
    start: int
    end: int
    text: str
    confidence: str
    reason: str = ""


# 숫자 덩어리의 앞뒤가 숫자·점·쉼표·영문이면 후보에서 뺀다(버전·IP·금액·해시 안에 끼어든 숫자 방지).
_L = r"(?<![\d.,A-Za-z_])"
_R = r"(?![\d]|[.,]\d|[A-Za-z_])"
_SEP = r"[-\s.]"


def _digits(s: str) -> str:
    return re.sub(r"\D", "", s)


# ---------- 주민등록번호 ----------
_RRN = re.compile(_L + r"(\d{6})(?:-|\s)?(\d{7})" + _R)


def find_rrn(text: str, strict: bool = False):
    for m in _RRN.finditer(text):
        d = m.group(1) + m.group(2)
        if not rrn_birth_ok(d):
            continue
        hyphen = "-" in m.group(0) or " " in m.group(0)
        if rrn_checksum_ok(d):
            yield Finding("주민번호", m.start(), m.end(), m.group(0), "high", "생년월일·검증 숫자 일치")
        elif not strict and hyphen:
            # 2020-10 이후 발급분은 검증 숫자가 맞지 않을 수 있다 → 하이픈·생년월일이 맞으면 후보로 둔다.
            yield Finding("주민번호", m.start(), m.end(), m.group(0), "medium", "생년월일 형식만 일치(검증 숫자 불일치)")


# ---------- 사업자등록번호 ----------
_BRN = re.compile(_L + r"(\d{3})-(\d{2})-(\d{5})" + _R + "|" + _L + r"([1-9]\d{9})" + _R)


def find_brn(text: str):
    for m in _BRN.finditer(text):
        d = _digits(m.group(0))
        if brn_checksum_ok(d):
            yield Finding("사업자번호", m.start(), m.end(), m.group(0), "high", "검증 숫자 일치")


# ---------- 카드번호 ----------
_CARD = re.compile(_L + r"(\d{4})([-\s]?)(\d{4})\2(\d{4})\2(\d{4})" + _R + "|" + _L + r"(\d{4})([-\s])(\d{6})\7(\d{5})" + _R)


def find_card(text: str):
    for m in _CARD.finditer(text):
        d = _digits(m.group(0))
        if len(d) in (15, 16) and d[0] in "34569" and luhn_ok(d):
            yield Finding("카드번호", m.start(), m.end(), m.group(0), "high", "Luhn 일치")


# ---------- 전화번호 ----------
_LP = r"(?<![\d,])(?<!\d\.)"  # 앞이 숫자·쉼표·「숫자.」이면 제외(Tel. 같은 글자 뒤는 허용)
_S = r"[-. ]?"
_AREA = r"(?:01[016789]|02|0[3-6][1-5]|070|050\d?)"
_DOMESTIC = re.compile(_LP + r"(" + _AREA + r")(" + _S + r")(\d{3,4})\2(\d{4})" + _R + "|" + _LP + r"\((0[2-6]\d?)\)\s?(\d{3,4})[-. ]?(\d{4})" + _R)
_INTL = re.compile(_LP + r"\+82[-. ]?\(?0?\)?[-. ]?(1[016789]|2|[3-6][1-5]|70)" + _S + r"(\d{3,4})" + _S + r"(\d{4})" + _R)


def find_phone(text: str):
    """휴대폰·지역번호·인터넷전화(070)·+82. 구분자는 하이픈·점·공백·없음을 모두 받는다.
    대표번호(1588-xxxx 등)는 개인 정보가 아니라 보고 찾지 않는다."""
    for pat in (_DOMESTIC, _INTL):
        for m in pat.finditer(text):
            raw = m.group(0)
            d = _digits(raw)
            if not 9 <= len(d) <= (13 if raw.startswith("+") else 11):
                continue
            if re.fullmatch(r"(19|20)\d{2}[.]\d{2}[.]\d{2,}", raw):  # 2024.12.28 같은 날짜
                continue
            sep = any(c in raw for c in "-. ()+")
            yield Finding("전화번호", m.start(), m.end(), raw, "high" if sep else "medium", "전화번호 형식" + ("" if sep else "(구분자 없음)"))


# ---------- 이메일 ----------
_EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")


def find_email(text: str):
    for m in _EMAIL.finditer(text):
        yield Finding("이메일", m.start(), m.end(), m.group(0), "high", "이메일 형식")


# ---------- 계좌번호 ----------
_BANKS = ("국민", "신한", "우리", "하나", "농협", "기업", "카카오뱅크", "카카오", "토스뱅크", "토스", "케이뱅크", "SC제일", "제일", "씨티", "부산", "대구", "경남", "광주", "전북", "제주", "수협", "새마을", "신협", "우체국", "산업", "IBK", "KB", "NH")
_ACC_CONTEXT = re.compile(r"(?:계좌|입금|송금|이체|예금주|(?:%s)\s?은행|(?:%s))[^\d\n]{0,12}$" % ("|".join(_BANKS), "|".join(_BANKS)))
_ACCOUNT = re.compile(_L + r"\d{2,6}-\d{2,6}-\d{2,8}(?:-\d{1,4})?" + _R + "|" + _L + r"\d{3}-\d{2}-\d{6,7}" + _R)


def find_account(text: str):
    """계좌번호는 은행마다 형식이 달라 숫자 모양만으로는 판별할 수 없다 → **맥락(계좌·입금·은행 이름 등)이 앞에 있을 때만** 찾는다."""
    for m in _ACCOUNT.finditer(text):
        n = len(_digits(m.group(0)))
        if not 10 <= n <= 14:
            continue
        before = text[max(0, m.start() - 24): m.start()]
        if _ACC_CONTEXT.search(before):
            yield Finding("계좌번호", m.start(), m.end(), m.group(0), "medium", "계좌·은행 맥락 + 숫자 형식")


# ---------- 이름 후보 ----------
# 흔한 성(우리나라 인구 대부분을 덮는 목록). 휴리스틱이므로 놓치거나 잘못 잡을 수 있다.
_SURNAMES = "김이박최정강조윤장임한오서신권황안송류유홍전고문양손배백허남심노하곽성차주우구나민진지엄채원천방공현함변염여추도소석선설마길연위표명기반왕금옥육인맹제모탁국어은편용예경봉"
_TITLES = ("님", "씨", "대표님", "대표", "사장님", "사장", "이사님", "이사", "팀장님", "팀장", "부장님", "부장", "차장님", "차장", "과장님", "과장", "대리님", "대리", "사원", "주임", "실장님", "실장", "본부장", "교수님", "교수", "박사님", "선생님", "고객님", "고객", "담당자", "원장님", "원장", "의원")
_TITLE_RE = "|".join(sorted(_TITLES, key=len, reverse=True))
_END = r"(?=(?:께서|께|에게|한테|으로|로|입니다|이에요|예요|이고|이며|이|가|은|는|을|를|의|와|과|랑|도|만){0,2}(?![가-힣]))"  # 조사·서술어가 붙어도 이름으로 본다
_NAME_AFTER_LABEL = re.compile(r"(?:성명|이름|담당자|예금주|대표자|신청인|성함|작성자|수신인)\s*[:：]?\s*([%s][가-힣]{1,2})" % _SURNAMES + _END)
_NAME_BEFORE_TITLE = re.compile(r"(?<![가-힣])([%s][가-힣]{1,2}?)(?:\s?(?:%s))" % (_SURNAMES, _TITLE_RE) + _END)
_NOT_NAMES = {"이사", "정부", "고객", "사장", "대표", "부장", "과장", "대리", "교수", "박사", "주임", "사원", "실장", "원장", "의원", "담당"}


def find_name(text: str, mode: str = "context"):
    """mode: 'context'(라벨 뒤·직함 앞에 있는 이름만, 기본) | 'off'."""
    if mode == "off":
        return
    seen = set()
    for pat, why in ((_NAME_AFTER_LABEL, "라벨(성명·담당자 등) 뒤"), (_NAME_BEFORE_TITLE, "직함·호칭 앞")):
        for m in pat.finditer(text):
            s, e = m.start(1), m.end(1)
            nm = m.group(1)
            if nm in _NOT_NAMES or (s, e) in seen:
                continue
            seen.add((s, e))
            yield Finding("이름", s, e, nm, "low", f"이름 후보({why})")


DETECTORS = (find_rrn, find_brn, find_card, find_phone, find_email, find_account)

# 겹칠 때 우선순위(앞이 우선): 검증식이 있는 것을 먼저.
PRIORITY = {"주민번호": 0, "사업자번호": 1, "카드번호": 2, "이메일": 3, "전화번호": 4, "계좌번호": 5, "이름": 6}


def detect(text: str, names: str = "context", strict_rrn: bool = False):
    found = list(find_rrn(text, strict=strict_rrn)) + list(find_brn(text)) + list(find_card(text)) + list(find_phone(text)) + list(find_email(text)) + list(find_account(text)) + list(find_name(text, names))
    found.sort(key=lambda f: (PRIORITY[f.kind], f.start))
    kept: list[Finding] = []
    for f in found:  # 우선순위가 높은 것이 겹치는 낮은 것을 이긴다
        if all(f.end <= k.start or f.start >= k.end for k in kept):
            kept.append(f)
    kept.sort(key=lambda f: f.start)
    return kept

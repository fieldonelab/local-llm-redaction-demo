"""가림 처리와 되돌리기. 같은 값은 같은 표지(예: [이름_1])로 바꿔 LLM 이 문맥을 따라갈 수 있게 한다."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .detectors import Finding, detect

_TOKEN = re.compile(r"\[[가-힣]+_\d+\]")


@dataclass
class Redaction:
    text: str
    findings: list
    mapping: dict = field(default_factory=dict)  # 표지 → 원문. 이 값은 PC 밖으로 보내지 않는다.

    def restore(self, reply: str) -> str:
        """LLM 답변 속의 표지를 원문으로 되돌린다. 모르는 표지는 그대로 둔다."""
        return _TOKEN.sub(lambda m: self.mapping.get(m.group(0), m.group(0)), reply)

    def report(self) -> list:
        """원문 없이 종류·위치·신뢰도만(공유·기록용)."""
        return [dict(kind=f.kind, start=f.start, end=f.end, confidence=f.confidence, reason=f.reason) for f in self.findings]


def _norm(f: Finding) -> str:
    """같은 값의 표기 변형(구분자·+82)을 같은 표지로 묶기 위한 키."""
    d = re.sub(r"[\s.\-()]", "", f.text)
    if f.kind == "전화번호":
        d = re.sub(r"^\+82", "0", d).replace("(0)", "").replace("+", "")
        d = re.sub(r"^0{2,}", "0", d)
    return d


def redact(text: str, names: str = "context", strict_rrn: bool = False, style: str = "token") -> Redaction:
    """style: 'token' → [주민번호_1] | 'mask' → 별표(되돌리기 불가, 매핑 없음)"""
    findings = detect(text, names=names, strict_rrn=strict_rrn)
    ids: dict = {}
    counters: dict = {}
    mapping: dict = {}
    out, pos = [], 0
    for f in findings:
        out.append(text[pos:f.start])
        if style == "mask":
            out.append(f"[{f.kind}:{'*' * min(max(len(f.text), 3), 8)}]")
        else:
            key = (f.kind, _norm(f))
            if key not in ids:
                counters[f.kind] = counters.get(f.kind, 0) + 1
                ids[key] = f"[{f.kind}_{counters[f.kind]}]"
                mapping[ids[key]] = f.text
            out.append(ids[key])
        pos = f.end
    out.append(text[pos:])
    return Redaction("".join(out), findings, mapping if style == "token" else {})


def assert_no_leak(redacted_text: str, mapping: dict):
    """가린 글에 원문이 남아 있으면 예외. LLM 에 보내기 직전의 마지막 확인."""
    for token, original in mapping.items():
        if original and original in redacted_text:
            raise ValueError(f"원문이 남아 있음: {token}")

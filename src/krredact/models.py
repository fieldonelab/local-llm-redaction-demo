"""모델 연결. Ollama 가 없어도 돌아가는 가짜 모델을 함께 둔다. 표준 라이브러리만 쓴다."""
from __future__ import annotations

import json
import re
import urllib.request

from .redactor import assert_no_leak, redact


class FakeModel:
    """Ollama 없이 흐름을 시험하는 가짜 모델: 받은 글의 표지를 세어 한 줄 요약을 돌려준다.
    일부러 「표지를 그대로 되풀이」하므로, 되돌리기까지 거치면 실제 모델을 쓴 것과 같은 모양이 된다."""

    name = "fake"

    def __init__(self):
        self.received: list[str] = []  # 시험에서 「모델이 무엇을 받았는지」 확인하는 용도

    def chat(self, prompt: str) -> str:
        self.received.append(prompt)
        tokens = re.findall(r"\[[가-힣]+_\d+\]", prompt)
        uniq = list(dict.fromkeys(tokens))
        who = next((t for t in uniq if t.startswith("[이름_")), None)
        head = f"{who} 님 관련 문의로 보입니다. " if who else "문의로 보입니다. "
        return head + f"개인정보 표지 {len(uniq)}개가 들어 있습니다: {', '.join(uniq) if uniq else '없음'}."


class OllamaClient:
    """Ollama 로컬 서버(기본 http://localhost:11434)의 /api/chat 을 부른다. 스트리밍 없이 한 번에 받는다."""

    def __init__(self, model: str, host: str = "http://localhost:11434", timeout: float = 120.0):
        self.name = f"ollama:{model}"
        self.model, self.host, self.timeout = model, host.rstrip("/"), timeout

    def chat(self, prompt: str) -> str:
        body = json.dumps({"model": self.model, "stream": False, "messages": [{"role": "user", "content": prompt}]}).encode()
        req = urllib.request.Request(f"{self.host}/api/chat", data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:  # 로컬 주소만 쓰는 것을 전제로 한다
            return json.loads(r.read())["message"]["content"]


def ask(model, prompt: str, **redact_kw):
    """가리고 → 모델에 보내고 → 답변의 표지를 되돌린다. 반환: (되돌린 답변, 모델이 받은 글, Redaction)"""
    red = redact(prompt, **redact_kw)
    assert_no_leak(red.text, red.mapping)
    raw = model.chat(red.text)
    return red.restore(raw), red.text, red

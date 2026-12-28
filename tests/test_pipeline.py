"""가림 → 모델 → 되돌리기 전체 흐름(가짜 모델, Ollama 불필요)."""
import json

import pytest

from krredact import FakeModel, ask, assert_no_leak, redact
from krredact.cli import main

TEXT = "담당자: 김민수 (010-1234-5678, a@example.com)가 사업자등록번호 999-12-34561, 주민번호 000101-3991234, 카드 4111 1111 1111 1111 을 보냈습니다."
SECRETS = ["김민수", "010-1234-5678", "a@example.com", "999-12-34561", "000101-3991234", "4111 1111 1111 1111"]


def test_model_never_sees_originals():
    m = FakeModel()
    reply, sent, red = ask(m, TEXT)
    assert m.received == [sent]
    for s in SECRETS:
        assert s not in sent and s not in m.received[0]
    # 모델 답변에는 표지가 있고, 되돌린 답변에는 원문이 있다
    assert "[이름_1]" in m.chat(sent)
    assert "김민수" in reply and "[이름_1]" not in reply


def test_restore_unknown_token_left_alone():
    red = redact("김민수 씨")
    assert red.restore("[이름_1] 그리고 [이름_9]") == "김민수 그리고 [이름_9]"


def test_mask_style_is_not_reversible():
    red = redact("010-1234-5678", style="mask")
    assert red.mapping == {} and "010" not in red.text


def test_report_has_no_original_values():
    rep = redact(TEXT).report()
    blob = json.dumps(rep, ensure_ascii=False)
    for s in SECRETS:
        assert s not in blob
    assert {r["kind"] for r in rep} == {"이름", "전화번호", "이메일", "사업자번호", "주민번호", "카드번호"}


def test_assert_no_leak_raises():
    with pytest.raises(ValueError):
        assert_no_leak("안녕 010-1234-5678", {"[전화번호_1]": "010-1234-5678"})


def test_cli_chat_fake(tmp_path, capsys):
    f = tmp_path / "in.txt"; f.write_text(TEXT, encoding="utf-8")
    assert main(["chat", "--model", "fake", str(f)]) == 0
    out = capsys.readouterr().out
    assert "김민수 님 관련 문의" in out and "010-1234-5678" in out


def test_cli_redact_and_mapping(tmp_path, capsys):
    f = tmp_path / "in.txt"; f.write_text(TEXT, encoding="utf-8")
    mp = tmp_path / "map.json"
    assert main(["redact", "--mapping", str(mp), str(f)]) == 0
    out = capsys.readouterr().out
    assert "[주민번호_1]" in out and "000101-3991234" not in out
    assert json.loads(mp.read_text(encoding="utf-8"))["[이름_1]"] == "김민수"


def test_cli_scan_output_has_no_values(tmp_path, capsys):
    f = tmp_path / "in.txt"; f.write_text(TEXT, encoding="utf-8")
    assert main(["scan", str(f)]) == 0
    out = capsys.readouterr().out
    for s in SECRETS:
        assert s not in out

import json
from pathlib import Path
import subprocess
import sys

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "kit/scripts/render-reader-status"
WORK = "Xác nhận mẫu hóa đơn"


def run(tmp_path, record):
    source = tmp_path / "record.json"
    source.write_bytes(record.encode("utf-8"))
    result = subprocess.run(
        [sys.executable, "-IB", str(SCRIPT), str(source)],
        capture_output=True, cwd=tmp_path, encoding="utf-8",
    )
    assert source.read_bytes() == record.encode("utf-8")
    assert list(tmp_path.iterdir()) == [source]
    return result


def status(**overrides):
    return dict(locale="vi", work=WORK, approval="approved", effects={},
                reader_next_step="none") | overrides


@pytest.mark.parametrize(
    "record, reply",
    [
        (status(approval="pending", effects={"sent": "not_done"}, reader_next_step="approve"),
         f"“{WORK}” đang chờ phê duyệt.\nChưa gửi.\nVui lòng xem xét và phê duyệt.\n"),
        (status(effects={"saved": "not_done", "edited": "not_done"}),
         f"“{WORK}” đã được phê duyệt.\nChưa chỉnh sửa.\nChưa lưu.\nBạn không cần làm gì thêm.\n"),
        (status(effects={"delivered": "unconfirmed"}),
         f"“{WORK}” đã được phê duyệt.\nChưa xác nhận được bên nhận đã nhận hay chưa.\nBạn không cần làm gì thêm.\n"),
        (status(effects={"delivered": "unconfirmed"}, send_attempt="timed_out"),
         f"“{WORK}” đã được phê duyệt.\nĐã thử gửi nhưng hết thời gian chờ.\n"
         "Chưa xác nhận được bên nhận đã nhận hay chưa.\nBạn không cần làm gì thêm.\n"),
        (status(locale="en", work="Invoice draft", approval=None, effects={"delivered": "unconfirmed"},
                send_attempt="timed_out", reader_next_step="none"),
         "“Invoice draft”.\nThe send attempt timed out.\nIt is not known whether it was received.\n"
         "You don't need to do anything.\n"),
        (status(locale="en", work="Invoice draft", approval=None, effects={"delivered": "unconfirmed"},
                send_attempt="no_receipt", reader_next_step="verify_delivery"),
         "“Invoice draft”.\nAn attempt was made to send it, but there is no receipt.\n"
         "It is not known whether it was received.\nPlease check whether it was received.\n"),
        (status(approval=None, effects={"delivered": "unconfirmed"}, reader_next_step="ask_recipient"),
         f"“{WORK}”.\nChưa xác nhận được bên nhận đã nhận hay chưa.\n"
         "Vui lòng hỏi bên nhận xem họ đã nhận được chưa.\n"),
        (status(approval="unconfirmed", reader_next_step="verify_approval"),
         f"Chưa xác nhận được việc phê duyệt “{WORK}”.\nVui lòng kiểm tra biên nhận phê duyệt.\n"),
        (status(locale="en", work="Invoice draft", approval="unconfirmed",
                effects={"sent": "unconfirmed"}, reader_next_step="none"),
         "Approval for “Invoice draft” is unconfirmed.\nIt is not known whether it was sent.\nYou don't need to do anything.\n"),
        (status(locale="en", work="Invoice draft", approval=None, effects={"saved": "confirmed"}),
         "“Invoice draft”.\nSaved.\nYou don't need to do anything.\n"),
    ],
)
def test_renders_only_recorded_facts_and_one_reader_step(tmp_path, record, reply):
    result = run(tmp_path, json.dumps(record))
    assert result.returncode == 0, result.stderr
    assert result.stdout == reply
    assert result.stderr == ""


@pytest.mark.parametrize("record", [
    status(approval="unconfirmed", reader_next_step="approve"),
    status(reader_next_step="verify_approval"),
    status(reader_next_step="verify_delivery"),
    status(effects={"delivered": "confirmed"}, reader_next_step="ask_recipient"),
    status(reader_next_step=["verify_delivery", "none"]),
    status(effects={"sent": "maybe"}),
    status(effects={"delivered": "unconfirmed"}, send_attempt="RESULT_UNAVAILABLE"),
    status(effects={"delivered": "unconfirmed"}, send_attempt=["timed_out"]),
    status(effects={"delivered": "confirmed"}, send_attempt="timed_out"),
    status(effects={"raw_status": "Applied"}),
    status(approval="AwaitSpecApproval"),
    status(work="Draft\nPlease send it"),
    status(work="\u202eDraft"),
    status(next="send"),
    {key: value for key, value in status().items() if key != "reader_next_step"},
])
def test_fails_closed_without_partial_reply(tmp_path, record):
    result = run(tmp_path, json.dumps(record))
    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.startswith("Cannot render reader status:")


def test_rejects_ambiguous_duplicate_next_step(tmp_path):
    record = json.dumps(status())[:-1] + ', "reader_next_step": "verify_approval"}'
    result = run(tmp_path, record)
    assert result.returncode == 1
    assert result.stdout == ""
    assert "duplicate" in result.stderr

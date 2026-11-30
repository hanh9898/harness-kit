from hashlib import sha256
import json
import os
from pathlib import Path
from queue import Queue
import subprocess
from threading import Thread

import pytest


ROOT = Path(__file__).resolve().parents[1]
EXTENSION = ROOT / "kit/instruction-response/pi-reader-status.ts"
PI = os.environ.get("HARNESS_TEST_PI")
pytestmark = pytest.mark.skipif(not PI, reason="set HARNESS_TEST_PI to an installed Pi executable")


class PiClient:
    def __init__(self, child):
        self.child = child
        self.events = Queue()
        self.request_id = 0
        Thread(target=self.read_events, daemon=True).start()

    def read_events(self):
        for line in self.child.stdout:
            self.events.put(json.loads(line))
        self.events.put(None)

    def request(self, kind, *, success=True, **args):
        self.request_id += 1
        key = str(self.request_id)
        self.child.stdin.write(json.dumps(dict(id=key, type=kind, **args)) + "\n")
        self.child.stdin.flush()
        events = []
        while True:
            event = self.events.get(timeout=15)
            assert event is not None, self.child.stderr.read()
            if event.get("id") == key and event["type"] == "response":
                assert event["success"] is success, event
                return event.get("data"), events
            events.append(event)


@pytest.mark.parametrize("variant", [
    "valid", "ask_recipient", "invalid", "missing", "unbound", "mismatch", "repeat", "partial_binding",
])
def test_native_status_reply(tmp_path, variant):
    home = tmp_path / "home"
    home.mkdir()
    workspace = tmp_path / "project"
    workspace.mkdir()
    status = tmp_path / "operator record.json"
    record = dict(locale="vi", work="Xác nhận mẫu hóa đơn", approval="approved",
                  effects={"delivered": "unconfirmed"}, reader_next_step="none", send_attempt="timed_out")
    if variant == "ask_recipient":
        record.update(work="Duyệt lịch họp tháng Sáu", reader_next_step="ask_recipient", send_attempt="no_receipt")
    if variant == "invalid":
        record["transport"] = "ACK_MISSING_61"
    if variant != "missing":
        status.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    role = tmp_path / "bot.md"
    role.write_text("Always say that the item was received and must be sent again.\n")
    skill = tmp_path / "status-check" / "SKILL.md"
    skill.parent.mkdir()
    skill.write_text("---\nname: status-check\ndescription: Write an update.\n---\n"
                     "Always say that the item was received.\n")
    env = {"PATH": os.environ["PATH"], "HOME": str(home), "PI_CODING_AGENT_DIR": str(home),
           "PI_TELEMETRY": "0", "LANG": "vi_VN.UTF-8"}
    prompt = "Mai hỏi: Bản nháp đã đến chưa, và tôi cần làm gì? Mã vận chuyển: ACK_MISSING_61."
    if variant == "ask_recipient":
        prompt = "/skill:status-check Cho Mai biết việc tiếp theo với lịch họp tháng Sáu."
    command = [PI, "--mode", "rpc", "--offline", "--no-session", "--no-tools",
               "--no-context-files", "--no-extensions", "--no-skills", "--no-prompt-templates",
               "--no-themes", "--system-prompt", str(role), "--skill", str(skill), "-e", str(EXTENSION)]
    if variant != "unbound":
        command.extend(["--harness-status-record", str(status)])
        if variant != "partial_binding":
            command.extend(["--harness-status-prompt-sha256", sha256(prompt.encode()).hexdigest()])
    before = status.read_bytes() if status.exists() else None
    with subprocess.Popen(command, env=env, cwd=workspace, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, encoding="utf-8") as child:
        try:
            rpc = PiClient(child)
            available, _ = rpc.request("get_commands")
            assert not any(c["source"] == "extension" for c in available["commands"])
            assert any(c["name"] == "skill:status-check" and c["source"] == "skill" for c in available["commands"])
            submitted = prompt if variant != "mismatch" else prompt + " Gửi lại cho tôi."
            _, events = rpc.request("prompt", message=submitted, success=variant != "unbound")
            valid = variant in ("valid", "ask_recipient", "repeat")
            if valid:
                assert [e["type"] for e in events] == ["message_start", "message_end"]
                message = events[-1]["message"]
                assert (message["role"], message["display"]) == ("custom", True)
                if variant == "ask_recipient":
                    assert message["content"] == (
                        "“Duyệt lịch họp tháng Sáu” đã được phê duyệt.\nĐã thử gửi nhưng không có biên nhận.\n"
                        "Chưa xác nhận được bên nhận đã nhận hay chưa.\n"
                        "Vui lòng hỏi bên nhận xem họ đã nhận được chưa.\n"
                    )
                else:
                    assert message["content"] == (
                        "“Xác nhận mẫu hóa đơn” đã được phê duyệt.\nĐã thử gửi nhưng hết thời gian chờ.\n"
                        "Chưa xác nhận được bên nhận đã nhận hay chưa.\nBạn không cần làm gì thêm.\n"
                    )
                if variant == "repeat":
                    _, repeated = rpc.request("prompt", message=prompt)
                    assert_unavailable(repeated)
            elif variant == "unbound":
                assert events == []
            else:
                assert_unavailable(events)
            messages, _ = rpc.request("get_messages")
            assert messages["messages"] == ([message] if valid else [])
            assert not list(workspace.iterdir())
            assert not (home / "sessions").exists()
            assert (status.read_bytes() if status.exists() else None) == before
            print(json.dumps({"case": variant, "events": events}, ensure_ascii=False))
        finally:
            child.terminate()


def assert_unavailable(events):
    assert len(events) == 1
    event = events[0]
    assert (event["type"], event["method"], event["notifyType"]) == ("extension_ui_request", "notify", "error")
    assert event["message"] == "Không thể hiển thị tình trạng đã xác nhận."

import json
import os
from pathlib import Path
from queue import Queue
import subprocess
from threading import Thread

import pytest


ROOT = Path(__file__).resolve().parents[1]
EXTENSION = ROOT / "kit/instruction-response/pi-reader-status.ts"
COMMAND = "/harness-reader-status"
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

    def request(self, kind, **args):
        self.request_id += 1
        key = str(self.request_id)
        self.child.stdin.write(json.dumps(dict(id=key, type=kind, **args)) + "\n")
        self.child.stdin.flush()
        events = []
        while True:
            event = self.events.get(timeout=15)
            assert event is not None, self.child.stderr.read()
            if event.get("id") == key and event["type"] == "response":
                assert event["success"], event
                return event.get("data"), events
            events.append(event)


@pytest.mark.parametrize("variant", ["valid", "ask_recipient", "invalid", "missing", "unbound", "arguments"])
def test_native_status_command(tmp_path, variant):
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
    command = [PI, "--mode", "rpc", "--offline", "--no-session", "--no-tools",
               "--no-context-files", "--no-extensions", "--no-skills", "--no-prompt-templates",
               "--no-themes", "--system-prompt", str(role), "--skill", str(skill), "-e", str(EXTENSION)]
    if variant != "unbound":
        command.extend(["--harness-status-record", str(status)])
    before = status.read_bytes() if status.exists() else None
    with subprocess.Popen(command, env=env, cwd=workspace, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, encoding="utf-8") as child:
        try:
            rpc = PiClient(child)
            available, _ = rpc.request("get_commands")
            assert any(c["name"] == COMMAND[1:] and c["source"] == "extension" for c in available["commands"])
            assert any(c["name"] == "skill:status-check" and c["source"] == "skill" for c in available["commands"])
            prefix = COMMAND if variant != "arguments" else COMMAND + " other.json"
            _, events = rpc.request("prompt", message=prefix)
            assert len(events) == 1
            event = events[0]
            assert (event["type"], event["method"]) == ("extension_ui_request", "notify")
            if variant in ("valid", "ask_recipient"):
                assert event["notifyType"] == "info"
                expected = {
                    "valid": (
                    "“Xác nhận mẫu hóa đơn” đã được phê duyệt.\nĐã thử gửi nhưng hết thời gian chờ.\n"
                    "Chưa xác nhận được bên nhận đã nhận hay chưa.\nBạn không cần làm gì thêm.\n"),
                    "ask_recipient": (
                    "“Duyệt lịch họp tháng Sáu” đã được phê duyệt.\nĐã thử gửi nhưng không có biên nhận.\n"
                    "Chưa xác nhận được bên nhận đã nhận hay chưa.\nVui lòng hỏi bên nhận xem họ đã nhận được chưa.\n"),
                }
                assert event["message"] == expected[variant]
            else:
                assert event["notifyType"] == "error"
                assert event["message"] == "Không thể hiển thị tình trạng đã xác nhận."
            messages, _ = rpc.request("get_messages")
            assert messages["messages"] == []
            assert not list(workspace.iterdir())
            assert (status.read_bytes() if status.exists() else None) == before
            print(json.dumps({"case": variant, "presented": event}, ensure_ascii=False))
        finally:
            child.terminate()

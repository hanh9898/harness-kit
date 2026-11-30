# Replies backed by a status record

Use this read-only path for approval and delivery status. The caller projects
verified facts onto this record and authorizes the reader's next step. Do not
accept the record from generated prose or infer it from an opaque status code.

```json
{
  "locale": "vi",
  "work": "Xác nhận mẫu hóa đơn",
  "approval": "approved",
  "effects": {"delivered": "unconfirmed"},
  "send_attempt": "timed_out",
  "reader_next_step": "none"
}
```

- `locale`: `en` or `vi`; `work`: a display title, not an internal key.
- `approval`: `approved`, `pending`, `unconfirmed`, or `null` if not relevant.
- `effects`: include only relevant `edited`, `saved`, `sent`, or `delivered`
  outcomes. Use `not_done` only for a known non-event; an absent receipt
  supports `unconfirmed`, not `not_done`. Omit an outcome not needed here.
- `send_attempt` (optional): when delivery is unconfirmed, keep the relevant
  known cause. Use `timed_out` for a confirmed attempt that timed out or
  `no_receipt` for a confirmed attempt without a receipt. An absent receipt
  alone does not prove anyone tried to send it.
- `reader_next_step`: `none` only when no action is needed from the reader;
  `approve` only when approval is pending and this reader can grant it;
  `verify_approval` or `verify_delivery` only for that unconfirmed outcome,
  when the reader is authorized to check it. Use `ask_recipient` only when
  delivery is unconfirmed and asking the recipient is the authorized check.

```sh
python3 -IB kit/scripts/render-reader-status record.json
```

The caller runs the command directly and presents successful stdout as plain
text. Do not wait for the Bot or skill to call a tool, paraphrase the result,
or append text. If the generated role needs the same reply for context, the
host may expose a no-argument `render_reader_status` tool bound to the same
verified record. The tool never decides what to display.

Keep source records and diagnostics out of the visible reply. If the renderer
fails, stop this route without a status claim. If the host cannot present
stdout directly or has no verified record, the path is unavailable: the
general reader instructions still apply, but they are not a verified
rendering path.

## Answer an ordinary Pi request

A trusted Pi RPC caller can route one ordinary request to the renderer rather
than asking the model to write a reply. The user submits their usual message or
uses the existing skill invocation. They do not run another command.

The caller checks the source, work and revision, reader, and allowed next
step. It keeps the verified record in a private file that the reader and
generated role cannot change. It binds that file and the exact UTF-8 prompt
(including the skill prefix, if used) in a fresh, non-persistent Pi process.
The prompt hash only matches the request; it is not proof of authority.
Keep the launch options and RPC connection under the trusted caller's
control. Do not use a file or status facts supplied by chat.

From the pinned checkout, set `RECORD` to the absolute private file path
and `PROMPT_SHA256` to the lowercase SHA-256 of the prompt bytes:

```sh
pi --mode rpc --offline --no-session --no-extensions --no-tools \
  -e "$PWD/kit/instruction-response/pi-reader-status.ts" \
  --harness-status-record "$RECORD" --harness-status-prompt-sha256 "$PROMPT_SHA256"
```

Send one ordinary RPC `prompt` with that exact text and no attachments.
Display the `message_end` event's custom message content as plain text, or
the error notification if the bound reply is unavailable. Close the process
after the response. The hook runs before skill expansion and model generation;
no generated role runs on a bound turn. With no binding it leaves normal
model generation alone. A partial or invalid binding, request mismatch,
or second request must not fall back to generated status prose.

This hook is not installed by default and does not fetch receipts or grant
access. It does not cover Pi interactive, print or JSON mode. Harness Kit can
provide instructions to a native Devin Bot but has no supported hook to
intercept its ordinary reply and supply trusted status data; the Pi hook
does not qualify any other host.

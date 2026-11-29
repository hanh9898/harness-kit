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

## Show the reply in Pi

This is an opt-in, local command. Use it only in the session that is authorized
to read and show the same verified record. Before starting Pi, the operator
checks the source, work and revision, reader, and allowed next step. Bind the
file for that session; do not accept a file from chat or reuse a stale binding.
The command validates the record shape; it does not verify those facts for you.

From the pinned Kit checkout, set `RECORD` to the absolute path of that file
and start Pi with this extension. Other explicit Bot and skill options may
still be used.

```sh
pi -e "$PWD/kit/instruction-response/pi-reader-status.ts" --harness-status-record "$RECORD"
```

Enter `/harness-reader-status` without arguments. It reads the bound record
and shows only the renderer's text, without a model turn. A missing or
invalid binding shows an error rather than a status claim. Pi RPC clients
must confirm the command is registered before invoking it and display the
notification's message as plain text. No default installation, automatic
interception of chat, or equivalent adapter for other hosts is provided.
Use the CLI above for non-UI callers.

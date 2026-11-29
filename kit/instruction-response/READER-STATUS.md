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

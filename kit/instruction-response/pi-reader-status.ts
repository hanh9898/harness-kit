import type { ExtensionAPI } from "@mariozechner/pi-coding-agent";
import { createHash } from "node:crypto";
import { isAbsolute } from "node:path";
import { fileURLToPath } from "node:url";

const renderer = fileURLToPath(new URL("../scripts/render-reader-status", import.meta.url));

export default function (pi: ExtensionAPI) {
  pi.registerFlag("harness-status-record", {
    description: "Absolute path to the caller-verified status record",
    type: "string",
  });

  pi.registerFlag("harness-status-prompt-sha256", {
    description: "SHA-256 of the exact UTF-8 Pi prompt authorized for this record",
    type: "string",
  });

  let consumed = false;
  pi.on("input", async (event, ctx) => {
    const record = pi.getFlag("harness-status-record");
    const digest = pi.getFlag("harness-status-prompt-sha256");
    if (record === undefined && digest === undefined) return;

    const firstInput = !consumed;
    consumed = true;
    if (firstInput && event.source === "rpc" && ctx.hasUI && ctx.isIdle()
      && ctx.sessionManager.getSessionFile() === undefined && !event.images?.length
      && typeof record === "string" && isAbsolute(record)
      && typeof digest === "string" && createHash("sha256").update(event.text).digest("hex") === digest) {
      const result = await pi.exec("python3", ["-IB", renderer, record], { timeout: 5000 }).catch(() => null);
      if (result?.code === 0 && !result.killed && result.stdout) {
        pi.sendMessage({ customType: "harness-reader-status", content: result.stdout, display: true });
        return { action: "handled" };
      }
    }

    const locale = process.env.LC_ALL || process.env.LC_MESSAGES || process.env.LANG || "";
    ctx.ui.notify(/^vi(?:[_.@-]|$)/i.test(locale)
      ? "Không thể hiển thị tình trạng đã xác nhận."
      : "The verified status reply is unavailable.", "error");
    return { action: "handled" };
  });
}

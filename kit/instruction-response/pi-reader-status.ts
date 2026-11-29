import type { ExtensionAPI } from "@mariozechner/pi-coding-agent";
import { isAbsolute } from "node:path";
import { fileURLToPath } from "node:url";

const renderer = fileURLToPath(new URL("../scripts/render-reader-status", import.meta.url));

export default function (pi: ExtensionAPI) {
  pi.registerFlag("harness-status-record", {
    description: "Absolute path to the operator-verified status record for this session",
    type: "string",
  });

  pi.registerCommand("harness-reader-status", {
    description: "Show the verified status reply without generating a new one",
    async handler(args, ctx) {
      const record = pi.getFlag("harness-status-record");
      const locale = process.env.LC_ALL || process.env.LC_MESSAGES || process.env.LANG || "";
      const unavailable = /^vi(?:[_.@-]|$)/i.test(locale)
        ? "Không thể hiển thị tình trạng đã xác nhận."
        : "The verified status reply is unavailable.";
      if (!ctx.hasUI) return;
      if (args.trim() || typeof record !== "string" || !isAbsolute(record)) {
        ctx.ui.notify(unavailable, "error");
        return;
      }
      const result = await pi.exec("python3", ["-IB", renderer, record], { timeout: 5000 }).catch(() => null);
      if (result?.code === 0 && !result.killed && result.stdout) {
        ctx.ui.notify(result.stdout, "info");
        return;
      }
      ctx.ui.notify(unavailable, "error");
    },
  });
}

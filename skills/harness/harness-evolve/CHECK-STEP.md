# Assess the requested result

Use the criteria selected for this request. Inspect actual target effects, records, untouched scope and continuation. Run meaningful checks through the consuming interface and retain command, exit status and observed output with their conditions. Record a check as passing only after it ran successfully; not-run, failed and uncertain remain distinct.

For criterion-level conclusions, use [ASSESS.md](ASSESS.md). For operating facts and usage coverage, use [OBSERVE.md](OBSERVE.md). These results are independently useful through evolve; neither requires adoption or telemetry.

For a routine correction, check the intended change and relevant regressions. For quality, cost or elapsed-work improvement, compare a suitable baseline with the changed result under stated conditions. Current quality alone proves no improvement; unknown usage is not zero. For experiments, report the learning result and adoption boundary. Advice/assessment/retro concludes at the requested scope.

For tool/integration effects, use [tool operations](../../../kit/TOOL-OPERATIONS.md) to classify the exchange and reconcile the target before repair. Keep model-result judgments with their selected instruction/content checks.

## Receive an implementation result

If Implement returns an [in-session `Blocked` response](../harness-implement/WORK.md#execution-result),
hold dependent verification and route the failed check to the next-step owner.
Do not expect a v1 `result` for that effect.

Accept [`result`](../../../kit/STAGE-CONTRACTS.md#implement--setup-or-evolve-result)
v1 for the requested effect only. Match its assignment, target and
effect/request ID to the authorized inputs and check the live claim. Open the
receipt or history and evidence at the authoritative destination; compare the
reported revision with the readback for that effect. Stop dependent verification
on mismatched or unreadable references or a stale claim. Report any effect
actually observed; neither envelope validity nor an expected revision proves
a write. Legacy result references must pass the same live checks; an invalid
versioned result is not legacy.

- `Applied`: inspect the target, then check the actual acceptance criteria and
  protected scope before marking `Verified`. Keep activation and improvement
  separate from verification.
- `Denied`: retain the explicit refusal and its reason; do not mark verified.
- `Unknown`: retain the checkpoint and follow
  [destination reconciliation](UPDATE.md#reconcile-an-uncertain-effect), not a
  repair or replay. Retain any independent results.

Report each target's evidence, outcome and next step. Update the decision map
only after checking the criteria and confirming writeback authority. Closure
is a separate authorized operation.

## Review and failure

Use the applicable original review method and the actual selected standards. Include relevant project and kit criteria, source references, target scope and a fixed comparison point when needed. Agent guidance review uses current writing-for-agents; code uses its applicable code review method. Resolve conflicting standards before dependent consumption rather than assuming all product standards are irrelevant to harness files.

A failed check stays failed. Repair within the authorized scope and selected stop bounds, then rerun the affected check. When results remain inconclusive, report uncertainty and the smallest useful next evidence step. A user's waiver records their actual identity, reason and time but does not convert failure to passing. If a team/tool path was only checked structurally, retain the missing real-use check as an explicit gap.

## Evidence scope

For real-host evidence retain host/version, model/provider, kit and selected method revisions, configuration, effective grants, request, loading/invocation trace, effects and outcome. Distinguish installed, registered, eligible, loaded, applied and improved. A method name in the final answer or a file on disk establishes neither loading nor execution.

Automatic selection, explicit invocation, fresh-session continuation and other hosts are separate claims. Mark unavailable or untested routes precisely. A material host/provider/resource/grant change requires focused reassessment before reasserting the affected claim. Instruction-following observations establish no native enforcement guarantee.

**Done:** the requested result has attributable evidence and limits, unrelated scope remains intact, and actual state and the next action are captured under [UPDATE.md](UPDATE.md).

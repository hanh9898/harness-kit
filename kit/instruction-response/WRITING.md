# Writing scope

Apply this recommendation with current original writing-for-agents, not as its
replacement. The [accepted STE recovery](https://github.com/hanh9898/harness-kit/issues/13#issuecomment-6815333220)
records strict English agent instructions and inter-agent handoffs, flavored
human documentation, and structural habits for Vietnamese conversation.
It reports curated historical records, not a complete provider transcript.
[Spec 15, decision 37](https://github.com/hanh9898/harness-kit/issues/15) retains
that meaning. The habits below are the kit's inferred operational guidance;
they are not an ASD dictionary, a source-linter dependency or formal certification.

## English instructions and agent handoffs: strict

- Name the actor and action. Use direct verbs and one action per instruction.
- Put a condition next to the action it controls. Make order and prerequisites
  explicit when one action depends on another.
- Use one stable term for each concept. Define necessary technical terms from
  the consumer's own vocabulary; preserve identifiers and literal output keys.
- State inputs, allowed effects and observable completion. Replace vague success
  claims with criteria that another consumer can check.
- Keep warnings beside the affected action. State the safe next action when an
  input, authority, method or evidence is missing.

Check for ambiguous actors, hidden prerequisites, conflicting terms and steps
whose completion cannot be determined. Short wording must retain necessary
authority, uncertainty and source context. Strict structure is a writing choice,
not an execution or permissions mechanism.

## Human-facing documentation: flavored

Keep clear terms, explicit conditions and useful structure. Use connected prose,
examples and varied sentences to explain reasons and trade-offs for the reader.
Do not turn a human explanation into a forced sequence of commands. Preserve
the selected audience, tone, content, source and language requirements.

## Words people see

Apply [Nielsen's match between the system and the real world](https://www.nngroup.com/articles/match-system-real-world/):
use the reader's language and the words they use for their work. In replies and
drafts, name the real thing, then say what happened, what is still uncertain
or blocked, and who needs to do what next, as applicable.

| Internal value | What a person sees |
| --- | --- |
| `repo-only` | Only this repository |
| `AwaitSpecApproval`, approval missing | The draft is ready for the spec owner to review. We won't draft tickets until they approve it. |
| `AwaitSpecApproval`, approval unverifiable | I couldn't confirm approval for this version. I'll check the approval record before we draft tickets. |
| `Unknown` after a send | I couldn't confirm whether the ticket was created. I'll check the tracker before trying again. |

Keep status values, route names, keys and IDs in records, logs and handoffs
that need them. Show an authorized reference separately only when the reader
asks for it or needs it to identify a target, act or verify evidence; explain
its purpose. Keep an unconfirmed effect distinct from a confirmed non-event
and from a reader who does not need to act.

Use the same rule in generated titles, summaries, specs and tickets. For a
standalone Bot or skill that talks to people, include the
[reader instructions](READER-OUTPUT.md) verbatim in the effective prompt, not
as a link or summary. Use them even if the draft has its own reply format.

### Prepare standalone instructions

Draft the role's behavior from the requested scope. Start a reply-only role
by saying it writes the message from the supplied facts and the reader's
supplied next step. Writing a message is not sending it. Do not give that role
instructions to check a system, update, save, send, or escalate. For a
reusable role, separate standing requirements from sample requests. Draft
from the standing requirements alone; keep the sample requests for testing.
Leave unspecified triggers, schedules and deadlines out. For a skill, start
with native YAML frontmatter before the instruction body. Do not draft
or paraphrase the reader instructions; use the helper from the same pinned
checkout to insert them:

```text
python3 -IB kit/scripts/prepare-reader-instructions bot draft.md
python3 -IB kit/scripts/prepare-reader-instructions skill draft-SKILL.md
```

Use the complete Markdown on stdout as the standalone instructions. The helper
reads the draft without changing it; it does not install it or validate it for
the target host. If it reports an error, fix the draft before handing it over.
Without Python, append the exact reader instructions after the role body.

If reusable role authoring used concrete examples, pass
`--example-values example-values.txt` to the preparation helper. List only
values unique to the examples (like people or document titles), one per
UTF-8 line; leave out actual requirements. The helper refuses to output a
draft that repeats a listed name or phrase, even with different casing or
Unicode composition. It does not rewrite the draft, detect paraphrases, or
validate later replies and documents. If the check cannot run, do not treat
the draft as having passed it.

Read back the effective instructions, not the authoring notes. Try a normal
result and a blocked or uncertain result in fresh sessions on the intended
host. Check that neither repeats raw source fields or claims unsupported
effects (including saying an unconfirmed action did not happen). Check that
each reply gives one consistent next step and the machine handoff still
carries its exact values. If a reply fails, revise the instructions and repeat.

### Render replies backed by a record

When a Bot or skill answers from verified status data, use the
[reader status renderer](READER-STATUS.md). The caller supplies the record and
presents the rendered reply without waiting for the generated role. Keep
confirmed actions, unconfirmed outcomes and the reader's next step separate.
The generated role does not reconstruct the record from a chat message.

## Vietnamese conversation and consumer language

Use structural habits: clear sections, one point at a time, explicit conditions,
consistent Vietnamese terms, attribution and honest unknowns. Do not import
English vocabulary restrictions or translate the consumer's output to English
because the instructions are English. An English agent handoff can require a
Vietnamese deliverable. Check the instructions and that deliverable against
their own selected language/content criteria.

**Done:** select scope per artifact and inspect actual examples/results. Keep
exceptions explicit where a consumer criterion requires a different form;
resolve a real authority conflict under [the design procedure](DESIGN.md).

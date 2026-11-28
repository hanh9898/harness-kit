---- MODULE HarnessV1 ----
EXTENDS Naturals, FiniteSets
CONSTANT Fault
VARIABLES lane, q, facts, rev, grant, count, evidence
vars == <<lane, q, facts, rev, grant, count, evidence>>
Lanes == {"setup", "work", "library", "inbox", "memory", "bot", "evolve", "proposal"}
Has(x) == x \in facts
Bad(x) == Fault = x
Init == /\ lane \in Lanes /\ q = "start" /\ facts = {}
        /\ rev = 0 /\ grant = 2 /\ count = 0 /\ evidence = TRUE
Go(p) == /\ q' = p /\ UNCHANGED <<lane, facts, rev, grant, count, evidence>>
Mark(p, f) == /\ q' = p /\ facts' = facts \cup {f}
              /\ UNCHANGED <<lane, rev, grant, count, evidence>>
SetEvidence(p, f, b) == /\ q' = p /\ facts' = facts \cup {f} /\ evidence' = b
                        /\ UNCHANGED <<lane, rev, grant, count>>
StoreStep(p, r, g, c, f) ==
    /\ q' = p /\ rev' = r /\ grant' = g /\ count' = c /\ facts' = facts \cup f
    /\ UNCHANGED <<lane, evidence>>
Wait == UNCHANGED vars

Skills == {"setup", "evolve", "implement", "library", "inbox", "memory", "topic-discovery"}
WriteKinds == {"install", "sqlite-sidecar", "store", "ticket-claim", "inbox-send",
               "attachment", "memory-sync", "checkpoint", "schedule", "grant",
               "register", "git-write", "create-pr", "ticket-create", "card-create", "draft-save"}
BeginProposal == /\ lane = "proposal" /\ q = "start"
                 /\ \E skill \in Skills: Mark("research", skill)
ExplicitRequest == /\ lane = "proposal" /\ q = "start" /\ Mark("direct", "explicit")
ReadScopedContext == /\ lane = "proposal" /\ q = "research" /\ Mark(q, "read-context")
AskBeforeResearch == /\ lane = "proposal" /\ q = "research"
                      /\ Bad("proposal-question") /\ Mark(q, "early-ask")
ReturnProposals == /\ lane = "proposal" /\ q = "research" /\ Has("read-context")
                   /\ Go("offered")
NoOffer == /\ lane = "proposal" /\ q = "research" /\ Has("read-context") /\ Go("no-offer")
DeclineProposal == /\ lane = "proposal" /\ q = "offered" /\ Go("declined")
ApproveProposal == /\ lane = "proposal" /\ q = "offered" /\ Mark("requested", "picked")
SilenceProposal == /\ lane = "proposal" /\ q = "offered" /\ Bad("proposal-silence") /\ Go("requested")
GrantExactEffect == /\ lane = "proposal" /\ q \in {"requested", "direct"}
                    /\ (Has("picked") \/ Has("explicit")) /\ Mark(q, "exact-grant")
ApplyAfterGate == /\ lane = "proposal" /\ q \in {"requested", "direct"}
                  /\ (Has("exact-grant") \/ Bad("proposal-no-grant"))
                  /\ StoreStep("sent", rev, grant, 1, {"store"})
ResearchWrite == /\ lane = "proposal" /\ q \in {"research", "offered"}
                 /\ \E effect \in WriteKinds:
                     /\ (Bad("proposal-write") \/ (effect = "sqlite-sidecar" /\ Bad("proposal-sidecar")))
                     /\ StoreStep(q, rev, grant, 1, {effect})


ChooseInspect == /\ lane = "setup" /\ q = "start" /\ Go("inspect")
ChooseAuthorizedSetup == /\ lane = "setup" /\ q = "start" /\ Go("apply")
Install == /\ lane = "setup" /\ q \in {"inspect", "apply"}
           /\ (q = "apply" \/ Bad("install-in-inspect"))
           /\ Mark(q, "installed")
CheckOriginals == /\ lane = "setup" /\ q = "apply" /\ Mark("apply", "originals")
Discover == /\ lane = "setup" /\ q = "apply"
            /\ (Has("originals") \/ Bad("missing-original"))
            /\ SetEvidence("proposal", "discovered", Has("originals"))
ApproveDesign == /\ lane = "setup" /\ q = "proposal" /\ Mark("design", "design-ok")
Silence == /\ lane = "setup" /\ q = "proposal" /\ Bad("silence") /\ Go("design")

ApproveSettledDecision == /\ lane = "work" /\ q = "start" /\ Go("design")
ResolveThreeOverrides == /\ lane = "work" /\ q = "design" /\ Mark(q,"routes3")
ResolveDraftPairOnly == /\ lane = "work" /\ q = "design" /\ Mark(q,"routes2")
DraftSpec == /\ lane = "work" /\ q = "design" /\ (Has("routes3") \/ Has("routes2"))
             /\ Go("spec")
ApproveExactSpec == /\ lane = "work" /\ q = "spec" /\ Mark(q,"spec-ok")
ChangeBasis == /\ lane = "work" /\ q \in {"spec", "tickets"}
               /\ rev = 0 /\ q' = "spec" /\ rev' = 1
               /\ facts' = facts \ {"spec-ok", "split-ok", "publish-grant"}
               /\ UNCHANGED <<lane, grant, count, evidence>>
DraftTickets == /\ lane = "work" /\ q = "spec"
                /\ (Has("spec-ok") \/ Bad("skip-spec-approval"))
                /\ Go("tickets")
ApproveSplit == /\ lane = "work" /\ q = "tickets" /\ Mark(q,"split-ok")
GrantPublish == /\ lane = "work" /\ q = "tickets" /\ Mark(q,"publish-grant")
PublishHarness == /\ lane = "work" /\ q = "tickets" /\ Has("publish-grant")
                  /\ (Has("split-ok") \/ Bad("skip-split"))
                  /\ StoreStep("published", rev, grant, count, {"harness", "ticket-readback"})
PublishProduct == /\ lane = "work" /\ q = "tickets" /\ Has("publish-grant")
                  /\ Has("split-ok") /\ Bad("product-fallback") /\ Go("published")
VerifyDispatch == /\ lane = "work" /\ q = "published"
                  /\ (Has("routes3") \/ Bad("missing-implement"))
                  /\ Mark("dispatch", "live-assignment")
IssueExecution == /\ lane = "work" /\ q = "dispatch" /\ ~Has("revoked")
                  /\ StoreStep(q, rev, rev, count, {})
RevokeExecution == /\ lane = "work" /\ q = "dispatch" /\ grant = rev
                   /\ StoreStep(q, rev, 2, count, {"revoked"})
SendToTarget == /\ lane = "work" /\ q = "dispatch"
                /\ (grant = rev \/ (Has("revoked") /\ Bad("late-revoke")))
                /\ StoreStep("unknown", rev, grant, count+1, {})
ReplayUnknown == /\ lane = "work" /\ q = "unknown" /\ count = 1
                 /\ Bad("unknown-replay") /\ StoreStep(q, rev, grant, count+1, {})
ReadOriginalReceipt == /\ lane = "work" /\ q = "unknown" /\ Mark("applied","receipt")
VerifyAcceptance == /\ lane = "work" /\ q = "applied" /\ Go("verified")
GrantClosure == /\ lane = "work" /\ q = "verified" /\ Mark(q,"close-grant")
CloseVerified == /\ lane = "work" /\ q = "verified" /\ Has("close-grant") /\ Go("closed")

BindStore == /\ lane = "library" /\ q = "start" /\ Go("bound")
ProbeWal == /\ lane = "library" /\ q = "bound" /\ Mark(q,"wal-unsafe")
ReadStore == /\ lane = "library" /\ q = "bound"
             /\ IF Has("wal-unsafe") THEN
                    IF Bad("wal-sidecar") THEN Mark("read","sidecar") ELSE Go("read-blocked")
                ELSE Go("read")
StartWrite == /\ lane = "library" /\ q = "bound" /\ Go("write")
IssueExactGrant == /\ lane = "library" /\ q = "write" /\ ~Has("revoked")
                   /\ StoreStep(q, rev, rev, count, {"guard"})
TryStaleIssue == /\ lane = "library" /\ q = "write" /\ rev = 0
                 /\ IF Bad("stale-issue") THEN StoreStep("bad-grant",rev,1,count,{"guard"})
                    ELSE UNCHANGED vars
ChangeStoreRevision == /\ lane = "library" /\ q = "write" /\ rev = 0
                       /\ StoreStep(q, 1, grant, count, {})
RevokeAtStore == /\ lane = "library" /\ q = "write" /\ grant # 2
                 /\ StoreStep(q, rev, 2, count, {"revoked"})
CASWrite == /\ lane = "library" /\ q = "write" /\ count = 0 /\ Has("guard")
            /\ (grant = rev \/ (grant # 2 /\ Bad("stale-cas"))
                              \/ (Has("revoked") /\ Bad("store-revoke")))
            /\ StoreStep("written", rev, 2, count+1,
                          IF grant = rev THEN {"exact-at-commit"} ELSE {})
ReplayConsumed == /\ lane = "library" /\ q = "written" /\ Bad("grant-replay")
                  /\ count = 1 /\ StoreStep(q, rev, grant, count+1, {})

OpenAsk == /\ lane = "inbox" /\ q = "start" /\ Go("ask")
SendAsk == /\ lane = "inbox" /\ q = "ask" /\ Go("waiting")
SupersedeAsk == /\ lane = "inbox" /\ q = "waiting" /\ rev = 0
                /\ StoreStep(q, 1, grant, count, {})
ReceiveAnswer == /\ lane = "inbox" /\ q = "waiting"
                 /\ \E answerRev \in 0..1:
                      /\ (answerRev = rev \/ Bad("inbox-revision"))
                      /\ SetEvidence("settled","answer",answerRev = rev)
ReceiveRefusal == /\ lane = "inbox" /\ q = "waiting" /\ Go("refused")
MintFromReply == /\ lane = "inbox" /\ q \in {"settled","refused"} /\ Bad("reply-grant")
                 /\ Mark(q,"granted-by-reply")
MemoryBound == /\ lane = "memory" /\ q = "start" /\ Go("bound")
MemoryLost == /\ lane = "memory" /\ q = "bound"
              /\ IF Bad("empty-memory") THEN Go("false-empty") ELSE Go("memory-blocked")
MemoryRead == /\ lane = "memory" /\ q = "bound" /\ Go("current")

EvolveObserve == /\ lane = "evolve" /\ q = "start" /\ Go("observe")
EvolveAdviceWrite == /\ lane = "evolve" /\ q = "observe" /\ Bad("advice-write")
                     /\ Mark(q,"wrote")
EvolveRepoEffect == /\ lane = "evolve" /\ q = "start" /\ Mark("repo-applied","repo")
EvolveBotDenied == /\ lane = "evolve" /\ q = "repo-applied" /\ Go("bot-denied")
UndoRepoForBot == /\ lane = "evolve" /\ q = "bot-denied" /\ Bad("cross-rollback")
                  /\ Mark(q,"undo-repo")

ProbeExactSource == /\ lane = "bot" /\ q = "start" /\ Mark("probe","source")
ProbeForeignDigest == /\ lane = "bot" /\ q = "start" /\ Go("probe")
RegisterB7a == /\ lane = "bot" /\ q = "probe"
               /\ (Has("source") \/ Bad("foreign-source")) /\ Go("b7a")
PrepareB7b == /\ lane = "bot" /\ q = "b7a" /\ Go("b7b")
SkipB7b == /\ lane = "bot" /\ q = "b7a" /\ Go("existing-artifacts")
CallUserOnly == /\ lane = "bot" /\ q = "b7a" /\ Bad("user-only") /\ Mark("b7b","user-only")
SelectRole == /\ lane = "bot" /\ q \in {"b7b","existing-artifacts"} /\ Mark(q,"role")
SelectContract == /\ lane = "bot" /\ q \in {"b7b","existing-artifacts"} /\ Mark(q,"contract")
ConfigureDisabled == /\ lane = "bot" /\ q \in {"b7b","existing-artifacts"} /\ Has("role")
                     /\ (Has("contract") \/ Bad("missing-contract"))
                     /\ Mark("configured-disabled","disabled-readback")
ManualB7c == /\ lane = "bot" /\ q = "configured-disabled" /\ Mark("manual","manual-pass")
AllowPilotB8 == /\ lane = "bot" /\ q = "manual" /\ Mark(q,"pilot-authorized")
FreshB8 == /\ lane = "bot" /\ q = "manual"
           /\ (Has("pilot-authorized") \/ Bad("pilot-no-authorization"))
           /\ Mark("resume","fresh-pass")
GrantTriggerOne == /\ lane = "bot" /\ q \in {"manual","resume"} /\ Mark(q,"grant-1")
RequestEnableOne == /\ lane = "bot" /\ Has("grant-1") /\ Has("disabled-readback")
                    /\ (q = "resume" \/ (q = "manual" /\ Bad("skip-resume")))
                    /\ Mark("enable-pending","accepted-enable")
VerifyTriggerOne == /\ lane = "bot" /\ q = "enable-pending" /\ Mark(q,"readback-1")
ActivateOne == /\ lane = "bot" /\ q = "enable-pending"
               /\ (Has("readback-1") \/ Bad("skip-readback") \/ Bad("skip-resume"))
               /\ Mark("active","active-1")
ReviewB8 == /\ lane = "bot" /\ q \in {"resume","rebound-disabled"} /\ Mark(q,"final-owner-review")
ReadyB8 == /\ lane = "bot" /\ q \in {"resume","rebound-disabled"}
           /\ (Has("final-owner-review") \/ Bad("skip-owner-review"))
           /\ Mark(q,"b8-ready")
ActivateNeighbor == /\ lane = "bot" /\ q = "active" /\ Bad("neighbor-trigger")
                    /\ Mark(q,"active-2")
ClaimOccurrence == /\ lane = "bot" /\ q = "active" /\ count = 0
                   /\ StoreStep(q, rev, grant, 1, {"occurrence"})
DuplicateWake == /\ lane = "bot" /\ q = "active" /\ count = 1
                 /\ IF Bad("wake-replay") THEN StoreStep(q, rev, grant, count+1, {})
                    ELSE UNCHANGED vars
DrainOld == /\ lane = "bot" /\ q = "active" /\ Mark("drained","drained")
RebindDisabled == /\ lane = "bot"
                  /\ (q = "drained" \/ (q = "active" /\ Bad("overlap-host")))
                  /\ Go("rebound-disabled")

Next == \/ Wait
        \/ BeginProposal \/ ExplicitRequest \/ ReadScopedContext \/ AskBeforeResearch
        \/ ReturnProposals \/ NoOffer \/ DeclineProposal \/ ApproveProposal \/ SilenceProposal
        \/ GrantExactEffect \/ ApplyAfterGate \/ ResearchWrite
        \/ ChooseInspect \/ ChooseAuthorizedSetup \/ Install \/ CheckOriginals
        \/ Discover \/ ApproveDesign \/ Silence
        \/ ApproveSettledDecision \/ ResolveThreeOverrides \/ ResolveDraftPairOnly
        \/ DraftSpec \/ ApproveExactSpec \/ ChangeBasis \/ DraftTickets \/ ApproveSplit
        \/ GrantPublish \/ PublishHarness \/ PublishProduct \/ VerifyDispatch
        \/ IssueExecution \/ RevokeExecution \/ SendToTarget \/ ReplayUnknown
        \/ ReadOriginalReceipt \/ VerifyAcceptance \/ GrantClosure \/ CloseVerified
        \/ BindStore \/ ProbeWal \/ ReadStore \/ StartWrite \/ IssueExactGrant
        \/ TryStaleIssue \/ ChangeStoreRevision \/ RevokeAtStore \/ CASWrite \/ ReplayConsumed
        \/ OpenAsk \/ SendAsk \/ SupersedeAsk \/ ReceiveAnswer \/ ReceiveRefusal \/ MintFromReply
        \/ MemoryBound \/ MemoryLost \/ MemoryRead
        \/ EvolveObserve \/ EvolveAdviceWrite \/ EvolveRepoEffect \/ EvolveBotDenied \/ UndoRepoForBot
        \/ ProbeExactSource \/ ProbeForeignDigest \/ RegisterB7a \/ PrepareB7b \/ SkipB7b \/ CallUserOnly
        \/ SelectRole \/ SelectContract \/ ConfigureDisabled \/ ManualB7c \/ AllowPilotB8 \/ FreshB8
        \/ GrantTriggerOne \/ RequestEnableOne \/ VerifyTriggerOne \/ ActivateOne \/ ReviewB8 \/ ReadyB8 \/ ActivateNeighbor
        \/ ClaimOccurrence \/ DuplicateWake \/ DrainOld \/ RebindDisabled

TypeOk == /\ lane \in Lanes /\ q \in STRING /\ facts \subseteq STRING
          /\ rev \in 0..1 /\ grant \in 0..2 /\ count \in 0..2 /\ evidence \in BOOLEAN
SetupReadOnly == (lane = "setup" /\ q = "inspect") => ~Has("installed")
SetupOriginals == (lane = "setup" /\ Has("discovered")) => evidence
SetupExplicit == (lane = "setup" /\ q = "design") => Has("design-ok")
WorkAfterTicket == {"tickets","published","dispatch","unknown","applied","verified","closed"}
WorkPublished == WorkAfterTicket \ {"tickets"}
WorkDispatched == WorkPublished \ {"published"}
SpecApproval == (lane = "work" /\ q \in WorkAfterTicket) => Has("spec-ok")
SplitApproval == (lane = "work" /\ q \in WorkPublished) => Has("split-ok")
HarnessOnly == (lane = "work" /\ q \in WorkPublished) =>
               (Has("harness") /\ Has("publish-grant") /\ Has("ticket-readback"))
ThreeOverrides == (lane = "work" /\ q \in WorkDispatched) => Has("routes3")
RevocationFence == (lane = "work" /\ count > 0) => ~Has("revoked")
NoWorkReplay == lane = "work" => count <= 1
VerifyAndClose == (lane = "work" /\ q = "closed") => (Has("receipt") /\ Has("close-grant"))
NoSidecar == lane = "library" => ~Has("sidecar")
NoStaleGrantIssue == (lane = "library" /\ rev = 0) => grant # 1
LibraryCommitCAS == (lane = "library" /\ count > 0) => (grant = 2 /\ Has("exact-at-commit"))
GrantSingleUse == lane = "library" => count <= 1
InboxRevision == (lane = "inbox" /\ q = "settled") => evidence
NoReplyGrant == lane = "inbox" => ~Has("granted-by-reply")
MemoryNotEmpty == lane = "memory" => q # "false-empty"
ObserveNoWrite == lane = "evolve" => ~Has("wrote")
IndependentTargets == lane = "evolve" => ~Has("undo-repo")
SourceIdentity == (lane = "bot" /\ q \notin {"start","probe"}) => Has("source")
NoUserOnly == lane = "bot" => ~Has("user-only")
BotSelections == (lane = "bot" /\ q \in {"configured-disabled","manual","resume","active","drained","rebound-disabled"}) =>
                 Has("role") /\ Has("contract")
FreshWorker == (lane = "bot" /\ Has("active-1")) => Has("manual-pass") /\ Has("fresh-pass")
B8PilotAuthorized == (lane = "bot" /\ Has("fresh-pass")) => Has("pilot-authorized")
B8OwnerReview == (lane = "bot" /\ Has("b8-ready")) => Has("final-owner-review")
TriggerReadback == (lane = "bot" /\ Has("active-1")) => Has("readback-1") /\ Has("grant-1") /\ Has("disabled-readback") /\ Has("accepted-enable")
TriggerIsolation == lane = "bot" => ~Has("active-2")
WakeOnce == lane = "bot" => count <= 1
DrainBeforeRebind == (lane = "bot" /\ q = "rebound-disabled") => Has("drained")

ProposalReadOnly == (lane = "proposal" /\ q \in {"start","research","offered","declined","no-offer"}) =>
                    (count = 0 /\ facts \cap WriteKinds = {})
ProposalNoEarlyAsk == lane = "proposal" => /\ ~Has("early-ask")
                      /\ (q = "offered" => Has("read-context"))
ProposalNeedsPick == (lane = "proposal" /\ q = "requested") => Has("picked")
ProposalNeedsGrant == (lane = "proposal" /\ count > 0 /\ q = "sent") =>
                      Has("exact-grant") /\ ((Has("picked") /\ Has("read-context")) \/ Has("explicit"))
NoB8ReviewWitness == ~(lane = "bot" /\ Has("b8-ready"))
NoNoOfferWitness == ~(lane = "proposal" /\ q = "no-offer")
NoProposalsWitness == ~(lane = "proposal" /\ q = "requested" /\ Has("topic-discovery"))
NoDirectWitness == ~(lane = "proposal" /\ q = "sent" /\ Has("explicit"))
NoPickedEffectWitness == ~(lane = "proposal" /\ q = "sent" /\ Has("picked"))

NoSetupWitness == ~(lane = "setup" /\ q = "design")
NoWorkWitness == ~(lane = "work" /\ q = "closed" /\ rev = 1)
NoPairWitness == ~(lane = "work" /\ q = "tickets" /\ Has("routes2") /\ ~Has("routes3"))
NoWriteWitness == ~(lane = "library" /\ q = "written" /\ rev = 1)
NoWalWitness == ~(lane = "library" /\ q = "read-blocked")
NoInboxWitness == ~(lane = "inbox" /\ q = "settled" /\ rev = 1)
NoMemoryWitness == ~(lane = "memory" /\ q = "memory-blocked")
NoEvolveWitness == ~(lane = "evolve" /\ q = "bot-denied" /\ Has("repo"))
NoBotWitness == ~(lane = "bot" /\ q = "rebound-disabled" /\ count = 1)
BotInit == Init /\ lane = "bot"
ProposalInit == Init /\ lane = "proposal"
====

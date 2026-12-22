# Engine contracts

File history keeps Git's rename-following traversal and retains merge rows.
Combined merge output can omit a path change, so an empty change body never
means an empty file. Returned merge rows resolve their paths through immutable
Git tree comparisons anchored by the query tip and nearby explicit history
records, then validate literal tree entries. Ordinary rename records retain
their original paths. Missing objects or ambiguous rename inference produce an
unavailable-history error; they never turn a guessed name into a deletion.
These metadata queries run only for the returned page, remain cancellable, and
do not read historical file bodies or replay the skipped merge prefix.
The response includes its resolved immutable `revision`; subsequent page
requests retain that revision until the user explicitly refreshes history.
Returned commits use their real object parent headers, including missing-parent
boundary metadata, so a shallow commit cannot become a fictitious root commit.

`BackgroundGitClient` runs this same engine in an owned Dart isolate for direct
Flutter hosts. It transfers typed domain requests and bounded results inside the
process. It is separate from BusyFiles daemon IPC. Authorization and prompt
callbacks run on the host isolate for the originating request and exact repository,
including nested submodule grants. No application closure or state container is
sent to the worker. Cancellation reaches its real Git processes; closing the
attachment retires passive reads and watches while an authorized mutation finishes
and reconciles. A lost worker makes a pending mutation uncertain, never retryable
by assumption. Call `close()` when the owning attachment retires.

Hosts supply a repository-scoped authorization decision and prompt handler.
Passive inspection disables fsmonitor/external diff/textconv and refuses
configured executable clean/process filters even when a mutation grant exists.
An explicitly requested `GitReadPolicy.authorized` inspection additionally
requires the host's execution grant. Ownership
checks remain enabled. Authorized operations honor Git hooks, filters, signing,
credential helpers and SSH configuration. Prompt replies use private,
operation-bound sockets and are excluded from diagnostics.
The prompt bridge uses a private directory with restricted permissions and
cleans it up on close or setup failure. On Linux it uses a short private `/tmp`
path when the configured temporary directory exceeds the Unix socket limit.
It first creates a private directory in the configured root, so an unusable
root fails consistently even when its path is long. Only that newly created,
empty directory is removed before using the short socket path. Existing
temporary data is never removed to make the fallback work.

Mutation requests bind reviewed HEAD/index/content identities. Index review
tokens also bind the current symbolic HEAD target, so an external switch or
rename to a branch at the same commit invalidates the old review. Granular staging
uses an ephemeral alternate index while holding the actual Git index lock, then
atomically installs that index. It never rewrites working files to stage them.
Stash actions that replace working files also require the reviewed snapshot's
working token, so an external edit invalidates a previously reviewed request.
Repository/common-directory advisory locks coordinate BusyStack processes. Git's
locks and sequencer remain authoritative for other clients. Open-worktree leases
protect worktrees used by BusyStack views. A cancelled process is reconciled.
cancellation is separate from aborting a continuing operation. Push leases retain
the exact remote tips reviewed, including across a background fetch.

Invalidation watches pin at most 256 directories reported by Git, including
tracked and untracked path parents and Git metadata directories. This avoids
recursive folder discovery and routine full-status polling in an idle view.
Thirty-second reconciliation covers missed events; incomplete coverage, directory
changes, or watch failures retain five-second reconciliation. Counts and mutation
preconditions always come from Git queries, independently of watch coverage.
Status retries an inconsistent read at most twice when another Git client
replaces the index during collection. This never retries a mutation or renews
its reviewed preconditions. If Git succeeds but state reconciliation remains
unavailable, the outcome is uncertain and requires inspection before another
operation.
Branch deletion checks its reviewed tip inside Git's locked reference
transaction with an operation-local native guard; it retains Git's own merged
and worktree-occupancy checks and configured hooks.
Commits recheck the reviewed HEAD target and tip inside that transaction too.
An authenticated, short-lived outcome record identifies the commit made by the
owning Git command, even when a post-commit hook creates another commit or
switches HEAD. Such subsequent changes require inspection before another action.
Worktree changes bind the reviewed checkout identity and status. Submodule
updates bind the checked-out gitlink, coordinate initialized child repositories
with their discovered superproject, and require separate execution grants for
those children. Recursion is explicit; an existing child operation prevents an
incompatible update.

Historical and working content is bounded to 4 MiB per read. Editable text is
strict UTF-8; binary, unavailable or oversized content keeps whole-file actions.
Single-file index and conflict-stage reads query only the literal requested path.
Whole-index parsing runs outside the caller isolate. Content hashing and binary
classification also run there for reads of 64 KiB or more, using the exact raw
bytes without a combined boxed byte list. Cancellation is checked before and
after that bounded CPU task; the worker owns no Git processes or file handles.
Text decoding preserves leading byte-order marks, line endings and the final
newline. Linux filenames retain a leading U+FEFF as part of their byte identity.
display labels escape that invisible character.
Display settings never change selected index bytes. Applications own dirty
document protection, notifications, localized copy and repository trust storage.

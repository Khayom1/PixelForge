# Create-only Phaser starter publication

PixelForge's `init` command and explicitly registered `create_phaser_game`
tool create an editable **five-file Phaser 3 starter**. They do not execute
its code, install packages, contact a model themselves, or verify a build.
The existing starter templates, project basename, successful file order,
and tool result are unchanged on a supported publication environment.

## Supported capability and explicit limitations

The reviewed create-only implementation uses Linux descriptor-relative
filesystem operations and the native `renameat2` no-replace flag. The
workspace and staged directory are pinned by no-follow directory
handles. The native operation refuses an already occupied destination,
including an empty directory, rather than replacing it. A plain POSIX
rename or a `destination exists` check followed by rename is **not** used
as a substitute for that capability.

A Linux platform or filesystem without the required native operation,
or a platform without the required guarded directory capabilities,
receives an explicit unsupported result. There is no weaker path-based
publication fallback. This review does not establish native Windows,
macOS, Android, or every Linux/filesystem compatibility. Broader platform
adoption requires separate platform-specific implementation/review and
actual tests; do not assume that earlier normal scaffold behavior remains
available on unsupported environments. Ordinary planning and the other
workspace tools are unchanged by this publication change.

## Publication and failure behavior

The implementation validates the existing fixed five template paths and
bounded UTF-8 contents before generating a private stage. It uses the
existing protected `.pixelforge-write-*` namespace, with a unique
`.pixelforge-write-scaffold-*` directory. This is not added to the model's
project listing or direct relative text-tool scope. The private stage uses
restrictive directory/file creation modes; the directory keeps its private
mode when successfully published.

All five files are created exclusively in that stage. Short native writes
are completed or refused; file sizes, identities, UTF-8 bytes, link counts,
and the expected small directory membership are checked before publishing.
No partial destination directory is intentionally populated while generation
is underway. After the no-replace operation, the selected root, published
name, and staged content observations are rechecked before reporting success.

A pre-existing destination is refused without replacing its files. If a
new destination appears during generation, the atomic destination-name
no-replace operation prevents overwriting it. If an observed root or stage
change is detected before publication, the operation refuses to publish.

A failed generation or interruption can leave the private stage for manual
inspection. The implementation deliberately performs no recursive rollback,
filename-based file removal, or automatic cleanup of mutable directory
names. This prevents a rollback from removing a directory that another
process has replaced or a user-owned sibling reached through a rebound
parent. A known prepublication failure means this operation did not publish
its starter; it does not mean that no other process has created a destination.

If publication was attempted but its outcome cannot be verified, the tool
reports an **uncertain** result. An already published project, moved directory,
replacement destination, or private stage may exist. A postpublication
error or interruption does not imply rollback. Interruptions propagate with
an outcome note; they do not trigger destructive cleanup. Inspect the local
destination and any private staging carefully before retrying. Do not delete
an unfamiliar directory merely because it has the staging prefix.

## Concurrency boundary

The native flag provides a destination-name no-replace guarantee for the
supported namespace operation. It is not an atomic comparison of the source
inode, a cross-file transaction, power-loss recovery, or isolation from
other processes running with the same user's privileges. A last-moment
source-name substitution cannot be ruled out by a separate filesystem
observation. The implementation checks source and destination identity and
content before and after publication; a detected mismatch is uncertain and
is not rolled back. This may leave names moved by a concurrent process or
the namespace operation, but no uncertain user-owned content is removed by
scaffold cleanup. Avoid concurrent modifications to a workspace during
starter creation.

The local regression uses synthetic directories and actual Linux no-replace
operations, including an occupied destination, target replacement, root
rebinding, interrupted generation, injected I/O failures, and postcommit
uncertainty. It also checks the exact five original starter file bytes. It
does not certify live provider behavior, operating-system sandboxing,
physical device performance, package installation, generated code execution,
or browser gameplay.

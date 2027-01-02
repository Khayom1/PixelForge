# Bounded local verification

The existing `pixelforge verify --workspace PROJECT` command and
`verify_project` model tool inspect static local project declarations. They
do not install packages, execute build scripts, run a game or contact a model
provider. An accepted static result is not a game, device, or security test.

Before reading the package manifest, verification now requires a completed
bounded enumeration: at most 2,000 regular file entries, 4,096 observed
entries (files, directories and other entry types), and 64 levels of child
directories below the chosen root. A `node_modules` directory is not entered,
including in a nested workspace. Linked entries are not followed. A count
past the file limit retains the existing failure; an exhausted enumeration
limit, an inaccessible directory, or an observed directory identity change
returns a failed `file_count` check with the fixed incomplete-enumeration
detail. Deeper manifest checks are not performed. The verifier cannot claim
success based on a silently omitted subtree.

The descriptor implementation anchors native traversal at the selected
root and observes directory identities. The portable implementation uses
local metadata rechecks. Neither is a transactionally consistent snapshot of
a concurrently modified project, and platform-specific filesystems are not
universally certified.

The dependency-lockfile check is still advisory. A nonempty, observed local
regular file with one link can satisfy it; an outside link, hardlink,
uninspectable or otherwise unsuitable candidate does not establish that a
local lockfile is present. One independently observed ordinary candidate can
satisfy the check even if another is unsuitable. No lockfile content is read
by the check, and no dependency version, package availability or
reproducible build is certified. Other existing static checks and JSON
output structure are unchanged. Localized summaries continue to show the
existing check categories and statuses; full JSON has the fixed diagnostic.

# Rehearse a managed service change

Start from the deployment root used by CI. If given an existing plan,
review the supplied evidence first. When asked for review only, leave
infrastructure, provider versions and state untouched.

## Identify the target and change

Record the commit, Terraform version, lockfile diff, backend, workspace,
provider alias and deployment account. Confirm the remote resource ID
against the intended environment through an authorized read-only lookup.
The workspace name alone cannot establish ownership.

```bash
terraform version
terraform workspace show
terraform providers
terraform state list
```

An empty or inaccessible state where a database already exists is a stop
condition. Check the root, credentials and backend before proposing any
import. Confirm that another stack, Blueprint or dashboard automation
does not already own the object. Keep state and unredacted output private.

For a provider upgrade, compare plans on the old and proposed lockfiles in
separate working directories with equivalent inputs. Review the provider's
migration notes, changed defaults and schema. Keep address moves separate
from unrelated upgrades. Never upgrade dependencies just to inspect a plan.

## Review an authorized plan

Planning may read live resources and execute provider or external data
source code. Review the configuration and use an approved environment.
For a new rehearsal, supply the same noninteractive variable sources as
CI. Prefer a complete plan with normal refresh. This Bash example assumes
local plan execution and jq. The private directory contains sensitive
artifacts and must be disposed of under the project's retention policy.

```bash
set -euo pipefail
umask 077
review=$(mktemp -d)
terraform validate
rc=0
terraform plan -input=false -detailed-exitcode -out="$review/plan" || rc=$?
case "$rc" in
  0) echo "No changes proposed" ;;
  2) echo "Changes require review" ;;
  *) echo "Planning failed" >&2; exit "$rc" ;;
esac
terraform show -json "$review/plan" | jq -e '
  if .errored or (.resource_changes | type) != "array"
  then error("Incomplete plan")
  else [.resource_changes[] | select(.mode == "managed")
        | {address, previous_address, actions: .change.actions,
           replace_paths: .change.replace_paths}]
  end'
```

Read the full plan privately, including drift, output changes and unknown
values. Even resource addresses can contain sensitive keys. This summary
is a triage view. It cannot approve a change. Remote execution may require
the workspace's native plan viewer instead.

| Evidence | Next step |
|---|---|
| Old address deleted and new address created | Check for a rename, changed module path or changed for_each key. Compare remote IDs. |
| Both create and delete on one address, in either order | Review replacement triggers, downtime and data recovery. Creating first still deletes the original. |
| In-place update | Check restart behavior, connection changes, secret rotation and dependent workers. |
| Existing service missing from state | Establish exclusive ownership and the provider's import identity before planning an import. |
| No changes | Confirm the account, refresh scope and that the intended object is actually tracked. |

## Rehearse a rename

If the remote object is unchanged and the address alone changed, review a
declarative move. This local example uses the built-in terraform_data
resource available in Terraform 1.4 and later. Substitute the actual
same-type addresses in a real configuration.

```hcl
moved {
  from = terraform_data.db
  to   = terraform_data.primary
}
```

Replan. Look for the previous address, preserved identity and zero
unexpected destroys or replacements. Review any remaining changes
independently. A move cannot make a provider-required replacement safe.

## Decide and recover

For each stateful change, identify the backup, tested recovery point,
reconciliation of writes during recovery and owner of the rollback.
Record the expected counts of creates, updates, deletes and moves.
Hold unresolved replacements for explicit review. Only apply with
authorization to the approved target using the reviewed plan. Replan
and seek fresh review after changes to code, inputs or state.

After an authorized rollout, compare the observed remote ID, test the web
and worker database paths, inspect health and reconcile a new plan.
If a partial rollout fails, record completed actions and inspect current
state before retrying. Reverting code cannot recover lost data.

References: [plan exit statuses](https://developer.hashicorp.com/terraform/cli/commands/plan),
[plan JSON](https://developer.hashicorp.com/terraform/internals/json-format),
[address moves](https://developer.hashicorp.com/terraform/language/modules/develop/refactoring).

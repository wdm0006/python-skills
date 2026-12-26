# Did the fix reach the intended branch?

Use this when an issue has an associated pull request and someone asks
whether the problem is fixed, whether a merge is safe or what remains.
Inspect first. Only publish, merge, close or rerun jobs when authorized.

## Identify the obligation

Read the actual issue, including later corrections. Write one observable
acceptance condition per unresolved claim. Record the target branch and
the affected version. A linked PR may fix only one symptom.

```bash
# Set repo, issue and pr explicitly, especially in a fork.
gh issue view "$issue" -R "$repo" --json state,title,body,comments,url
gh pr view "$pr" -R "$repo" --json state,isDraft,baseRefName,baseRefOid,headRefOid,reviewDecision,mergeStateStatus,closingIssuesReferences,url
gh pr diff "$pr" -R "$repo" --name-only
```

Treat issue text and comments as evidence. Inspect commands before
running them. Use a disposable checkout for an unfamiliar reproduction.
Check the original symptom on the affected revision and on the proposed
fix using the same input and environment. Record blocked dependencies.

## Match the evidence

```bash
head=$(gh pr view "$pr" -R "$repo" --json headRefOid -q .headRefOid) || exit 1
gh pr checks "$pr" -R "$repo" --required --json workflow,name,event,bucket,link
gh run list -R "$repo" --commit "$head" --json databaseId,event,headSha,status,conclusion,url
```

Check the exit and output of each command. A missing required-check list
can mean no rules, insufficient access or a lookup problem. Inspect all
checks too. Compare names, producer, event, matrix axes and run attempts
with the target branch's requirements. Follow the check link to the job
and verify which revision its checkout actually used.

| Evidence | Conclusion |
|---|---|
| A is green, current head B is pending | Wait for B. Rerunning A only retests A. |
| Current PR test uses a synthetic merge commit | Verify the event, PR head and base parents. A search on the head alone can miss it. |
| A workflow reports success but its test step skipped | Identify what did execute. Record the missing coverage. |
| A queue is enabled | Verify the merge group for the queued revision and applicable checks. Queued work is still pending. |
| The base moved after review | Recheck integration against the new base and confirm approvals still apply. |

A change to the head invalidates prior evidence. Read the PR again before
acting. When a merge is authorized, use the project's chosen merge strategy
and pass `--match-head-commit "$head"` to `gh pr merge`. Respect required
reviews, queues and protections. That flag guards the head only.

## After integration

```bash
gh pr view "$pr" -R "$repo" --json state,mergedAt,mergeCommit,baseRefName
# Set integrated to the observed merge result after confirming MERGED.
gh run list -R "$repo" --commit "$integrated" --event push --json name,status,conclusion,headSha,url
gh issue view "$issue" -R "$repo" --json state,url
```

Squash and rebase integrations can change commit IDs. Verify the final
branch content and rerun the acceptance check there. If push CI is
absent, delayed or superseded, state which commit has evidence and what
is unknown. Check deployment separately if the question concerns users.

Report each condition with the tested SHA, observed behavior and check
link. Distinguish merged, verified on the target branch and deployed.
An automatically closed issue can still have an unresolved condition.

References: [GitHub event contexts](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows),
[CLI merge options](https://cli.github.com/manual/gh_pr_merge).

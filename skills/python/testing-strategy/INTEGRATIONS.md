# Integration tests for external contracts

Start with the smallest real boundary that can falsify an assumption. Keep
unit tests deterministic and separate network access from local integration.

| Claim | Check | Failure control |
|---|---|---|
| A CLI passes the correct arguments | Run the installed entry point against a disposable directory. Capture exit status and both streams. | Supply invalid input and assert no output file is created. |
| A client speaks the right protocol | Point the real client at a loopback test server. Record method, path and serialized body. | Return a documented error or close the connection. Verify bounded retries. |
| A write is idempotent | Use the production database engine with an isolated schema and two connections. | Deliver the same operation concurrently and retry after a transaction rollback. |
| A provider accepts a request | Run a separate opt-in trial against a designated sandbox account. | Use the provider's supported rejection fixture. Never use production credentials. |

## Keep the assertions independent

Build expectations from a documented contract or a reviewed, redacted
observation. Avoid importing the implementation's serializer to generate the
expected body. Assert public return values and durable side effects. Use
explicit synchronization instead of sleeps. Verify cleanup after both
success and exceptions.

## Make skipped work visible

Register separate markers for local integration and provider trials. Run the
local suite in CI with declared services. Require opt-in and a scoped account
for provider trials. When an explicitly requested trial lacks a prerequisite,
report it as blocked. Record the client version, platform, number of executed
cases and any skipped coverage. Keep tokens, raw customer data and paid
requests out of default tests.

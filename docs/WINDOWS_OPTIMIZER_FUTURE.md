# Future Windows Optimizer Boundary

`RJW34/windowsoptimizerabso` should not be merged into this seed yet.

Before a public optimizer repo is safe, it needs:

- dry-run as the default behavior
- explicit `apply` commands
- rollback records and restore tests
- admin-required operations marked at the command and recommendation level
- mocked registry/service/filesystem tests
- warnings for changes that require reboot
- no ABSO/Citadel operational cockpit code

Until those gates exist, this repo should produce recommendations only.
The current public handoff is `sgpd-optimizer-recommendations/v1` from
`sgpd optimizer-contract`; it is review-only, carries `mutation_approval=false`,
and does not authorize an apply path.

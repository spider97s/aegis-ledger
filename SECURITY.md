# Security policy

## Scope

Aegis Ledger is a personal portfolio banking simulation. It is not a
production banking service. Use synthetic data and an isolated development
or test environment. The maintainer tracks the current development version;
no historical-version support window or response-time guarantee is promised.

## Reporting a vulnerability

Use GitHub's private vulnerability reporting feature in the repository's
Security tab when it is enabled. If private reporting is unavailable,
contact the maintainer through an established private channel and do not
publish technical details while disclosure is being coordinated.

Please include the affected commit, image digest or version; the affected
component; a concise description of the impact; and reproducible evidence
using only synthetic data. Redact credentials, tokens, personal information
and other confidential material. Do not send real financial data.

Testing should be limited to isolated systems you own or are authorized to
test. Do not access, alter, or disrupt third-party systems or user data.

The maintainer will assess reports as availability permits. Coordinated
disclosure is encouraged; there is no implied bounty or fixed service-level
agreement.

## Supply-chain security

The repository uses automated security checks, SBOMs, and signed build
artifacts. See the [README](README.md) and the
[Trivy policy](security/trivy-policy.json) for their documented scope.
A passing security gate or temporary vulnerability exception is not a
guarantee that an artifact is free of vulnerabilities or ready for production.

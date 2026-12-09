# How we work on Navacon repositories

This applies to every Navacon repo unless the repo's own `CONTRIBUTING.md` says otherwise.

## 1. Start from an issue

- Open an issue for anything that takes more than an hour: pick **Bug**, **Change request** or **Task**.
- Small fixes can skip the issue; say why in the pull request.

## 2. Work on a branch

- In a code repository, never commit straight to `main`: it only changes through a pull request. (A documents-only repository may say otherwise in its own README.)
- Branch name: `<your-first-name>/<short-topic>`, lowercase with dashes. Example: `yourname/invoice-upload-retry`. Dependabot makes its own `dependabot/...` branches.
- Keep branches short-lived: merge or close within about a week. Merged branches are deleted automatically.

## 3. Open a pull request

- **Title:** `<area>: <what changes for the user>`. Example: `finance: approvers see the vendor's past invoices`.
- Fill in the template. Link the issue with `Closes #<number>`.
- Add a label. Release notes are built from labels:
  `bug`, `enhancement`, `breaking`, `migration`, `infra`, `dependencies`, `documentation`, `skip-changelog`.
- Update the docs in the **same** pull request (README, module README, runbook, decision record).
- Pull requests are **squash-merged**: one commit on `main` per pull request, with the pull request title as its message.

## 4. Record decisions

A decision that is hard to reverse, costs money, touches security, or affects more than one module gets a short decision record (an ADR) in the repo's `docs/decisions/` folder, in the same pull request as the change. Never rewrite an accepted record: write a new one that replaces it.

## 5. Releases

Production releases are made from tags named `vYYYY.MM.DD.N` (for example `v2027.03.04.1`), created as a GitHub Release with generated notes. Only the people allowed to release can create these tags.

## 6. Never

- Commit passwords, keys, tokens, `.env` files, or real customer, invoice, receipt or personal data.
- Force-push to `main` or delete it.
- Connect an outside app or service to a Navacon repo without the organization owners agreeing.

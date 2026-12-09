# Repo starter files

GitHub does **not** inherit these files from the `.github` repo. Copy them into a new repo by hand:

| File here | Copy to, in the new repo | What it does |
|---|---|---|
| `CODEOWNERS` | `.github/CODEOWNERS` | Who is asked to review each part of the repo |
| `dependabot.yml` | `.github/dependabot.yml` | Weekly dependency update pull requests, grouped, with a 7-day wait on brand-new versions |
| `release.yml` | `.github/release.yml` | Sorts generated release notes into sections by label |
| `adr-template.md` | `docs/decisions/0000-template.md` | The template for decision records (ADRs) |

After copying, delete the parts that don't apply (for example, the Terraform block in `dependabot.yml` for a repo with no `infra/` folder).

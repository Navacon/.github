# .github: organization defaults for Navacon

**This repository is PUBLIC.** GitHub only reads organization defaults from a public `.github` repository, so anyone on the internet can read every file here.

**The rule:** nothing internal goes in this repo. That means no names, no email addresses, no project IDs, no URLs of internal systems, no deploy details, no data. If you would not print it on the company website, it does not belong here.

## What GitHub does with these files

| Path | What it does | Where it applies |
|---|---|---|
| `profile/README.md` | The text on the public page at github.com/Navacon | The organization page |
| `.github/pull_request_template.md` | Pre-fills the description of every new pull request | Every Navacon repo that has no template of its own |
| `.github/ISSUE_TEMPLATE/*.yml` | The forms you pick from when you open an issue | Every Navacon repo that has no issue templates of its own |
| `SECURITY.md` | How to report a security problem | Shown in every Navacon repo's Security tab |
| `CONTRIBUTING.md` | How we work: branches, pull requests, releases | Linked from every new issue and pull request |
| `workflow-templates/` | Starter GitHub Actions workflows, offered under **Actions › New workflow** | Any Navacon repo, on request |
| `repo-starter/` | Files to **copy** into a new repo by hand (GitHub does not inherit these) | Nowhere until copied |

**How overriding works:** a repo's own file always wins. If a repo has its own `.github/ISSUE_TEMPLATE/` with valid templates, none of the defaults here are used in that repo.

## Changing this repo

Changes go through a pull request like any other repo. Before merging, re-read the rule at the top: this repo is public.

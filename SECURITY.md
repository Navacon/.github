# Security policy

## Reporting a problem

If you think you have found a security problem in Navacon software, or a password, key or token in one of our repositories:

1. **Do not open an issue or pull request.** Issues can be read by everyone who has access to the repository.
2. Contact Navacon through [navaconinc.com](https://navaconinc.com) and ask for the software team. Say that it is a security report.
3. Include what you found, where, and how to reproduce it. Do not include the secret itself; tell us where it is.

We will confirm we received your report, and we will change (rotate) any exposed secret even if we think it was never used.

## For Navacon staff

- Never commit passwords, keys, tokens, `.env` files, or real invoices, receipts or personal data. Use the secret manager the project's README names.
- If you commit a secret by mistake, tell the software team at once. Deleting the commit is not enough: the secret is treated as leaked and must be rotated.

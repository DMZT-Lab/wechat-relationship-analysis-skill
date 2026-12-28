# Public-release audit

Before pushing to a public repository:

- Search filenames and file contents for personal names, WeChat IDs, paths, phone numbers, URLs with tokens, chat text, exports and images.
- Remove local caches, `.env` files, database files, generated reports and absolute paths.
- Run the synthetic tests and a clean checkout test.
- Confirm the README uses synthetic names only and states the media limitation.
- Review the final file list and Git diff manually.

Public examples must demonstrate structure and commands without any real account data.

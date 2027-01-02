# KivTech blog publishing automation

This workflow prepares one article at 08:00, 13:00 and 18:00 East Africa Time (UTC+3).
It opens a GitHub pull request for each article. It does **not** merge or publish a draft.
Merging an approved pull request updates the article page, blog listing, relevant category page and sitemap; Vercel can then deploy the merged changes.

## Required setup

1. In the GitHub repository, open **Settings → Secrets and variables → Actions → New repository secret**.
2. Add a secret named **OPENAI_API_KEY** containing an OpenAI API key. Never paste the key into source code, a pull request, or this chat.
3. Ensure GitHub Actions are enabled and the repository Actions setting permits the workflow's default token to create pull requests. If GitHub blocks PR creation from the default token, enable **Settings → Actions → General → Workflow permissions → Allow GitHub Actions to create and approve pull requests**.
4. The API is billed separately from a ChatGPT subscription. The default model is gpt-4.1-mini and can be changed in the workflow.

## Editorial safeguards

- One candidate article per scheduled run; failed or questionable candidates should be held for review.
- Duplicate title and slug checks are performed before a PR is opened.
- The PR includes the article, blog listing card, category listing and sitemap entry.
- The generated copy is an editorial draft, not verified reporting. A human must check current prices, eligibility, service rules, USSD instructions and other changeable facts before merging.
- Do not add low-value articles merely to hit three per day. Close or leave a weak PR unmerged.
- The article generator is restricted to KivTech's focused subject areas and avoids unsupported current offer claims.

## Manual run

Open **Actions → KivTech reviewed blog drafts → Run workflow**. Each successful run opens a review PR.

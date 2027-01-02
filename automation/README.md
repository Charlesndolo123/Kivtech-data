# KivTech editorial publishing workflow (no paid API)

This folder contains the focused topic queue for KivTech's blog. The queue is a planning aid; it does not generate or publish articles automatically.

## Publishing target

- Aim for up to three useful articles per day: 08:00, 13:00 and 18:00 East Africa Time (EAT).
- Quality takes priority over the daily target. If an article is not sufficiently useful, original and factually supportable, do not publish it.
- No OpenAI API key, paid AI API, or automated publication workflow is required.

## No-extra-API-cost process

1. Select the next unused topic in `topics.json`.
2. Ask ChatGPT to draft the article using the KivTech editorial standards below.
3. Review the draft for factual accuracy, originality, reader value, Kenyan context and AdSense suitability. Verify current offer details and time-sensitive claims before including them.
4. Prepare the article page using the existing blog site's layout and conventions. Add its card to the latest-articles listing and its URL to the sitemap.
5. Review the complete changes in a pull request. Merge only after approval; Vercel deployment follows the repository's existing deployment configuration.
6. Mark the topic as used or remove it from the queue to avoid duplication.

## Editorial standards

- Write original, genuinely useful, authoritative guides in clear Kenyan English.
- Explain processes directly. Avoid unnecessary attribution, copied wording, keyword stuffing and promotional filler.
- Do not invent prices, offer availability, validity, eligibility, USSD codes, network policies, statistics or technical specifications.
- Explain what readers should verify when a fact is time-sensitive or uncertain.
- Mention KivTech only when relevant. When explaining a KivTech purchase, describe its automated 24/7 dispensing subject to successful payment and offer availability. The official M-PESA Till number is **5797885**.
- Never ask readers to share an M-PESA PIN or OTP.
- Include accurate title and meta description, canonical URL, appropriate structured data where justified, useful internal links and a reading-time estimate.
- Do not show publication dates on article cards or article metadata. Use a subtle, small, italic grey image caption where an image needs a caption.
- Do not publish thin, repetitive or unverified content just to meet the daily target.

## Bingwa Sokoni coverage and accuracy

- Treat Bingwa Sokoni as a core editorial pillar alongside practical mobile-data guides. Cover customer understanding, prospective agents and day-to-day agent operations.
- Distinguish the Safaricom-controlled Bingwa Sokoni service from independent resellers, recruiters, software providers and third-party onboarding or support services.
- Verify eligibility, registration routes, USSD menu wording, till requirements, whitelisting, fees, commissions and payout arrangements against current authoritative information before publication. If a detail cannot be verified, say so plainly or leave it out.
- Never promise activation, guaranteed earnings, fixed commission rates or a fixed approval timeline. Never describe a third-party fee as a Safaricom fee without evidence, and never ask readers to share an M-PESA PIN or OTP.

## Important limitation

A scheduled GitHub Action cannot call this ChatGPT conversation for free. This repository therefore intentionally contains no scheduled AI generator and no API secret requirement. ChatGPT drafting happens interactively; GitHub is used to store, review and deploy approved website changes.

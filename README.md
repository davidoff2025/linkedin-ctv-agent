# linkedin-ctv-agent

Automated daily LinkedIn content agent for the CTV, Smart TV OS, FAST, AVOD,
retail media, programmatic CTV, OEM monetization, ACR data, and CTV monetization
market.

The agent is safe by default:

- `draft` mode only writes local files.
- `review` mode opens a local approval page before publishing.
- `auto` mode publishes only when `POST_MODE=auto`.

## What It Does

1. Loads a curated source registry from `app/config/sources.yaml`.
2. Loads topic taxonomy from `app/config/topics.yaml`.
3. Collects recent industry news from RSS first and Google News fallback second.
4. Deduplicates similar articles and syndicated announcements.
5. Filters low-value SEO/report/listicle content.
6. Scores candidates by source quality, relevance, strategic importance, recency,
   novelty, and executive interest.
7. Groups stories into themes and saves a daily intelligence brief.
8. Generates an executive LinkedIn post and image from the selected theme brief.

## Setup

```bash
cd linkedin-ctv-agent
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and add:

```bash
OPENAI_API_KEY=...
LINKEDIN_CLIENT_ID=...
LINKEDIN_CLIENT_SECRET=...
LINKEDIN_REDIRECT_URI=http://localhost:8080/linkedin/callback
POST_MODE=draft
```

Never commit `.env`. It is ignored by `.gitignore`.

## Run Once Manually

Draft mode, using real news and OpenAI:

```bash
POST_MODE=draft python main.py run-once
```

Dry test without OpenAI calls or LinkedIn posting:

```bash
MOCK_OPENAI=true POST_MODE=draft python main.py run-once
```

Outputs are saved in:

- `data/briefs/`
- `data/drafts/`
- `data/images/`
- `data/logs/`
- `data/ctv_agent.db`

## Verify Real OpenAI Generation

The agent only calls OpenAI when `OPENAI_API_KEY` is present and
`MOCK_OPENAI=false`.

Check your `.env`:

```bash
OPENAI_API_KEY=...
MOCK_OPENAI=false
```

Then run draft mode first:

```bash
POST_MODE=draft python main.py run-once
```

If the key is missing or `MOCK_OPENAI=true`, the agent uses local mock content for
workflow testing. Mock output is useful for testing collection, scoring, draft
storage, and review flow, but it is not intended for publishing quality.

The current OpenAI-backed generation paths are:

- LinkedIn post text: OpenAI Responses API.
- Post image: OpenAI Images API.

## Image Quality Guidance

LinkedIn images work best when they are simple and readable in-feed. Prefer:

- Wide landscape images over square images.
- Minimal text, with no small labels or fake numbers.
- Business/editorial illustration style instead of cluttered cartoon infographics.
- No real company logos, watermarks, or brand marks.
- One clear visual metaphor tied to the selected industry theme.

For executive CTV, retail media, and AdTech posts, strong image themes include:

- Smart TV screen connected to commerce signals.
- Measurement dashboard connected to premium video inventory.
- TV OS control layer connecting content, ads, data, and outcomes.
- Retail media signals flowing into CTV measurement.

## Content Intelligence Commands

Run the pipeline step by step:

```bash
python main.py collect
python main.py brief
python main.py generate
```

Or run everything in draft mode:

```bash
POST_MODE=draft python main.py run-once
```

Generated daily briefs are saved to:

```bash
data/briefs/YYYY-MM-DD-brief.md
data/briefs/YYYY-MM-DD-brief.json
```

The Markdown brief includes top candidates, scoring, quality decisions, selected
theme, source links, safe facts to cite, and claims to avoid.

## Source Configuration

Sources are configured in:

```bash
app/config/sources.yaml
```

Each source has:

- `name`
- `category`
- `homepage_url`
- `rss_url`
- `source_quality_score`
- `topic_tags`
- `priority`
- `notes`

To add a source, add a new YAML entry. Prefer RSS URLs when available. If no RSS
exists, leave `rss_url` empty and the collector will use Google News fallback.

Topic keywords are configured in:

```bash
app/config/topics.yaml
```

Edit this file to add or remove taxonomy terms for CTV platform strategy,
FAST/AVOD, AdTech monetization, retail media, and companies.

## Topic Scoring

Candidate stories are scored with:

```text
total_score =
  source_quality_score * 0.20
+ topic_relevance_score * 0.25
+ strategic_importance_score * 0.25
+ recency_score * 0.10
+ novelty_score * 0.10
+ executive_interest_score * 0.10
```

The selector groups related stories into themes instead of blindly picking the
highest single article. It prefers themes with multiple sources, strong original
sources, and clear strategic implications for CTV / OTT / AdTech executives.

## Run Daily

The built-in scheduler uses APScheduler and reads `TIMEZONE` and `DAILY_RUN_TIME`.

```bash
POST_MODE=draft DAILY_RUN_TIME=08:30 TIMEZONE=America/New_York python main.py run-daily
```

For cron-compatible execution, run the one-off command from cron:

```cron
30 8 * * * cd /path/to/linkedin-ctv-agent && /path/to/linkedin-ctv-agent/.venv/bin/python main.py run-once
```

## Review Mode

1. Configure your LinkedIn app redirect URL to match `LINKEDIN_REDIRECT_URI`.
2. Set `POST_MODE=review`.
3. Run:

```bash
python main.py run-once
```

The app prints a LinkedIn authorization URL and opens a local review page. The draft
is not published unless you press the approval button.

Reopen the latest local draft review page:

```bash
python main.py review
```

## LinkedIn Authorization

Authorize once before publishing:

```bash
python main.py linkedin-auth
```

This opens LinkedIn OAuth in your browser and saves the resulting token to:

```bash
data/linkedin_token.json
```

The token file is excluded from git and is written with local user-only file
permissions.

## Publish A Draft

Publish the latest generated draft explicitly:

```bash
python main.py publish --draft-id latest
```

Publish a specific draft id:

```bash
python main.py publish --draft-id 6
```

Publishing first uploads the generated image to LinkedIn, receives an image URN,
then creates a post containing the draft text and uploaded image.

Before publishing, inspect the draft and image:

```bash
cat data/drafts/draft-6.md
open data/images/<image-file>.png
```

By default, posts publish to the authorized personal LinkedIn profile. To publish
to a company page, set:

```bash
LINKEDIN_ORGANIZATION_URN=urn:li:organization:123456
LINKEDIN_SCOPES=openid profile w_member_social w_organization_social
```

The authorized LinkedIn member must have the required company page permissions.

Automatic publishing from `run-once` only happens when:

```bash
POST_MODE=auto
```

In `POST_MODE=review`, publishing happens only after pressing the approval button
on the local review page.

For a safer production workflow:

1. Generate in `POST_MODE=draft`.
2. Review the Markdown draft and generated image locally.
3. Run LinkedIn authorization if needed.
4. Publish a specific reviewed draft id.

```bash
python main.py linkedin-auth
python main.py publish --draft-id 6
```

## LinkedIn Publishing Notes

The LinkedIn implementation follows the documented flow:

- OAuth 2.0 authorization code exchange.
- Resolve the member URN.
- Initialize an image upload with the LinkedIn Images API.
- Upload the image binary.
- Create a LinkedIn post with the uploaded image URN.

Required environment variables:

```bash
LINKEDIN_CLIENT_ID
LINKEDIN_CLIENT_SECRET
LINKEDIN_REDIRECT_URI
```

The default scopes are:

```bash
openid profile w_member_social
```

## Test Without Posting To LinkedIn

Use draft mode:

```bash
MOCK_OPENAI=true POST_MODE=draft python main.py run-once
```

This still exercises source loading, collection, dedupe, quality filtering,
scoring, theme selection, brief generation, draft saving, SQLite storage,
logging, and local image creation. It does not call LinkedIn.

Mock mode is for workflow testing. For publishing-quality writing and images,
configure `OPENAI_API_KEY` and run without `MOCK_OPENAI=true`.

## Security

- Credentials are read from environment variables only.
- `.env` is ignored.
- Logs redact messages that look secret-bearing.
- LinkedIn auto-publish is disabled by default.
- No credential values are printed intentionally.

## Development Checks

```bash
python -m pytest
ruff check .
python -m compileall app main.py
```

# MIG site reports

Search rankings, visitors and site health for every MIG niche site. Data only; no secrets are stored in files.

- `sites.json`: the sites tracked and each one's target keywords. Adding a site here is all it takes.
- `collect.py`: runs every Tuesday through GitHub Actions and saves `data/<site>/latest.json` plus a dated copy.
- `reports/`: the weekly and monthly write-ups.
- `changes.md`: what was changed on each site and when, so later reports can tell whether it worked.

Secrets: `GOOGLE_SERVICE_ACCOUNT`, `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`.

## Adding a site
1. Add the site to `sites.json` (step 3) and push. The run writes a DNS record value to `verification.json`. Add it in Cloudflare as a TXT record on the main domain, then run again. The service account proves ownership itself, because Search Console's Add user form has rejected new service accounts since April 2026 ("email not found"). This makes it an owner of the property, so guard its key. `collect.py` only ever asks for read-only access. Leave the TXT record in place.
2. Turn on Cloudflare Web Analytics for the site.
3. Add the site to `sites.json` with about 20 keywords buyers really use.

## Reading the numbers
- `position` is Google's average position. Lower is better. No position means Google did not show the site for that search.
- Google hides very rare searches and runs about three days behind.
- With fewer than about 100 impressions, treat movement as noise.

## Leads by site

Each niche site has its own Sembley intake form. The Zapier workflow "Sembley Intake to HubSpot" (`01a23985-45e7-7ff4-bad4-b8a38b3a1a3b`) recognizes the form and labels the lead.

| Site | Sembley form ID | Label in HubSpot |
|---|---|---|
| auto-shop | 20799 (since 2026-12-30) | Task title ends with "(Auto Shop Insurance Group)"; task body says "Lead source: Auto Shop Insurance Group website" |

To count leads: search HubSpot tasks whose subject starts with "Review Sembley intake:" and contains the brand name, by create date, including completed tasks. Leave out obvious tests (McHugh Insurance Group itself, or "TEST").

New site: create its Sembley form, add one line for the form ID to `lib/brands.ts` in that workflow, and add a row here.

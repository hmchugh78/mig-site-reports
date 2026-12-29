# MIG site reports

Search rankings, visitors and site health for every MIG niche site. Data only; no secrets are stored in files.

- `sites.json`: the sites tracked and each one's target keywords. Adding a site here is all it takes.
- `collect.py`: runs every Tuesday through GitHub Actions and saves `data/<site>/latest.json` plus a dated copy.
- `reports/`: the weekly and monthly write-ups.
- `changes.md`: what was changed on each site and when, so later reports can tell whether it worked.

Secrets: `GOOGLE_SERVICE_ACCOUNT`, `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_ACCOUNT_ID`.

## Adding a site
1. In Search Console, open the new property > Settings > Users and permissions, and add the service account email as a **Restricted** user.
2. Turn on Cloudflare Web Analytics for the site.
3. Add the site to `sites.json` with about 20 keywords buyers really use.

## Reading the numbers
- `position` is Google's average position. Lower is better. No position means Google did not show the site for that search.
- Google hides very rare searches and runs about three days behind.
- With fewer than about 100 impressions, treat movement as noise.

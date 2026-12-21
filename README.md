# Living Tawarikh

Sikh history from 1469 to this week, built from [Baaz](https://www.baaznews.org), [SikhRI](https://sikhri.org/articles) and [Ramblings of a Sikh](https://ramblingsofasikh.substack.com).

Live: https://projectaananta.github.io/living-tawarikh/

- `data/events.json`: the curated timeline (seeded from the July 2026 Baaz + SikhRI sheet).
- `data/posts.json`: every post from the three sources, refreshed daily by `.github/workflows/update.yml`.
- `data/review.json`: new posts that mention historical years. Promote one by adding an entry to `events.json`, then set its `status` to `added` or `skipped`.

No API keys or AI calls. The fetcher follows each site's robots.txt and waits between requests.

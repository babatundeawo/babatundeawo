# Audit, 31 December 2026

The profile README presents the author to visitors on GitHub. Flow: `update-stats.yml` runs `generate_stats.py`, which reads public repository data and writes two SVG cards shown by `README.md`.

```mermaid
flowchart LR
  A[GitHub REST API] --> S[generate_stats.py] --> C[stats SVGs] --> R[README.md]
```

Worth keeping: standard library only, text escaping in the SVG, read-only default permissions, previous cards kept on failure.

| Brief observation | Result |
| --- | --- |
| Stats resilient to failures | Partly true before; retries and wider error handling added |
| SVGs accessible and sanitised | Titles or labels present; banners and taglines honour reduced motion; no scripts found |
| Personal contact data | Only the public email and social profiles |
| Links | Automated check reported only LinkedIn, which blocks automated visitors (status 999) |

| Level | Finding | Status |
| --- | --- | --- |
| Low | Card showed "Stars earned: 0" | Removed |
| Low | Language count capped at six (`summarise`) | Fixed, tested |
| Low | No retry on brief API failures (`fetch_repos`) | Fixed, tested |

No Critical or High findings. Not checked: accuracy of biography, reach and credential claims; rendering on the GitHub mobile app; repository settings. No paid services.

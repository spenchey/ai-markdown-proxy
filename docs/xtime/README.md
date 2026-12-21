# Xtime Scheduling (Cox Automotive) - reverse-engineering set

Dealer-facing scheduling app at `https://x5.xtime.app.coxautoinc.com/panama/extjs/scheduling/index.html?webKey=<webKey>#DP`.

| Doc | What it covers |
|---|---|
| [01-xtime-site-map.md](01-xtime-site-map.md) | Every screen: 30-menu SPA route map, pageIds, portal pages, consumer surfaces, Cox header chrome |
| [02-xtime-api-catalog.md](02-xtime-api-catalog.md) | 47 observed endpoints + 104 static-only candidates, request/response shapes, the full appointment/create contract |
| [03-xtime-re-notes.md](03-xtime-re-notes.md) | Auth/session model, DP.Config constants, version footprint, bundle inventory, replay recipe, open gaps |

Method: static analysis of the shipped bundles (`all-classes.js` ~4.3 MB ExtJS app + `react-bundle.js` ~11.3 MB microfrontend) cross-checked against 94 live HTTP calls captured while driving every major screen (dashboard, workbook day/week/month, customer search + 360 tabs, vehicle edit + timeline, new customer, new appointment to confirmation, appointment edit). Route/API statuses are marked [OBSERVED] or [STATIC].

This docs set does not modify any application behaviour or commit tenant secrets (webKey/user ids appear only as captured examples in the API catalog).

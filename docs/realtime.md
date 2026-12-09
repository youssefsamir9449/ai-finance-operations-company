# Real-time updates (TIS-001 Part 15.3)

Part 15.3 says: use polling initially for low-frequency dashboards, use Server-Sent
Events or WebSockets when a clear need for real-time notifications is established,
and make any real-time channel tenant-scoped and authenticated.

## What exists

Polling. Each dashboard screen re-reads its endpoints every 30 seconds while the
tab is visible, and stops while it is hidden. The topbar shows when the browser
last read the data and how often it re-reads:

    آخر تحديث 15:50:04 · تحديث تلقائي كل 30 ثانية

That label reports the browser's clock at the last successful read. It is not a
claim that the data is live, and a failed refresh leaves the previous data on
screen with the old timestamp rather than blanking the panel or showing a stale
number as fresh.

Every poll goes through the same authenticated, tenant-scoped routes as the first
load: the bearer token is unchanged, and row level security plus the application
check decide what comes back. A portal identity polling an endpoint it could not
read on first load gets the same refusal.

## What does not exist, and what would open it

No SSE channel and no WebSocket. Part 15.3 permits one when a clear need is
established, and nothing here has established one: approvals, exceptions and
workflow runs are read by a person looking at a screen, and half a minute of lag
does not change a decision.

The condition that would justify push, stated so it can be checked rather than
argued:

- a queue where the time between an event and a human seeing it must be under
  about ten seconds, and polling every few seconds would cost more in requests or
  database load than a held connection; or
- a client-facing promise of near-instant notification, such as an approval
  request that a client must answer within a stated window.

Neither exists today. When one does, the channel is built as an authenticated
stream whose subscription is filtered by the same tenant predicate the REST
routes use, with a test that a client identity cannot subscribe to another
client's stream - the same shape as `test_agent_sessions.py` proves for rows.

# Sprint Board

Kanban issue tracker: a Django API and small dashboard for boards and cards with story points, WIP limits, per-card move history, and throughput / cycle-time metrics. SQLite storage.

Built as a hands-on software-development portfolio piece: the same tracking model teams use to run sprints.

## Endpoints
- `GET /api/health` - liveness
- `GET/POST /api/boards` - list / create (`{"name"}` or `{"sample": true}` for a seeded board)
- `GET /api/boards/<id>` - board with cards grouped by column
- `POST /api/boards/<id>/cards` - add a card (`{"title", "points"}`; points 1-13)
- `POST /api/cards/<id>/move` - move between backlog/todo/doing/done; enforces the WIP limit (409 when full) and records history
- `GET /api/boards/<id>/metrics` - totals, throughput in points, WIP per column, average cycle time (doing -> done)
- `GET /` - dashboard that exercises the API

## Implementation
- `board/models.py` - Board/Card with JSON move history; columns and WIP limits as code constants.
- `board/views.py` - validation, WIP enforcement, cycle-time computation from move timestamps.
- 15 tests: board/card CRUD, WIP limit, history recording, metrics, error paths (`python3 -m django test --settings=config.settings`).

## Deploy
Vercel Python runtime, empty `vercel.json`, SQLite at `DB_PATH=/tmp/db.sqlite3`, migrations run from `config/wsgi.py` on cold start.

## Input and retry behaviour

Story points must be whole numbers between 1 and 13. If another edit has changed the same card, refresh the board before moving it again.

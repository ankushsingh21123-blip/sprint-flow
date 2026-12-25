import json
from datetime import datetime, timezone
from django.http import JsonResponse, HttpResponseBadRequest
from django.shortcuts import render, get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from .models import Board, Card, COLUMNS, WIP_LIMITS

def health(request):
    return JsonResponse({"status": "ok", "service": "sprint-board"})

def _card_json(c):
    return {"id": c.id, "title": c.title, "points": c.points, "column": c.column, "moves": c.moves()}

@csrf_exempt
def boards(request):
    if request.method == "GET":
        data = [{"id": b.id, "name": b.name, "n_cards": b.cards.count()} for b in Board.objects.order_by("-id")]
        return JsonResponse({"boards": data})
    if request.method == "POST":
        try:
            body = json.loads(request.body or "{}")
        except (ValueError, UnicodeDecodeError):
            return HttpResponseBadRequest("invalid JSON")
        if not isinstance(body, dict):
            return HttpResponseBadRequest("expected a JSON object")
        if not isinstance(body.get("name", ""), str):
            return HttpResponseBadRequest("name must be text")
        name = (body.get("name") or "").strip() or "Untitled board"
        b = Board.objects.create(name=name)
        if body.get("sample"):
            for t, p, col in [("Set up CI pipeline", 3, "doing"), ("Write API docs", 2, "todo"),
                              ("Fix login redirect bug", 1, "doing"), ("Add rate limiting", 2, "backlog"),
                              ("Ship v0.1 deploy", 5, "done")]:
                Card.objects.create(board=b, title=t, points=p, column=col)
        return JsonResponse({"id": b.id, "name": b.name}, status=201)
    return HttpResponseBadRequest("method not allowed")

def board_detail(request, pk):
    b = get_object_or_404(Board, pk=pk)
    cols = {c: [_card_json(x) for x in b.cards.filter(column=c).order_by("id")] for c in COLUMNS}
    return JsonResponse({"id": b.id, "name": b.name, "columns": cols})

@csrf_exempt
def add_card(request, pk):
    if request.method != "POST":
        return HttpResponseBadRequest("method not allowed")
    b = get_object_or_404(Board, pk=pk)
    try:
        body = json.loads(request.body or "{}")
    except (ValueError, UnicodeDecodeError):
        return HttpResponseBadRequest("invalid JSON")
    if not isinstance(body, dict):
        return HttpResponseBadRequest("expected a JSON object")
    if not isinstance(body.get("title"), str):
        return HttpResponseBadRequest("title must be text")
    title = (body.get("title") or "").strip()
    if not title:
        return HttpResponseBadRequest("title required")
    try:
        raw = body.get("points", 1)
        if isinstance(raw, bool) or (isinstance(raw, float) and not raw.is_integer()):
            raise ValueError
        points = int(raw)
        if not 1 <= points <= 13:
            raise ValueError
    except (TypeError, ValueError):
        return HttpResponseBadRequest("points must be an integer 1-13")
    c = Card.objects.create(board=b, title=title, points=points)
    return JsonResponse(_card_json(c), status=201)

@csrf_exempt
def move_card(request, pk):
    if request.method != "POST":
        return HttpResponseBadRequest("method not allowed")
    c = get_object_or_404(Card, pk=pk)
    try:
        body = json.loads(request.body or "{}")
    except (ValueError, UnicodeDecodeError):
        return HttpResponseBadRequest("invalid JSON")
    if not isinstance(body, dict):
        return HttpResponseBadRequest("expected a JSON object")
    to = body.get("to")
    if to not in COLUMNS:
        return HttpResponseBadRequest(f"to must be one of {COLUMNS}")
    if to == c.column:
        return JsonResponse(_card_json(c))
    limit = WIP_LIMITS.get(to)
    if limit is not None and Card.objects.filter(board=c.board, column=to).count() >= limit:
        return JsonResponse({"error": f"WIP limit reached for '{to}' ({limit})"}, status=409)
    hist = c.moves()
    hist.append({"from": c.column, "to": to, "at": datetime.now(timezone.utc).isoformat()})
    updated = Card.objects.filter(pk=c.pk, column=c.column, history=c.history).update(
        column=to, history=json.dumps(hist)
    )
    if not updated:
        return JsonResponse({"error": "Card changed. Refresh before moving it."}, status=409)
    c.refresh_from_db()
    return JsonResponse(_card_json(c))

def metrics_view(request, pk):
    b = get_object_or_404(Board, pk=pk)
    cards = list(b.cards.all())
    done = [c for c in cards if c.column == "done"]
    cycle_times = []
    for c in done:
        moves = c.moves()
        started = next((m for m in moves if m["to"] == "doing"), None)
        finished = next((m for m in reversed(moves) if m["to"] == "done"), None)
        if started and finished:
            t0 = datetime.fromisoformat(started["at"])
            t1 = datetime.fromisoformat(finished["at"])
            cycle_times.append(round((t1 - t0).total_seconds() / 3600, 2))
    return JsonResponse({
        "board": b.name,
        "cards_total": len(cards),
        "cards_done": len(done),
        "throughput_points": sum(c.points for c in done),
        "wip": {col: sum(1 for c in cards if c.column == col) for col in COLUMNS},
        "avg_cycle_hours": round(sum(cycle_times) / len(cycle_times), 2) if cycle_times else None,
    })

def dashboard(request):
    return render(request, "dashboard.html")

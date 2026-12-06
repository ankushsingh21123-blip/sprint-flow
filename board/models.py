import json
from django.db import models

COLUMNS = ["backlog", "todo", "doing", "done"]
WIP_LIMITS = {"doing": 3}

class Board(models.Model):
    name = models.CharField(max_length=120)
    created_at = models.DateTimeField(auto_now_add=True)

class Card(models.Model):
    board = models.ForeignKey(Board, on_delete=models.CASCADE, related_name="cards")
    title = models.CharField(max_length=200)
    points = models.IntegerField(default=1)
    column = models.CharField(max_length=20, default="backlog")
    history = models.TextField(default="[]")  # JSON list of {from, to, at}
    created_at = models.DateTimeField(auto_now_add=True)

    def moves(self):
        return json.loads(self.history)

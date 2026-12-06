from django.urls import path
from board import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("api/health", views.health),
    path("api/boards", views.boards),
    path("api/boards/<int:pk>", views.board_detail),
    path("api/boards/<int:pk>/cards", views.add_card),
    path("api/cards/<int:pk>/move", views.move_card),
    path("api/boards/<int:pk>/metrics", views.metrics_view),
]

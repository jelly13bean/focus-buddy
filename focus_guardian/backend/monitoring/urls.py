from django.urls import path
from .views import (
    ActivityAPIView,
    FocusScoreAPIView,
    InterventionAPIView,
    DashboardDataAPIView,
    DistractionAppsAPIView,
    DistractionAppDetailAPIView,
    SpotifyTrackSearchAPIView,
    BrowserDistractionCheckAPIView,
    BrowserBlockConfigAPIView,
    LabelRecentActivityAPIView,
)

urlpatterns = [
    path("focus-score", FocusScoreAPIView.as_view()),
    path("activity", ActivityAPIView.as_view()),
    path("intervention", InterventionAPIView.as_view()),
    path("dashboard-data", DashboardDataAPIView.as_view()),
    path("distraction-apps", DistractionAppsAPIView.as_view()),
    path("distraction-apps/<int:app_id>", DistractionAppDetailAPIView.as_view()),
    path("spotify/tracks", SpotifyTrackSearchAPIView.as_view()),
    path("browser-check", BrowserDistractionCheckAPIView.as_view()),
    path("browser-block-config", BrowserBlockConfigAPIView.as_view()),
    path("label-recent-activity", LabelRecentActivityAPIView.as_view()),
]

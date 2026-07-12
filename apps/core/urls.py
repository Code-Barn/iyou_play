from django.urls import path

from apps.core import views

app_name = "core"

urlpatterns = [
    path("", views.match_board, name="match_board"),
    path(
        "venues/<uuid:venue_id>/coordinate/",
        views.venue_redirect,
        name="venue_redirect",
    ),
    path("family/", views.family_enclave, name="family_enclave"),
    path(
        "matches/<uuid:match_id>/join/",
        views.roster_join,
        name="roster_join",
    ),
]

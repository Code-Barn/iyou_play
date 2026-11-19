from django.contrib import admin
from django.urls import include, path

from apps.core.auth_pkce import (
    PKCEOIDCLogoutView,
    PKCEOIDCAuthenticationCallbackView,
    PKCEOIDCAuthenticationRequestView,
)

urlpatterns = [
    path(
        "oidc/authenticate/",
        PKCEOIDCAuthenticationRequestView.as_view(),
        name="oidc_authentication_init",
    ),
    path(
        "oidc/callback/",
        PKCEOIDCAuthenticationCallbackView.as_view(),
        name="oidc_authentication_callback",
    ),
    path(
        "oidc/logout/",
        PKCEOIDCLogoutView.as_view(),
        name="oidc_logout",
    ),
    path("", include("apps.core.urls")),
    path("admin/", admin.site.urls),
]

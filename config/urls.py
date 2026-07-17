from django.contrib import admin
from django.urls import include, path
from mozilla_django_oidc.views import OIDCLogoutView

from apps.core.auth_pkce import (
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
        OIDCLogoutView.as_view(),
        name="oidc_logout",
    ),
    path("", include("apps.core.urls")),
    path("admin/", admin.site.urls),
]

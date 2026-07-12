import pytest
from django.http import Http404
from django.test import RequestFactory, override_settings

from apps.core.middleware import GeographicRoutingMiddleware


@pytest.fixture
def rf():
    return RequestFactory()


@pytest.fixture
def middleware():
    def dummy_view(request):
        return None

    return GeographicRoutingMiddleware(dummy_view)


def _host_scope(middleware, rf, host):
    if "localhost" in host:
        parts = host.split(":")
        kwargs = {"SERVER_NAME": parts[0], "SERVER_PORT": parts[1] if len(parts) > 1 else "80"}
        request = rf.generic("GET", "/", **kwargs)
    else:
        request = rf.get("/", HTTP_HOST=host)
    middleware(request)
    return request.geographic_scope


class TestGeographicRoutingMiddleware:
    def test_bare_domain_returns_global_scope(self, middleware, rf):
        scope = _host_scope(middleware, rf, "play.iyou.me")
        assert scope is None

    def test_single_country_code(self, middleware, rf):
        scope = _host_scope(middleware, rf, "us.play.iyou.me")
        assert scope == "us"

    def test_state_country_hierarchy(self, middleware, rf):
        scope = _host_scope(middleware, rf, "il.us.play.iyou.me")
        assert scope == "il.us"

    def test_county_state_country_hierarchy(self, middleware, rf):
        scope = _host_scope(middleware, rf, "dkc.il.us.play.iyou.me")
        assert scope == "dkc.il.us"

    def test_system_keyword_bypasses_geographic(self, middleware, rf):
        scope = _host_scope(middleware, rf, "admin.play.iyou.me")
        assert scope is None

    def test_api_keyword_bypasses_geographic(self, middleware, rf):
        scope = _host_scope(middleware, rf, "api.play.iyou.me")
        assert scope is None

    def test_www_stripped_correctly(self, middleware, rf):
        scope = _host_scope(middleware, rf, "www.play.iyou.me")
        assert scope is None

    def test_invalid_state_raises_404(self, middleware, rf):
        with pytest.raises(Http404):
            _host_scope(middleware, rf, "fake.invalid.us.play.iyou.me")

    def test_invalid_country_raises_404(self, middleware, rf):
        with pytest.raises(Http404):
            _host_scope(middleware, rf, "cook.il.xx.play.iyou.me")

    def test_invalid_county_raises_404(self, middleware, rf):
        with pytest.raises(Http404):
            _host_scope(middleware, rf, "bogus.il.us.play.iyou.me")

    def test_unknown_subdomain_raises_404(self, middleware, rf):
        with pytest.raises(Http404):
            _host_scope(middleware, rf, "foo.play.iyou.me")

    def test_localhost_bare_returns_global(self, middleware, rf):
        scope = _host_scope(middleware, rf, "localhost:8008")
        assert scope is None

    @override_settings(ALLOWED_HOSTS=["*"])
    def test_localhost_with_geo(self, middleware, rf):
        scope = _host_scope(middleware, rf, "us.localhost:8008")
        assert scope == "us"

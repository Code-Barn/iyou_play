import pytest
from django.contrib.auth.models import User
from django.test import Client, override_settings

from apps.core.models import PlayMatchEvent, SportVenue


@pytest.mark.django_db
class TestAnonymousScrapingBlock:
    @override_settings(ALLOWED_HOSTS=["*"])
    def test_unauthenticated_sees_only_public_matches(self):
        venue = SportVenue.objects.create(
            geographic_scope="dkc.il.us",
            venue_slug="scrape-test-field",
            venue_type="soccer_field",
            fiat_coordination_url="https://example.com/book-scrape",
        )
        match_public = PlayMatchEvent.objects.create(
            venue=venue,
            organizer_did="did:pl:org_public",
            activity_tag="mens_pickup",
            starts_at_unix=1752000000,
            visibility_tier="PUBLIC",
        )
        match_auth = PlayMatchEvent.objects.create(
            venue=venue,
            organizer_did="did:pl:org_auth",
            activity_tag="womens_league",
            starts_at_unix=1752000000,
            visibility_tier="AUTHENTICATED",
        )
        match_youth = PlayMatchEvent.objects.create(
            venue=venue,
            organizer_did="did:pl:org_youth",
            activity_tag="soccer_u10",
            starts_at_unix=1752000000,
        )

        client = Client()
        response = client.get(
            "/", HTTP_HOST="dkc.il.us.play.iyou.me"
        )
        assert response.status_code == 200

        context_matches = list(response.context["matches"])
        assert len(context_matches) == 1
        assert context_matches[0].pk == match_public.pk
        assert match_auth.pk not in [m.pk for m in context_matches]
        assert match_youth.pk not in [m.pk for m in context_matches]


@pytest.mark.django_db
class TestAutomatedCoercionGuard:
    def test_youth_tag_forces_visibility_override_on_save(self):
        venue = SportVenue.objects.create(
            geographic_scope="il.us",
            venue_slug="coercion-test-gym",
            venue_type="gym",
            fiat_coordination_url="https://example.com/book-coerce",
        )
        match = PlayMatchEvent(
            venue=venue,
            organizer_did="did:pl:org_coerce",
            activity_tag="basketball_u12",
            starts_at_unix=1752000000,
            visibility_tier="PUBLIC",
        )
        match.save()

        reloaded = PlayMatchEvent.objects.get(pk=match.pk)
        assert reloaded.visibility_tier == "YOUTH_RESTRICTED"

    def test_non_youth_tag_preserves_explicit_visibility(self):
        venue = SportVenue.objects.create(
            geographic_scope="il.us",
            venue_slug="coercion-test-court",
            venue_type="basketball_court",
            fiat_coordination_url="https://example.com/book-adult",
        )
        match = PlayMatchEvent(
            venue=venue,
            organizer_did="did:pl:org_adult",
            activity_tag="mens_pickup",
            starts_at_unix=1752000000,
            visibility_tier="PUBLIC",
        )
        match.save()

        reloaded = PlayMatchEvent.objects.get(pk=match.pk)
        assert reloaded.visibility_tier == "PUBLIC"

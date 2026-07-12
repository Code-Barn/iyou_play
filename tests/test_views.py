import uuid

import pytest
from django.contrib.auth.models import User
from django.test import Client, override_settings

from apps.core.models import (
    DependentTokenSlot,
    PlayMatchEvent,
    RosterRendezvous,
    SportVenue,
)


@pytest.mark.django_db
class TestScopedQueryFiltering:
    @override_settings(ALLOWED_HOSTS=["*"])
    def test_match_board_isolates_by_geographic_scope(self):
        venue_dkc = SportVenue.objects.create(
            geographic_scope="dkc.il.us",
            venue_slug="scope-test-court",
            venue_type="basketball_court",
            fiat_coordination_url="https://example.com/book-dkc",
        )
        venue_cook = SportVenue.objects.create(
            geographic_scope="cook.il.us",
            venue_slug="scope-test-field",
            venue_type="soccer_field",
            fiat_coordination_url="https://example.com/book-cook",
        )
        match_dkc = PlayMatchEvent.objects.create(
            venue=venue_dkc,
            organizer_did="did:pl:org_dkc",
            activity_tag="basketball_pickup",
            starts_at_unix=1752000000,
        )
        PlayMatchEvent.objects.create(
            venue=venue_cook,
            organizer_did="did:pl:org_cook",
            activity_tag="soccer_league",
            starts_at_unix=1752000000,
        )

        client = Client()
        response = client.get(
            "/", HTTP_HOST="dkc.il.us.play.iyou.me", SERVER_NAME="dkc.il.us.play.iyou.me"
        )
        assert response.status_code == 200
        assert match_dkc.pk in [m.pk for m in response.context["matches"]]
        assert response.context["scope_label"] == "dkc.il.us"

        all_match_pks = [m.pk for m in response.context["matches"]]
        assert len(all_match_pks) == 1


@pytest.mark.django_db
class TestZeroCustodyRedirection:
    @override_settings(ALLOWED_HOSTS=["*"])
    def test_venue_coordinate_redirects_to_fiat_url(self):
        venue = SportVenue.objects.create(
            geographic_scope="il.us",
            venue_slug="redirect-test-gym",
            venue_type="gym",
            fiat_coordination_url="https://external-booking.example.com/reserve/abc123",
        )

        client = Client()
        url = f"/venues/{venue.pk}/coordinate/"
        response = client.get(url, HTTP_HOST="play.iyou.me")

        assert response.status_code == 302
        assert response.url == "https://external-booking.example.com/reserve/abc123"


@pytest.mark.django_db
class TestChaperoneRosterEntry:
    @override_settings(ALLOWED_HOSTS=["*"])
    def test_coach_joins_with_delegation_proof(self):
        parent = User.objects.create_user(username="roster_parent", password="x")
        coach = User.objects.create_user(username="roster_coach", password="x")
        slot = DependentTokenSlot.objects.create(
            parent_user=parent,
            dependent_index=0,
            age_bracket_credential="credential:age_bracket:minor_under_13:v1::sig_test",
        )
        venue = SportVenue.objects.create(
            geographic_scope="dkc.il.us",
            venue_slug="roster-test-park",
            venue_type="soccer_field",
            fiat_coordination_url="https://example.com/book-roster",
        )
        match = PlayMatchEvent.objects.create(
            venue=venue,
            organizer_did="did:pl:org_roster",
            activity_tag="soccer_u10",
            starts_at_unix=1752000000,
        )

        client = Client()
        client.force_login(coach)

        delegation = (
            "delegation:v1:parent=did:pl:parent_user:"
            "coach=did:pl:coach_user:child_slot=0:"
            "scope=dkc.il.us:sig_delegation_xyz"
        )
        response = client.post(
            f"/matches/{match.pk}/join/",
            {
                "participant_did": "did:pl:coach_user",
                "dependent_slot_id": str(slot.pk),
                "cryptographic_signature": "sig_bip340_coach_entry",
                "parent_delegation_proof": delegation,
            },
            HTTP_HOST="play.iyou.me",
        )

        assert response.status_code == 200
        assert RosterRendezvous.objects.count() == 1
        roster = RosterRendezvous.objects.first()
        assert roster.participant_did == "did:pl:coach_user"
        assert roster.dependent_slot_id == slot.pk
        assert roster.parent_delegation_proof == delegation

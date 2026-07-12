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
class TestCryptographicFieldUneditability:
    @override_settings(ALLOWED_HOSTS=["*"])
    def test_roster_crypto_fields_are_readonly_in_admin(self):
        staff = User.objects.create_superuser(
            username="admin_staff", password="x", email="admin@test.com"
        )
        venue = SportVenue.objects.create(
            geographic_scope="il.us",
            venue_slug="admin-test-gym",
            venue_type="gym",
            fiat_coordination_url="https://example.com/book-admin",
        )
        match = PlayMatchEvent.objects.create(
            venue=venue,
            organizer_did="did:pl:org_admin",
            activity_tag="mens_pickup",
            starts_at_unix=1752000000,
        )
        roster = RosterRendezvous.objects.create(
            match=match,
            participant_did="did:pl:participant_admin",
            cryptographic_signature="sig_bip340_admin_test_abc123",
            parent_delegation_proof="delegation:v1:proof_xyz",
        )

        client = Client()
        client.force_login(staff)

        response = client.get(
            f"/admin/core/rosterrendezvous/{roster.pk}/change/",
            HTTP_HOST="localhost",
        )
        assert response.status_code == 200

        content = response.content.decode()
        assert "cryptographic_signature" in content
        assert "parent_delegation_proof" in content

        assert b'name="cryptographic_signature"' not in response.content
        assert b'name="parent_delegation_proof"' not in response.content

        assert b'<textarea name="parent_delegation_proof"' not in response.content
        assert b'<input name="cryptographic_signature"' not in response.content

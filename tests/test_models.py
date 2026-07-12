import pytest
from django.contrib.auth.models import User
from django.db import IntegrityError
from django.db import transaction

from apps.core.models import (
    DependentTokenSlot,
    PlayMatchEvent,
    RosterRendezvous,
    SportVenue,
)


@pytest.mark.django_db
class TestZeroKnowledgeIsolation:
    def test_dependent_slot_stores_no_pii(self):
        user = User.objects.create_user(username="parent_alice", password="x")
        slot = DependentTokenSlot.objects.create(
            parent_user=user,
            dependent_index=0,
            age_bracket_credential="credential:age_bracket:minor_under_13:v1::sig_abc123",
        )
        assert slot.parent_user_id == user.pk
        assert slot.dependent_index == 0
        assert "minor_under_13" in slot.age_bracket_credential
        assert DependentTokenSlot.objects.count() == 1
        stored = DependentTokenSlot.objects.get(pk=slot.pk)
        assert stored.age_bracket_credential == slot.age_bracket_credential
        assert not hasattr(stored, "first_name")
        assert not hasattr(stored, "date_of_birth")


@pytest.mark.django_db
class TestIntegrityViolation:
    def test_duplicate_dependent_index_raises(self):
        user = User.objects.create_user(username="parent_bob", password="x")
        DependentTokenSlot.objects.create(
            parent_user=user,
            dependent_index=0,
            age_bracket_credential="cred_0",
        )
        with pytest.raises(IntegrityError):
            with transaction.atomic():
                DependentTokenSlot.objects.create(
                    parent_user=user,
                    dependent_index=0,
                    age_bracket_credential="cred_duplicate",
                )


@pytest.mark.django_db
class TestScopeFiltering:
    def test_venue_query_shards_by_geographic_scope(self):
        venue_dkc = SportVenue.objects.create(
            geographic_scope="dkc.il.us",
            venue_slug="riverside-court",
            venue_type="basketball_court",
        )
        venue_cook = SportVenue.objects.create(
            geographic_scope="cook.il.us",
            venue_slug="lincoln-park-field",
            venue_type="soccer_field",
        )

        dkc_results = SportVenue.objects.filter(geographic_scope="dkc.il.us")
        cook_results = SportVenue.objects.filter(geographic_scope="cook.il.us")

        assert dkc_results.count() == 1
        assert dkc_results.first().pk == venue_dkc.pk

        assert cook_results.count() == 1
        assert cook_results.first().pk == venue_cook.pk

        global_results = SportVenue.objects.filter(geographic_scope="il.us")
        assert global_results.count() == 0


@pytest.mark.django_db
class TestDelegatedRendezvous:
    def test_coach_delegation_saves_cleanly(self):
        parent = User.objects.create_user(username="parent_carol", password="x")
        slot = DependentTokenSlot.objects.create(
            parent_user=parent,
            dependent_index=0,
            age_bracket_credential="credential:age_bracket:minor_under_13:v1::sig_def456",
        )
        venue = SportVenue.objects.create(
            geographic_scope="dkc.il.us",
            venue_slug="delegation-court",
            venue_type="basketball_court",
        )
        match = PlayMatchEvent.objects.create(
            venue=venue,
            organizer_did="did:pl:organizer_carol",
            activity_tag="basketball_u12",
            starts_at_unix=1752000000,
            max_players=12,
        )
        delegation_proof = (
            "delegation:v1:parent=did:pl:parent_carol:"
            "coach=did:pl:coach_dave:child_slot=0:"
            "scope=dkc.il.us:sig_parent_ed25519_abc123"
        )
        roster = RosterRendezvous.objects.create(
            match=match,
            participant_did="did:pl:coach_dave",
            dependent_slot=slot,
            cryptographic_signature="sig_bip340_coach_entry_789",
            parent_delegation_proof=delegation_proof,
        )
        assert roster.pk is not None
        assert roster.participant_did == "did:pl:coach_dave"
        assert roster.dependent_slot_id == slot.pk
        assert roster.parent_delegation_proof == delegation_proof
        refreshed = RosterRendezvous.objects.get(pk=roster.pk)
        assert refreshed.parent_delegation_proof == delegation_proof

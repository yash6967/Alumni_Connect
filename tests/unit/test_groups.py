from app.integrations.whatsapp.groups_api import WhatsappGroupsProvider


def test_groups_api_is_disabled_without_both_eligibility_flags() -> None:
    assert not WhatsappGroupsProvider(enabled=True, oba_confirmed=False).can_create_group()
    assert not WhatsappGroupsProvider(enabled=False, oba_confirmed=True).can_create_group()


def test_groups_api_is_enabled_only_when_confirmed() -> None:
    assert WhatsappGroupsProvider(enabled=True, oba_confirmed=True).can_create_group()

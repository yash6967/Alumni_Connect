from dataclasses import dataclass


@dataclass(frozen=True)
class GroupsCapability:
    enabled: bool
    oba_confirmed: bool


class WhatsappGroupsProvider:
    def __init__(self, *, enabled: bool, oba_confirmed: bool) -> None:
        self.capability = GroupsCapability(enabled=enabled, oba_confirmed=oba_confirmed)

    def can_create_group(self) -> bool:
        return self.capability.enabled and self.capability.oba_confirmed

    async def create_group(self, name: str) -> dict[str, str]:
        if not self.can_create_group():
            raise RuntimeError("WhatsApp Groups API is not available")
        # Real provider operation remains blocked until account eligibility is verified.
        raise RuntimeError("Real Groups API adapter not yet configured")

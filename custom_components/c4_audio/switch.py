"""Whole-chassis on/off for Alexa and automations, and opt-in power save."""

from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import device_info_for
from .coordinator import C4AudioCoordinator
from .entity_ids import entity_unique_id


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: C4AudioCoordinator = entry.runtime_data
    entities: list[SwitchEntity] = [C4AllZonesSwitch(coordinator)]
    if coordinator.amp_settings_enabled and coordinator.has_power_save:
        entities.append(C4PowerSaveSwitch(coordinator))
    async_add_entities(entities)


class C4AllZonesSwitch(CoordinatorEntity[C4AudioCoordinator], SwitchEntity):
    _attr_has_entity_name = True
    _attr_translation_key = "all_zones"
    _attr_icon = "mdi:speaker-multiple"

    def __init__(self, coordinator: C4AudioCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = entity_unique_id(coordinator.entry, "all_zones")
        self._attr_device_info = device_info_for(coordinator)

    @property
    def is_on(self) -> bool:
        return any(self.coordinator.zone_is_on(zone) for zone in self.coordinator.enabled_zones)

    async def async_turn_on(self, **kwargs) -> None:  # noqa: ANN003
        await self.coordinator.async_turn_on_all()

    async def async_turn_off(self, **kwargs) -> None:  # noqa: ANN003
        await self.coordinator.async_turn_off_all()


class C4PowerSaveSwitch(CoordinatorEntity[C4AudioCoordinator], SwitchEntity):
    """4-zone amps: the chassis power-save mode (the amp sleeps when idle)."""

    _attr_has_entity_name = True
    _attr_translation_key = "power_save"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:leaf"

    def __init__(self, coordinator: C4AudioCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = entity_unique_id(coordinator.entry, "power_save")
        self._attr_device_info = device_info_for(coordinator)

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.state.power_save

    @property
    def extra_state_attributes(self) -> dict[str, str | None]:
        return {"status": self.coordinator.state.power_save_status}

    async def async_turn_on(self, **kwargs) -> None:  # noqa: ANN003
        await self.coordinator.async_set_power_save(True)

    async def async_turn_off(self, **kwargs) -> None:  # noqa: ANN003
        await self.coordinator.async_set_power_save(False)

"""Tests for Victron GX text platform."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta
import logging
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any
from unittest.mock import Mock

from homeassistant.components.text import DOMAIN as TEXT_DOMAIN
from homeassistant.const import STATE_UNKNOWN
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import EntityPlatform
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from victron_mqtt import (
    MetricKind,
    MetricType,
    WritableMetric as VictronVenusWritableMetric,
)

from custom_components.victron_gx_hub.const import DOMAIN
from custom_components.victron_gx_hub.text import VictronText, async_setup_entry

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

type NewMetricCallback = Callable[
    [FakeDevice, object, DeviceInfo, str],
    None,
]

INITIAL_VALUE = "hello"
UPDATED_VALUE = "updated"
SET_VALUE = "new value"
EMPTY_VALUE = ""


@dataclass
class FakeDevice:
    """Lightweight Victron device stand-in for tests."""

    unique_id: str = "device_1"
    name: str = "Test Device"


class FakeWritableMetric(VictronVenusWritableMetric):
    """Writable Victron metric stand-in for text tests."""

    def __init__(
        self,
        value: Any = INITIAL_VALUE,
        unique_id: str = "metric_1",
    ) -> None:
        self._descriptor = SimpleNamespace(
            short_id="platform_network_set_value",
            unit_of_measurement=None,
            metric_type=MetricType.NONE,
            precision=None,
            main_topic=False,
            message_type=MetricKind.TEXT,
        )
        self._unique_id = unique_id
        self._short_id = "platform_network_set_value"
        self._name = "Network Set Value"
        self._generic_short_id = "platform_network_set_value"
        self._key_values: dict[str, str] = {}
        self._on_update = None
        self._value = value
        self._write_topic = "W/test/text"
        self.set = Mock()

    def emit_update(self, value: Any) -> None:
        """Simulate a Victron metric value update."""
        self._value = value
        if self._on_update is not None:
            self._on_update(self, value)


class FakeHub:
    """Lightweight hub stand-in for platform setup tests."""

    def __init__(self) -> None:
        self.registered_callbacks: dict[MetricKind, NewMetricCallback] = {}

    def register_new_metric_callback(
        self, kind: MetricKind, callback: NewMetricCallback
    ) -> None:
        """Register a callback for a metric kind."""
        self.registered_callbacks[kind] = callback

    def trigger_new_metric(
        self,
        device: FakeDevice,
        metric: object,
        device_info: DeviceInfo,
        installation_id: str,
    ) -> None:
        """Invoke the registered text callback."""
        callback = self.registered_callbacks.get(MetricKind.TEXT)
        if callback is not None:
            callback(device, metric, device_info, installation_id)


def _make_device_info() -> DeviceInfo:
    return DeviceInfo(identifiers={(DOMAIN, "installation_1_device_1")})


async def _add_entity_to_hass(
    hass: HomeAssistant,
    entity: VictronText,
    config_entry: MockConfigEntry,
) -> VictronText:
    """Add a text entity through a platform like Home Assistant does."""
    platform = EntityPlatform(
        hass=hass,
        logger=logging.getLogger(__name__),
        domain=TEXT_DOMAIN,
        platform_name=DOMAIN,
        platform=None,
        scan_interval=timedelta(seconds=30),
        entity_namespace=None,
    )
    platform.config_entry = config_entry
    await platform.async_add_entities([entity], update_before_add=True)
    await hass.async_block_till_done()
    return entity


@pytest.fixture
def mock_config_entry(hass: HomeAssistant) -> MockConfigEntry:
    """Create a config entry with a fake hub for platform tests."""
    config_entry = MockConfigEntry(
        domain=DOMAIN,
        data={"host": "192.168.1.1"},
    )
    config_entry.runtime_data = FakeHub()
    config_entry.add_to_hass(hass)
    return config_entry


async def test_async_setup_entry_registers_text_callback(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Register a text callback on the config entry hub."""
    hub = mock_config_entry.runtime_data
    assert isinstance(hub, FakeHub)
    added_entities: list[VictronText] = []

    def async_add_entities(
        entities: list[VictronText],
        update_before_add: bool = False,
    ) -> None:
        added_entities.extend(entities)

    await async_setup_entry(hass, mock_config_entry, async_add_entities)

    assert MetricKind.TEXT in hub.registered_callbacks

    hub.trigger_new_metric(
        FakeDevice(),
        FakeWritableMetric(),
        _make_device_info(),
        "installation_1",
    )

    assert len(added_entities) == 1
    assert added_entities[0].unique_id == "installation_1_metric_1"


async def test_async_setup_entry_skips_non_writable_text_metrics(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Ignore text metrics that cannot be written."""
    hub = mock_config_entry.runtime_data
    assert isinstance(hub, FakeHub)
    added_entities: list[VictronText] = []

    await async_setup_entry(hass, mock_config_entry, added_entities.extend)

    hub.trigger_new_metric(
        FakeDevice(),
        object(),
        _make_device_info(),
        "installation_1",
    )

    assert added_entities == []


async def test_async_setup_entry_skips_duplicate_text_metrics(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Avoid adding multiple entities for the same discovered text metric."""
    hub = mock_config_entry.runtime_data
    assert isinstance(hub, FakeHub)
    added_entities: list[VictronText] = []

    await async_setup_entry(hass, mock_config_entry, added_entities.extend)

    metric = FakeWritableMetric()
    hub.trigger_new_metric(FakeDevice(), metric, _make_device_info(), "installation_1")
    hub.trigger_new_metric(FakeDevice(), metric, _make_device_info(), "installation_1")

    assert len(added_entities) == 1


def test_text_initializes_native_value() -> None:
    """Initialize native value from the metric's current value."""
    entity = VictronText(
        FakeDevice(),
        FakeWritableMetric(),
        _make_device_info(),
        "installation_1",
    )

    assert entity.native_value == INITIAL_VALUE


def test_text_initializes_empty_string() -> None:
    """Allow an empty string as a valid native value."""
    entity = VictronText(
        FakeDevice(),
        FakeWritableMetric(value=EMPTY_VALUE),
        _make_device_info(),
        "installation_1",
    )

    assert entity.native_value == EMPTY_VALUE


def test_text_coerces_non_string_values() -> None:
    """Coerce non-string metric values to text."""
    entity = VictronText(
        FakeDevice(),
        FakeWritableMetric(value=42),
        _make_device_info(),
        "installation_1",
    )

    assert entity.native_value == "42"


async def test_async_set_value_writes_in_executor(hass: HomeAssistant) -> None:
    """Setting text writes through Home Assistant's executor."""
    metric = FakeWritableMetric()
    entity = VictronText(
        FakeDevice(),
        metric,
        _make_device_info(),
        "installation_1",
    )
    entity.hass = hass
    executor_calls: list[tuple[Callable[..., Any], tuple[Any, ...]]] = []

    async def async_add_executor_job(target: Callable[..., Any], *args: Any) -> None:
        executor_calls.append((target, args))
        target(*args)

    hass.async_add_executor_job = async_add_executor_job

    await entity.async_set_value(SET_VALUE)

    assert executor_calls == [(metric.set, (SET_VALUE,))]
    metric.set.assert_called_once_with(SET_VALUE)


async def test_async_set_value_allows_empty_string(hass: HomeAssistant) -> None:
    """Setting an empty string is a valid write."""
    metric = FakeWritableMetric()
    entity = VictronText(
        FakeDevice(),
        metric,
        _make_device_info(),
        "installation_1",
    )
    entity.hass = hass

    await entity.async_set_value(EMPTY_VALUE)

    metric.set.assert_called_once_with(EMPTY_VALUE)


async def test_text_state_updates_on_metric_change(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Publish text state to Home Assistant on metric updates."""
    metric = FakeWritableMetric()
    entity = VictronText(
        FakeDevice(),
        metric,
        _make_device_info(),
        "installation_1",
    )
    await _add_entity_to_hass(hass, entity, mock_config_entry)

    state = hass.states.get(entity.entity_id)
    assert state is not None
    assert state.state == INITIAL_VALUE

    metric.emit_update(UPDATED_VALUE)
    await hass.async_block_till_done()

    state = hass.states.get(entity.entity_id)
    assert state is not None
    assert state.state == UPDATED_VALUE


async def test_text_state_unknown_for_none_metric_value(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Leave text state unknown when the metric value is None."""
    entity = VictronText(
        FakeDevice(),
        FakeWritableMetric(value=None),
        _make_device_info(),
        "installation_1",
    )
    await _add_entity_to_hass(hass, entity, mock_config_entry)

    state = hass.states.get(entity.entity_id)
    assert state is not None
    assert state.state == STATE_UNKNOWN

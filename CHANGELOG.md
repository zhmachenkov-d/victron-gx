# Changelog

All notable changes to this project will be documented in this file.

## [1.4.0] - 2026-12-06

### Features
- bump victron-mqtt to 2026.12.2 and add text platform

### Bug Fixes
- lower victron-mqtt floor for hassfest
- add GX platform and settings entity translations
- add VE.Bus LED sensor translations

## [1.3.1] - 2026-10-02

### Bug Fixes

- allow victron-mqtt to track Home Assistant updates
- pin victron-mqtt to 2026.9.5 for hassfest
- bump victron-mqtt to 2026.9.14
- bump victron-mqtt to 2026.9.5 for hassfest compatibility

## [1.3.0] - 2026-07-30

### Features

- add AC input 1 energy formula sensor

### Bug Fixes

- keep runtime timers as total increasing
- use total state class for overlay metrics

## [1.2.1] - 2026-07-29

### Bug Fixes

- map runtime timers to duration sensors (#12)

## [1.2.0] - 2026-07-29

### Features

- add custom MQTT topic overlays (#10)

## [Unreleased]

### Features

- add custom `victron_mqtt.json` topic overlay loaded at setup time
- expose GX system runtime timers (time on grid, generator, inverting, inverter off)

### Fixed

- map system runtime timers to Duration device class with 2-decimal hour precision

## [1.1.0] - 2026-07-29

### Features

- add Realtime update interval option as the default (#7)

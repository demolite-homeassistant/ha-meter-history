# Latest reading sensor

- One device and one sensor per meter.
- State: current meter value in m³. After a swap this is the new meter value.
- Device class gas or water. No state class, the integration writes its own statistics.
- Attributes: reading date, meter number.
- Updated after each save. Devices of deleted meters are removed.

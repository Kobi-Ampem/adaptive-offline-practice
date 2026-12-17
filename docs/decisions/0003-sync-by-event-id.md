# 0003: Sync by event ID, append-only, at least once

**Context.** Students answer on phones and lab computers whose connection drops at any moment,
including after the server has stored a batch but before the phone hears back.

**Options.**
1. Send progress (current mastery) and let the latest copy win.
2. Number events per device and have the server track the last number it saw.
3. Give every answer a random UUID on the device, keep an append-only log, and let the server
   store each UUID once.

**Choice.** Option 3.

**Why.** A lost response just means the batch is sent again, and the server ignores the
UUIDs it already holds, so delivery is at least once and storage is exactly once. The device
needs no clock agreement, no counter that survives reinstalling, and no coordination with
other devices sharing a class code. The teacher sees every answer, not only a final number.
The sync engine is tested against a network that loses requests before and after the server
commits, across 1,000 random offline and online switches, with zero lost or duplicated events.

**Trade-off accepted.** The log only grows: an event is about 220 bytes as JSON, so 20
answers a day for a 190-day school year is about 0.8 MB on the device. Events that never reach the server (a phone
that is lost before it syncs) are lost; nothing on the device can prevent that.

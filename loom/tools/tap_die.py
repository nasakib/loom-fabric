# Copyright (c) 2026 Najmos Sakib. All rights reserved.
# Proprietary and confidential. Commercial distribution prohibited.
#
# Part of Pillar 1 & 2: FABRIC / CLOTHOS / LOOM PRECISION TOOLCHAIN.
"""
Tap & Die — Binary Protocol Framing with CRC32 Integrity & Endpoint Validation.
"""

from __future__ import annotations

import json
import logging
import struct
import threading
import zlib
from typing import Any, Dict, Tuple

logger = logging.getLogger("loom.tools.tap_die")

MAGIC_HEADER = b"\x7fFAB"
PROTOCOL_PITCH_V2 = 0x0200  # Backward-compatible header-only framing
PROTOCOL_PITCH_V3 = 0x0300  # CRC32 trailer framing


class TapDieThreader:
    """Thread-safe binary protocol framer and socket endpoint validator."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.threads_cut: int = 0

    def tap_socket_endpoint(self, host: str, port: int, transport: str = "tcp") -> str:
        """Validate host/port bounds and format a clean transport endpoint URI."""
        clean_host = str(host or "").strip()
        if not clean_host:
            raise ValueError("host must be non-empty")
        if not (1 <= int(port) <= 65535):
            raise ValueError(f"port must be in 1..65535, got {port}")
        clean_transport = str(transport or "tcp").strip().lower()
        with self._lock:
            self.threads_cut += 1
        return f"{clean_transport}://{clean_host}:{int(port)}"

    def die_payload(self, data: Any, topic: str = "clothos.sync", include_crc: bool = True) -> bytes:
        """Frame payload cleanly (`V3` appends a 4-byte CRC32 integrity trailer)."""
        with self._lock:
            self.threads_cut += 1
        serialized = json.dumps(data, separators=(",", ":"), sort_keys=True).encode("utf-8")
        topic_bytes = topic.encode("utf-8")
        pitch = PROTOCOL_PITCH_V3 if include_crc else PROTOCOL_PITCH_V2
        header = struct.pack("!4sHH", MAGIC_HEADER, pitch, len(topic_bytes))
        body = header + topic_bytes + serialized
        if include_crc:
            crc = zlib.crc32(body) & 0xFFFFFFFF
            return body + struct.pack("!I", crc)
        return body

    def verify_and_unwrap(self, raw_frame: bytes) -> Tuple[bool, str, Any]:
        """Verify frame magic, pitch version, bounds, and CRC32 (when V3) before decoding JSON."""
        if len(raw_frame) < 8:
            return False, "", None

        magic, pitch, topic_len = struct.unpack("!4sHH", raw_frame[:8])
        if magic != MAGIC_HEADER or pitch not in (PROTOCOL_PITCH_V2, PROTOCOL_PITCH_V3):
            return False, "", None

        body = raw_frame
        if pitch == PROTOCOL_PITCH_V3:
            if len(raw_frame) < 12:
                return False, "", None
            body = raw_frame[:-4]
            expected_crc = struct.unpack("!I", raw_frame[-4:])[0]
            if (zlib.crc32(body) & 0xFFFFFFFF) != expected_crc:
                logger.warning("TapDie CRC32 mismatch detected (corrupted/tampered frame)")
                return False, "", None

        topic_end = 8 + topic_len
        if topic_end > len(body):
            return False, "", None

        topic = body[8:topic_end].decode("utf-8", errors="replace")
        try:
            parsed = json.loads(body[topic_end:].decode("utf-8"))
            return True, topic, parsed
        except Exception as exc:
            logger.error("TapDie JSON decode failure: %s", exc)
            return False, topic, None

    def get_status(self) -> Dict[str, Any]:
        with self._lock:
            return {"threads_cut": self.threads_cut}

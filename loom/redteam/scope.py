"""Scope enforcement for the red-team rehearsal harness.

A run only happens against targets an operator has explicitly listed *and*
acknowledged. Public addresses are refused unless the scope says otherwise, and
the acknowledgement name is written into every audit record.

This module holds no payloads and performs no network I/O.
"""

from __future__ import annotations

import ipaddress
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, List, Tuple

PRIVATE_NETWORKS = (
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
)


class ScopeError(PermissionError):
    """Raised when a target is outside the acknowledged lab scope."""


@dataclass(frozen=True)
class Scope:
    name: str
    cidrs: Tuple[str, ...]
    acknowledged_by: str
    allow_public: bool = False

    @staticmethod
    def load(path: str | Path) -> "Scope":
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        return Scope(
            name=str(data.get("name", "")),
            cidrs=tuple(str(item) for item in data.get("cidrs", [])),
            acknowledged_by=str(data.get("acknowledged_by", "")),
            allow_public=bool(data.get("allow_public", False)),
        )

    def validate(self) -> None:
        if not self.name:
            raise ScopeError("scope needs a name")
        if not self.cidrs:
            raise ScopeError("scope has no cidrs; refusing to run against nothing")
        if not self.acknowledged_by.strip():
            raise ScopeError(
                "scope needs 'acknowledged_by': a named operator confirming they own "
                "or are authorised to test these networks"
            )
        for cidr in self.cidrs:
            try:
                network = ipaddress.ip_network(cidr, strict=False)
            except ValueError as exc:
                raise ScopeError(f"invalid cidr '{cidr}': {exc}") from exc
            if not self.allow_public and not self._is_private(network):
                raise ScopeError(
                    f"'{cidr}' is not a private range. Set allow_public=true only for "
                    "networks you are contracted to test."
                )

    def networks(self) -> List[ipaddress._BaseNetwork]:
        return [ipaddress.ip_network(cidr, strict=False) for cidr in self.cidrs]

    def contains(self, target: str) -> bool:
        address = ipaddress.ip_address(target)
        if not self.allow_public and not any(address in net for net in PRIVATE_NETWORKS):
            return False
        return any(address in net for net in self.networks())

    def require(self, target: str) -> ipaddress._BaseAddress:
        """Returns the parsed address or raises; call this before every connection."""
        try:
            address = ipaddress.ip_address(target)
        except ValueError as exc:
            raise ScopeError(f"'{target}' is not an IP address") from exc
        if not self.contains(target):
            raise ScopeError(f"{target} is outside scope '{self.name}'")
        return address

    @staticmethod
    def _is_private(network: ipaddress._BaseNetwork) -> bool:
        return any(
            network.subnet_of(private) or network == private
            for private in PRIVATE_NETWORKS
            if network.version == private.version
        )


@dataclass
class AuditLog:
    """Append-only JSONL record of everything the harness attempted."""

    path: Path
    run_id: str = ""

    def __post_init__(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def record(self, event: str, **fields: object) -> None:
        payload = {"event": event, "run_id": self.run_id, **fields}
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, sort_keys=True) + "\n")

"""Fix the syntax error in mesh_discovery.py's _broadcast_loop."""
from pathlib import Path

p = Path(r"C:\Users\natsa\Documents\loom-fabric\loom\clothos\distributed\mesh_discovery.py")
text = p.read_text(encoding="utf-8")

old = """    def _broadcast_loop(self):
        while self._running:
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                
                is_off = self.is_disconnected()
                profile = self.get_local_profile() if not is_off else {}
                payload = {
                    "hostname": socket.gethostname(),
                    "timestamp": time.time(),
                    "status": "DISCONNECTED" if is_off else "ONLINE",
                # Check stealth sentry state (zero disruption to user)
                sentry_state = {}
                try:
                    from loom.clothos.stealth_sentry import get_stealth_sentry
                    sentry_state = get_stealth_sentry().evaluate_state()
                except Exception:
                    pass
                "role": os.environ.get("CLOTHOS_ROLE", "auto"),
                "sentry": sentry_state,
                    "bridge_port": 5555,
                    "ollama_port": 11434,
                    "hardware": profile,
                    **self.node_info
                }"""

new = """    def _broadcast_loop(self):
        while self._running:
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)

                is_off = self.is_disconnected()
                profile = self.get_local_profile() if not is_off else {}
                sentry_state: dict = {}
                try:
                    from loom.clothos.stealth_sentry import get_stealth_sentry
                    sentry_state = get_stealth_sentry().evaluate_state()
                except Exception:
                    pass

                payload = {
                    "hostname": socket.gethostname(),
                    "timestamp": time.time(),
                    "status": "DISCONNECTED" if is_off else "ONLINE",
                    "role": os.environ.get("CLOTHOS_ROLE", "auto"),
                    "sentry": sentry_state,
                    "bridge_port": 5555,
                    "ollama_port": 11434,
                    "hardware": profile,
                    **self.node_info,
                }"""

if old not in text:
    print("FAIL: old text not found verbatim")
else:
    text2 = text.replace(old, new)
    p.write_text(text2, encoding="utf-8")
    print("OK: rewrote, byte delta =", len(text2) - len(text))

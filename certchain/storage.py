"""Off-chain private certificate data and issuer key storage."""
import json
from pathlib import Path
from . import crypto

class OffChainStore:
    def __init__(self, path):
        self.path = Path(path)
        self.data = {}
        if self.path.exists():
            try:
                self.data = json.loads(self.path.read_text())
            except json.JSONDecodeError:
                self.data = {}

    def put(self, cert_id, document):
        self.data[cert_id] = document
        self._save()

    def get(self, cert_id):
        value = self.data.get(cert_id)
        return dict(value) if value else None

    def next_cert_id(self):
        return "CERT-2026-{:04d}".format(len(self.data) + 1)

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, indent=2))

def load_or_create_keys(path):
    path = Path(path)
    if path.exists():
        return crypto.load_keys(path)
    private_key, public_key = crypto.generate_keypair()
    crypto.save_keys(path, private_key, public_key)
    return private_key, public_key

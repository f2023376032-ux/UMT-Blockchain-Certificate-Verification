"""Simple educational blockchain with proof-of-work and certificate revocation."""
import hashlib
import json
import time
from pathlib import Path

DIFFICULTY = "0000"

def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

class Block:
    def __init__(self, index, data, previous_hash, nonce=0, timestamp=None, block_hash=None):
        self.index = index
        self.data = data
        self.previous_hash = previous_hash
        self.nonce = nonce
        self.timestamp = timestamp if timestamp is not None else time.time()
        self.hash = block_hash or self.compute_hash()

    def compute_hash(self):
        payload = json.dumps({
            "index": self.index, "data": self.data,
            "previous_hash": self.previous_hash, "nonce": self.nonce,
            "timestamp": self.timestamp
        }, sort_keys=True, separators=(",", ":"))
        return sha256(payload)

    def mine(self):
        while not self.compute_hash().startswith(DIFFICULTY):
            self.nonce += 1
        self.hash = self.compute_hash()

    def to_dict(self):
        return vars(self).copy()

    @staticmethod
    def from_dict(data):
        return Block(data["index"], data["data"], data["previous_hash"],
                     data["nonce"], data["timestamp"], data["hash"])

class CertificateBlockchain:
    def __init__(self, path=None):
        self.path = Path(path) if path else None
        self.chain = []
        if self.path and self.path.exists():
            try:
                self.chain = [Block.from_dict(b) for b in json.loads(self.path.read_text())]
            except (json.JSONDecodeError, KeyError, TypeError):
                self.chain = []
        if not self.chain:
            genesis = Block(0, {"genesis": True, "note": "UMT Certificate Chain"}, "0")
            genesis.mine()
            self.chain = [genesis]
            self.save()

    def save(self):
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps([b.to_dict() for b in self.chain], indent=2))

    def add_transaction(self, transaction):
        tx = dict(transaction)
        tx["timestamp"] = time.strftime("%Y-%m-%d %H:%M:%S")
        block = Block(len(self.chain), tx, self.chain[-1].hash)
        block.mine()
        self.chain.append(block)
        self.save()
        return block

    def latest_record(self, cert_id):
        record = None
        for block in self.chain:
            if isinstance(block.data, dict) and block.data.get("cert_id") == cert_id:
                record = block.data
        return record

    def revoke(self, cert_id):
        record = self.latest_record(cert_id)
        if not record or record.get("status") != "ISSUED":
            return False
        self.add_transaction({
            "cert_id": cert_id, "doc_hash": record["doc_hash"],
            "issuer": record["issuer"], "issue_date": record["issue_date"],
            "status": "REVOKED", "signature": record["signature"],
            "public_key": record["public_key"]
        })
        return True

    def is_valid(self):
        if not self.chain:
            return False
        genesis = self.chain[0]
        if genesis.index != 0 or genesis.previous_hash != "0":
            return False
        if genesis.hash != genesis.compute_hash() or not genesis.hash.startswith(DIFFICULTY):
            return False
        for index in range(1, len(self.chain)):
            current, previous = self.chain[index], self.chain[index - 1]
            if current.index != index or current.previous_hash != previous.hash:
                return False
            if current.hash != current.compute_hash():
                return False
            if not current.hash.startswith(DIFFICULTY):
                return False
        return True

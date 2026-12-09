import tempfile
import unittest
from pathlib import Path

from certchain.blockchain import CertificateBlockchain
from certchain.storage import OffChainStore
from certchain import crypto, service

class CertificateProjectTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.chain = CertificateBlockchain(root / "chain.json")
        self.store = OffChainStore(root / "offchain.json")
        self.private, self.public = crypto.generate_keypair(bits=512, seed=17)

    def tearDown(self):
        self.temp.cleanup()

    def issue(self):
        return service.issue_certificate(
            self.chain, self.store, self.private, self.public,
            {"student_name": "Ahsan Habib", "degree": "BS Artificial Intelligence", "gpa": "3.5"}
        )

    def test_issue_and_verify(self):
        doc = self.issue()
        verdict, _ = service.verify_certificate(self.chain, doc)
        self.assertEqual(verdict, "VALID")

    def test_tamper_detection(self):
        doc = self.issue()
        altered = dict(doc)
        altered["degree"] = "Forged degree"
        verdict, _ = service.verify_certificate(self.chain, altered)
        self.assertEqual(verdict, "TAMPERED")

    def test_revocation(self):
        doc = self.issue()
        self.assertTrue(self.chain.revoke(doc["cert_id"]))
        verdict, _ = service.verify_certificate(self.chain, doc)
        self.assertEqual(verdict, "REVOKED")
        self.assertFalse(self.chain.revoke(doc["cert_id"]))

    def test_unknown_certificate(self):
        verdict, _ = service.verify_certificate(self.chain, {"cert_id": "UNKNOWN"})
        self.assertEqual(verdict, "NOT FOUND")

    def test_chain_tamper_detection(self):
        self.issue()
        self.chain.chain[1].data["doc_hash"] = "changed"
        self.assertFalse(self.chain.is_valid())

    def test_signature_rejects_changed_message(self):
        signature = crypto.sign(self.private, b"original")
        self.assertFalse(crypto.verify(self.public, b"changed", signature))

if __name__ == "__main__":
    unittest.main(verbosity=2)

"""Certificate issuing and verification business logic."""
import json
import time
from .blockchain import sha256
from . import crypto

def canonical(document):
    return json.dumps(document, sort_keys=True, separators=(",", ":"))

def issue_certificate(chain, store, issuer_private, issuer_public, form):
    student_name = form.get("student_name", "").strip()
    degree = form.get("degree", "").strip()
    if not student_name or not degree:
        raise ValueError("Student name and degree are required.")
    cert_id = store.next_cert_id()
    document = {
        "cert_id": cert_id,
        "student_name": student_name,
        "degree": degree,
        "gpa": form.get("gpa", "").strip(),
        "issue_date": time.strftime("%Y-%m-%d"),
        "university": "UMT"
    }
    document_hash = sha256(canonical(document))
    signature = crypto.sign(issuer_private, document_hash.encode())
    chain.add_transaction({
        "cert_id": cert_id, "doc_hash": document_hash,
        "issuer": "UMT Registrar", "issue_date": document["issue_date"],
        "status": "ISSUED", "signature": format(signature, "x"),
        "public_key": {"n": format(issuer_public["n"], "x"), "e": issuer_public["e"]}
    })
    store.put(cert_id, document)
    return document

def verify_certificate(chain, document):
    checks = []
    record = chain.latest_record(document.get("cert_id", ""))
    checks.append(("On-chain certificate record exists", record is not None))
    if record is None:
        return "NOT FOUND", checks

    document_hash = sha256(canonical(document))
    hash_ok = document_hash == record["doc_hash"]
    checks.append(("Document hash matches blockchain record", hash_ok))

    try:
        public_key = {"n": int(record["public_key"]["n"], 16),
                      "e": int(record["public_key"]["e"])}
        signature_ok = crypto.verify(public_key, record["doc_hash"].encode(),
                                      int(record["signature"], 16))
    except (KeyError, TypeError, ValueError):
        signature_ok = False
    checks.append(("Issuer RSA digital signature is valid", signature_ok))
    chain_ok = chain.is_valid()
    checks.append(("Blockchain links, hashes and proof-of-work are valid", chain_ok))
    revoked = record["status"] == "REVOKED"
    checks.append(("Certificate has not been revoked", not revoked))

    if not hash_ok:
        return "TAMPERED", checks
    if revoked:
        return "REVOKED", checks
    return ("VALID" if all(ok for _, ok in checks) else "INVALID"), checks

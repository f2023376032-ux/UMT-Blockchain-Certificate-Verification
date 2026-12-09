#!/usr/bin/env python3
"""UMT Academic Certificate Verification - Phase 2 prototype."""
import html
import json
import os
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from certchain.blockchain import CertificateBlockchain
from certchain.storage import OffChainStore, load_or_create_keys
from certchain import service, qr

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
DATA.mkdir(exist_ok=True)
PORT = int(os.environ.get("PORT", "8000"))

chain = CertificateBlockchain(DATA / "chain.json")
store = OffChainStore(DATA / "offchain.json")
ISSUER_PRIV, ISSUER_PUB = load_or_create_keys(DATA / "issuer_key.json")

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} - UMT CertChain</title><link rel="stylesheet" href="/static/style.css">
</head><body><nav><a href="/">Dashboard</a><a href="/issue">Issue Certificate</a>
<a href="/verify">Verify</a><a href="/revoke">Revoke</a><a href="/chain">Blockchain</a>
</nav><main><h1>{title}</h1>{content}</main></body></html>"""

def render(title, content):
    return PAGE.format(title=html.escape(title), content=content)

def esc(value):
    return html.escape(str(value))

def checks_html(checks):
    return "<ul class='checks'>" + "".join(
        "<li class='{0}'>{1} {2}</li>".format(
            "ok" if ok else "bad", "✔" if ok else "✘", esc(label)
        ) for label, ok in checks
    ) + "</ul>"

def result_page(verdict, checks, extra=""):
    return render("Verification Result",
                  "<p class='badge {0}'>{0}</p>".format(esc(verdict))
                  + checks_html(checks) + extra)

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def send_page(self, body, status=200, content_type="text/html; charset=utf-8"):
        payload = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def form_data(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8")
        parsed = urllib.parse.parse_qs(raw)
        return {key: values[0] for key, values in parsed.items()}

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        route, query = parsed.path, urllib.parse.parse_qs(parsed.query)

        if route == "/static/style.css":
            return self.send_page((BASE / "static" / "style.css").read_text(),
                                  content_type="text/css; charset=utf-8")

        if route == "/":
            issued = sum(1 for b in chain.chain
                         if isinstance(b.data, dict) and b.data.get("status") == "ISSUED")
            revoked = sum(1 for b in chain.chain
                          if isinstance(b.data, dict) and b.data.get("status") == "REVOKED")
            body = """<div class='stats'>
            <div><b>{}</b><span>Blocks</span></div>
            <div><b>{}</b><span>Issued records</span></div>
            <div><b>{}</b><span>Revoked records</span></div>
            <div><b>{}</b><span>Chain integrity</span></div></div>
            <p class='muted'>Permissioned-style academic certificate blockchain prototype.
            Personal student details remain in the university's off-chain store.</p>""".format(
                len(chain.chain), issued, revoked, "VALID" if chain.is_valid() else "INVALID")
            return self.send_page(render("Dashboard", body))

        if route == "/issue":
            body = """<form method="post" class="card">
            <label>Student name<input name="student_name" required></label>
            <label>Degree<input name="degree" required></label>
            <label>GPA (optional)<input name="gpa"></label>
            <button type="submit">Issue and mine block</button></form>"""
            return self.send_page(render("Issue Certificate", body))

        if route == "/verify":
            cert_id = query.get("autoid", [""])[0]
            body = """<form method="post" class="card">
            <label>Certificate ID<input name="cert_id" value="{}"
            placeholder="CERT-2026-0001"></label>
            <p class="muted">Or paste certificate JSON below.</p>
            <label>Certificate JSON<textarea name="json" rows="8"></textarea></label>
            <button type="submit">Verify certificate</button></form>""".format(esc(cert_id))
            return self.send_page(render("Verify a Certificate", body))

        if route == "/revoke":
            body = """<form method="post" class="card"><label>Certificate ID
            <input name="cert_id" required></label>
            <button type="submit">Revoke certificate</button></form>"""
            return self.send_page(render("Revoke Certificate", body))

        if route == "/chain":
            rows = "".join(
                "<tr><td>{}</td><td>{}</td><td>{}</td><td class='hash'>{}</td>"
                "<td>{}</td><td class='hash'>{}</td></tr>".format(
                    b.index, esc(b.data.get("cert_id", "GENESIS")),
                    esc(b.data.get("status", "-")), esc(b.previous_hash[:18]),
                    b.nonce, esc(b.hash[:18])
                ) for b in chain.chain
            )
            body = ("<table><tr><th>#</th><th>Certificate ID</th><th>Status</th>"
                    "<th>Previous hash</th><th>Nonce</th><th>Block hash</th></tr>"
                    + rows + "</table>")
            return self.send_page(render("Blockchain Explorer", body))

        if route == "/api/chain":
            return self.send_page(json.dumps([b.to_dict() for b in chain.chain], indent=2),
                                  content_type="application/json")
        if route == "/api/cert":
            doc = store.get(query.get("id", [""])[0])
            if doc is None:
                return self.send_page(json.dumps({"error": "Certificate not found"}),
                                      404, "application/json")
            return self.send_page(json.dumps(doc, indent=2), content_type="application/json")

        if route == "/demo/tamper":
            cert_id = query.get("id", [""])[0]
            doc = store.get(cert_id)
            if doc is None:
                return self.send_page(render("Demo", "<p>Certificate not found.</p>"))
            doc["degree"] += " (FORGED)"
            store.put(cert_id, doc)
            return self.send_page(render("Tamper Demonstration",
                "<p class='warn'>The off-chain degree was changed. Verify this certificate "
                "again to see the hash mismatch.</p><a class='btn' href='/verify'>Verify</a>"))
        return self.send_page(render("404", "<p>Page not found.</p>"), 404)

    def do_POST(self):
        route = urllib.parse.urlparse(self.path).path
        form = self.form_data()

        if route == "/issue":
            try:
                doc = service.issue_certificate(chain, store, ISSUER_PRIV, ISSUER_PUB, form)
            except ValueError as exc:
                return self.send_page(render("Error", "<p>{}</p>".format(esc(exc))), 400)
            verify_url = "http://localhost:{}/verify?autoid={}".format(PORT, doc["cert_id"])
            qr_markup = qr.qr_html(verify_url)
            body = ("<div class='card center'><p>Certificate <b>{}</b> issued "
                    "and recorded in block #{}.</p>{}<p>Scan the QR code or enter "
                    "the certificate ID to verify.</p><p><a class='btn' "
                    "href='/api/cert?id={}'>View certificate JSON</a></p></div>").format(
                        esc(doc["cert_id"]), len(chain.chain)-1, qr_markup, esc(doc["cert_id"]))
            return self.send_page(render("Certificate Issued", body))

        if route == "/verify":
            if form.get("json", "").strip():
                try:
                    doc = json.loads(form["json"])
                except json.JSONDecodeError:
                    return self.send_page(render("Error", "<p>Invalid JSON.</p>"), 400)
            else:
                doc = store.get(form.get("cert_id", "").strip())
            if doc is None:
                return self.send_page(result_page("NOT FOUND",
                    [("Certificate record exists", False)]))
            verdict, checks = service.verify_certificate(chain, doc)
            extra = ""
            if verdict == "VALID":
                extra = ("<p><a class='btn danger' href='/demo/tamper?id={}'>"
                         "Demonstrate certificate tampering</a></p>").format(esc(doc["cert_id"]))
            return self.send_page(result_page(verdict, checks, extra))

        if route == "/revoke":
            cert_id = form.get("cert_id", "").strip()
            if chain.revoke(cert_id):
                body = "<p>Certificate <b>{}</b> has been revoked.</p>".format(esc(cert_id))
            else:
                body = "<p class='warn'>Cannot revoke: certificate not found or already revoked.</p>"
            return self.send_page(render("Revocation Result", body))

        return self.send_page(render("404", "<p>Not found.</p>"), 404)

def main():
    print("UMT Academic Certificate Verification")
    print("Open http://localhost:{} in your browser.".format(PORT))
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()

if __name__ == "__main__":
    main()

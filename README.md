# UMT Academic Certificate Verification using Blockchain

**Team:** Ahsan Habib (F2023376032), Ali Hamza (F2023376035)  
**Course:** Blockchain Technology and Applications, UMT

## Project objective
This Phase 2 prototype demonstrates how a university can issue tamper-evident digital academic certificates and allow employers or other institutions to verify them.

## Features
- Issue certificates with a unique certificate ID.
- Hash certificate data using SHA-256 and sign the hash using an educational RSA implementation.
- Store certificate hash, issuer, date, status, signature and public key on the blockchain.
- Keep student name, degree and GPA in an off-chain JSON store.
- Verify certificates and return `VALID`, `REVOKED`, `TAMPERED`, `INVALID` or `NOT FOUND`.
- Revoke a certificate by appending a new blockchain record.
- Generate a QR code for the verification page.
- Demonstrate tampering and inspect blockchain blocks.

## Requirements
- Python 3.10 or newer (recommended).
- PyCharm Community or Professional.
- Internet is needed only to install the optional QR dependency.

## Run in PyCharm
1. Extract the ZIP file.
2. Open the `certificate-blockchain` folder in PyCharm.
3. Configure a Python 3.10+ interpreter: **File → Settings → Project → Python Interpreter**.
4. Open the PyCharm Terminal and run:

   ```bash
   python -m pip install -r requirements.txt
   ```

5. Right-click `app.py` and choose **Run 'app'**, or run:

   ```bash
   python app.py
   ```

6. Open `http://localhost:8000` in your browser.

The application creates the `data` folder and its JSON files automatically on first run.

## Demo workflow
1. Open **Issue Certificate** and enter a student name and degree.
2. Note the generated certificate ID and scan the QR code.
3. Open **Verify**, enter the certificate ID, and confirm the `VALID` result.
4. Use the tamper demonstration link and verify again; the result should be `TAMPERED`.
5. Issue another certificate, open **Revoke**, and revoke it. Verification should return `REVOKED`.
6. Open **Blockchain** to inspect the blocks.

## Run tests
In the PyCharm terminal:

```bash
python -m unittest discover -s tests -v
```

## Project structure
```text
certificate-blockchain/
├── app.py
├── requirements.txt
├── README.md
├── certchain/
│   ├── __init__.py
│   ├── crypto.py
│   ├── blockchain.py
│   ├── storage.py
│   ├── service.py
│   └── qr.py
├── static/
│   └── style.css
├── tests/
│   ├── __init__.py
│   └── test_certchain.py
└── data/                 # created automatically at runtime
```

## On-chain vs off-chain data
| On-chain | Off-chain |
|---|---|
| Certificate ID | Student name |
| SHA-256 document hash | Degree |
| Issuer and issue date | GPA |
| Status and RSA signature | Full certificate document |

## Architecture and workflow
**Issue:** University registrar → certificate form → canonical JSON → SHA-256 hash → RSA signature → proof-of-work block → QR verification link.

**Verify:** Certificate ID/document → retrieve blockchain record → recompute document hash → verify RSA signature → validate chain → check revocation status → verdict.

**Participants:** UMT Registrar (issuer), students (certificate holders), employers/universities (verifiers). The prototype models a permissioned system; only the registrar-facing application issues or revokes records.

## Important academic prototype limitations
This is a classroom demonstration, not a production credential platform. The included textbook RSA implementation and 512-bit default key size are educational only and must not protect real credentials. Production systems should use a maintained cryptographic library, modern key sizes and secure key storage. The proof-of-work chain is a single-machine simulation, not a distributed multi-validator blockchain. The off-chain JSON file is local storage and is not a hardened database. QR codes contain a local verification URL; they work on the same machine/network where the app is reachable.

## Public GitHub repository
Repository: https://github.com/f2023376032-ux/UMT-Blockchain-Certificate-Verification

The repository is public, so the instructor can view and download its contents
without being added as a collaborator. Share the repository URL in the LMS and
in the final project report.

## Demonstration screenshots
The `screenshots/` directory contains screenshots of the dashboard, certificate
issuance and QR code, successful verification, tampering detection, revocation,
blockchain explorer, PyCharm execution, and GitHub upload.

## Test note
The unit-test fixture uses a 512-bit educational RSA key so the complete
SHA-256 integer fits within the RSA modulus used by this simplified textbook
RSA demonstration. This does not make the implementation suitable for
production security.


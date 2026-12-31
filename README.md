# elsterctl

Command-line interface for transmitting messages and tax filings to
German tax offices via ELSTER (ERiC).

`elsterctl` is a Unix-style CLI designed for programmatic communication
with ELSTER, with a focus on automation, integration, and cross-border
e-commerce workflows.

The scope of `elsterctl` is limited to German tax offices and the German
ELSTER tax portal.

---

## Terminology

Use the following terms consistently across code, comments, and
documentation:

- Use `German tax office` / `German tax offices`.
- Do not use `tax authority` / `tax authorities`.
- Keep references scoped to German tax offices and the German ELSTER
  tax portal.

For maintainers, see `docs/writing-style.md`.

---

## Features

- Send "other messages" (Sonstige Nachrichten) to German tax offices
- Validate message XML without sending ("check", hints, release-date check)
- Write ERiC's transfer protocol PDF (`--pdf`)
- JSON output for scripts and automation (`--json`)
- Submit VAT advance returns (Umsatzsteuer-Voranmeldung)
- Submit VAT annual returns (Umsatzsteuer-Jahreserklärung)
- Submit address changes
- Attach documents to submissions
- Scriptable and automation-friendly
- Designed for service providers and technical users

---

## Installation

### Quick Start

Option A (fresh clone):

```bash
git clone <your-repo-url> elsterctl && cd elsterctl
python3 -m venv .venv && source .venv/bin/activate
python -m pip install -U pip && python -m pip install -e .
source scripts/use-local-eric.sh && elsterctl --help
```

If ERiC is not extracted yet, follow the full steps below first.

Option B (already cloned repository):

```bash
cd elsterctl
source .venv/bin/activate || (python3 -m venv .venv && source .venv/bin/activate)
python -m pip install -U pip && python -m pip install -e .
source scripts/use-local-eric.sh && elsterctl --help
```

### Prerequisites

- Python 3.11+
- ERiC package (from official ELSTER distribution; Release 43 or newer)
- macOS or Linux

### 1) Clone and set up Python environment

```bash
git clone <your-repo-url> elsterctl
cd elsterctl
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -e .
cp .env.example .env
```

`elsterctl` auto-loads local `.env` values via `python-dotenv`.

### 2) Place and extract ERiC package locally

This repository uses a local, non-versioned ERiC area:

- `vendor/eric/inbox/` for downloaded archives
- `vendor/eric/runtime/` for extracted runtime files

Copy the package archive and extract it:

```bash
cp ~/Downloads/eric_43_*.zip vendor/eric/inbox/
unzip vendor/eric/inbox/eric_43_*.zip -d vendor/eric/runtime/
```

### 3) Configure ERiC library path

`elsterctl` loads ERiC via `ctypes` and requires the environment variable
`ELSTER_ERIC_LIB` to point to the ERiC dynamic library (`.dylib` on macOS,
`.so` on Linux).

Manual examples:

```bash
# macOS
export ELSTER_ERIC_LIB="$(pwd)/vendor/eric/runtime/path/to/libericapi.dylib"

# Linux
export ELSTER_ERIC_LIB="$(pwd)/vendor/eric/runtime/ERiC-43.3.2.0/Linux-x86_64/lib/libericapi.so"
```

Auto-detect helper script:

```bash
source scripts/use-local-eric.sh
```

Or put the same path in `.env` as `ELSTER_ERIC_LIB=...`.

On macOS, you may need to allow access to ERiC `.dylib` files after extraction:

```bash
xattr -d com.apple.quarantine vendor/eric/runtime/**/*.dylib
```

### 4) Verify setup

```bash
elsterctl --help
python -m pytest -q
```

If no `.dylib`/`.so` is found, verify that the ERiC archive was extracted under
`vendor/eric/runtime/` and contains the ERiC shared library.

For additional macOS notes, see `docs/eric-macos-install.md`.

### Troubleshooting

- `No ERiC .dylib/.so found under: vendor/eric/runtime`
  - Ensure the archive was extracted into `vendor/eric/runtime/`.
  - Check available libraries: `find vendor/eric/runtime -type f \( -name "*.dylib" -o -name "*.so" \)`.

- `Environment variable ELSTER_ERIC_LIB is not set`
  - Run `source scripts/use-local-eric.sh` in the current shell.
  - Or export manually with the absolute library path.

- `Failed to load ERiC library`
  - Verify the path points to a real file and not a directory.
  - Ensure dependent ERiC libraries are present in the same runtime tree.

- macOS blocks library loading (Gatekeeper)
  - Open System Settings and allow execution for the blocked binary if prompted.
  - Remove quarantine attributes from extracted ERiC runtime files:
    `xattr -dr com.apple.quarantine vendor/eric/runtime/ERiC-43.3.2.0`
  - Re-run `source scripts/use-local-eric.sh` and then `elsterctl --help`.

---

## Command Structure

    elsterctl [global-options] <resource> <action> [options]

  Global options:

  - `--transfer-mode [prod|test]` --- force global transfer mode
  - `--test-transfer-mode` --- enable test transfer mode globally
  - Precedence: `--transfer-mode` overrides `--test-transfer-mode`
  - `ELSTERCTL_FORCE_TEST_MODE=1` --- block any production mode execution

Test-only safeguard example:

```bash
export ELSTERCTL_FORCE_TEST_MODE=1
elsterctl --transfer-mode test show-config
```

Primary resources:

- `message` --- communication with German tax offices
- `address` --- taxpayer address updates
- `vat` --- VAT filings
- `transfer` --- submission tracking and receipts
- `auth` --- authentication and certificates
- `config` --- local configuration

---

## Commands

### Message Transmission

Send general messages (including attachments) to German tax offices.

```bash
export ELSTER_CERT_PIN='<certificate-pin>'

elsterctl message create-template \
  --output ./message.xml \
  --hersteller-id <your-hersteller-id> \
  --subject "Test message" \
  --body "Hello from elsterctl"

elsterctl --transfer-mode test --certificate /path/to/certificate.pfx \
  message send \
  --xml ./message.xml \
  --data-type-version SonstigeNachrichten_22
```

`create-template` writes a TransferHeader + Nutzdaten skeleton in the
"ElsterNachricht" procedure for the `SonstigeNachrichten` data type.
Adjust `<Empfaenger id="F">` (four-digit Finanzamtsnummer, see
`data/finanzaemter.csv`) and `<HerstellerID>` before sending.

For "Sonstige Nachrichten" the data type version comes from the ELSTER
Datenartversionmatrix (`Verfahren=ElsterNachricht`,
`DatenArt=SonstigeNachrichten`, current version `22`). `TH11` is only
the TransferHeader version and is not a data type version.

`message send` options:

- `--validate/--no-validate` --- validate before sending (default: on)
- `--pdf <path>` --- write ERiC's "Übertragungsprotokoll" PDF for your
  records. ERiC creates it only after the ELSTER acceptance server
  accepted the data (step 5 of ERiC processing, flag `ERIC_DRUCKE`
  plus an `eric_druck_parameter_t` pointing to the file).
- `--json` --- print one JSON object (`result_code`, `transfer_ticket`,
  `pdf_path`, `pdf_written`, `eric_response_xml`,
  `server_response_xml`) instead of human-readable text

Test transfer mode requires a `<Testmerker>` element in the XML transfer
header; `elsterctl` refuses to run test mode without one.

Examples:

```bash
elsterctl --test-transfer-mode message send \
  --xml ./message.xml \
  --certificate /path/to/certificate.pfx \
  --data-type-version SonstigeNachrichten_22

elsterctl --transfer-mode prod --test-transfer-mode message send \
  --xml ./message.xml \
  --certificate /path/to/certificate.pfx \
  --data-type-version SonstigeNachrichten_22

elsterctl --transfer-mode test --certificate /path/to/certificate.pfx \
  message send \
  --xml ./message.xml \
  --data-type-version SonstigeNachrichten_22 \
  --pdf ./protokoll.pdf \
  --json
```

The ERiC processing flags used by `elsterctl`:

- `ERIC_VALIDIERE` (1 << 1) --- default validation before sending
- `ERIC_SENDE` (1 << 2) --- always set for `message send`
- `ERIC_DRUCKE` (1 << 5) --- set by `--pdf`
- `ERIC_PRUEFE_HINWEISE` (1 << 7) --- `--hinweise` on `message check`
- `ERIC_VALIDIERE_OHNE_FREIGABEDATUM` (1 << 8) ---
  `--ohne-freigabedatum` on `message check`

### Message Validation (no transfer)

Validate an XML without sending it to ELSTER:

```bash
elsterctl message check \
  --xml ./message.xml \
  --data-type-version SonstigeNachrichten_22 \
  --hinweise
```

Options:

- `--hinweise/--no-hinweise` --- run the ERiC hint check
  (`ERIC_PRUEFE_HINWEISE`). ERiC only permits this in validation-only
  use cases and rejects it together with a send (`result_code`
  610001218).
- `--ohne-freigabedatum` --- validate without the release-date check
  (`ERIC_VALIDIERE_OHNE_FREIGABEDATUM`), e.g. for forms of a future
  assessment period that is not released yet. Cannot be combined with
  a send.
- `--json` --- print `{"result_code": ..., "eric_response_xml": ...}`

No certificate is required for `message check` (ERiC expects a NULL
crypto parameter without a send).

Other message commands:

```bash
elsterctl message fetch-inbox --limit 50 --unread-only
```

---

### Address Update

Submit a change of address.

```bash
elsterctl address update \
  --tax-number <tax-number> \
  --street "<street>" \
  --postal-code <postal-code> \
  --city "<city>" \
  --country <country-code>
```

---

### VAT Advance Return (UStVA)

Submit VAT advance filings.

```bash
elsterctl vat submit-advance \
  --tax-number <tax-number> \
  --period <YYYY-MM> \
  --data <file>
```

Supported input formats may include XML or JSON (implementation
dependent).

---

### VAT Annual Return

Submit VAT annual declarations.

```bash
elsterctl vat submit-annual \
  --tax-number <tax-number> \
  --year <YYYY> \
  --data <file>
```

---

### Authentication

Manage ELSTER certificates and authentication.

```bash
elsterctl auth login
elsterctl auth certificate import <file>
```

---

### Transfer Management

Track submissions and retrieve receipts.

```bash
elsterctl transfer status <ticket>
elsterctl transfer download-receipt <ticket>
```

---

### Configuration

Manage local settings.

```bash
elsterctl config set <key> <value>
elsterctl config show
elsterctl --transfer-mode test show-config
elsterctl --transfer-mode test show-config --json
```

---

## Exit Codes

  Code   Meaning
  ------ ----------------------
  0      Success
  1      General error
  2      Validation error
  3      Transmission failed
  4      Authentication error

*(subject to change)*

---

## Roadmap

- **V1** --- Message transmission with attachments
- **V1.1** --- Address change submission
- **V2** --- VAT advance returns
- **V3** --- VAT annual returns
- Future --- background processing, retries, batch workflows

---

## Target Users

- Developers automating ELSTER workflows
- Tax service providers
- Cross-border e-commerce operators
- Technical operators managing German tax submissions

---

## Disclaimer

This project is not affiliated with or endorsed by German tax
authorities.

---

## License

*(Choose a license --- e.g. MIT, Apache-2.0, etc.)*

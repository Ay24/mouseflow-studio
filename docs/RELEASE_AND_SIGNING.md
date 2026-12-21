# Automated Code Signing & Release Pipeline

MouseFlow Studio uses a three-stage, fail-closed GitHub Actions pipeline (`.github/workflows/release.yml`) to build, code-sign, verify, checksum, and publish Windows releases:

1. **Build & Test (`build`)** — Runs unit tests, builds `dist/MouseFlowStudio/MouseFlowStudio.exe` via `build_exe.ps1`, and uploads the unsigned distribution as a workflow artifact (`contents: read` only).
2. **Code Sign & Verify (`sign-and-verify`)** — Signs `MouseFlowStudio.exe` using either **SignPath Foundation** (primary, free for eligible open-source projects) or a **Trusted OV Code Signing Certificate (`.pfx`)**, applies an RFC 3161 SHA-256 timestamp, and verifies the Authenticode signature (`scripts/verify_signature.ps1`) before packaging `MouseFlowStudio-win64.zip` and generating SHA-256 checksums (`scripts/package_release.ps1`).
3. **Publish Release (`publish-release`)** — Runs only on `v*` tags after `sign-and-verify` succeeds, re-verifies the signature and SHA-256 hashes, and publishes `MouseFlowStudio.exe`, `MouseFlowStudio-win64.zip`, `.sha256` files, `SHA256SUMS.txt`, and auto-generated release notes to GitHub Releases.

> **Fail-closed guarantee:** If signing credentials are missing or Authenticode verification fails, the workflow aborts and will **never** publish an unsigned binary labelled as signed.

---

## Option A: SignPath Foundation Setup (Recommended for Open Source)

SignPath Foundation provides free Authenticode code signing for eligible open-source projects.

1. **Apply & onboard your repository** at [SignPath Foundation](https://signpath.io/product/signpath-foundation) and link your GitHub repository (`Ay24/mouseflow-studio`).
2. **Create a SignPath Project & Artifact Configuration**:
   - Artifact name / build artifact: `mouseflow-studio-unsigned`
   - Signable file inside the artifact: `MouseFlowStudio.exe`
   - Signing policy: `release-signing` (with RFC 3161 SHA-256 timestamping enabled).
3. **Add the following GitHub Repository Secrets** (**Settings → Secrets and variables → Actions**):

| Secret Name | Required | Description |
| --- | --- | --- |
| `SIGNPATH_API_TOKEN` | Yes | API token for your SignPath CI user |
| `SIGNPATH_ORGANIZATION_ID` | Yes | Your SignPath Organization ID (UUID) |
| `SIGNPATH_PROJECT_SLUG` | Yes | SignPath Project slug (e.g. `mouseflow-studio`) |
| `SIGNPATH_SIGNING_POLICY_SLUG` | Yes | SignPath Signing Policy slug (e.g. `release-signing`) |
| `SIGNPATH_ARTIFACT_CONFIGURATION_SLUG` | Optional | Artifact Configuration slug if not using the project default |

---

## Option B: Trusted OV Code Signing Certificate (`.pfx`)

If you hold a commercial OV/EV Code Signing Certificate exported as a `.pfx`:

1. Base64-encode your `.pfx` file locally (never commit it to Git):
   ```powershell
   [Convert]::ToBase64String([IO.File]::ReadAllBytes(".\my-codesign-cert.pfx")) | Set-Clipboard
   ```
2. **Add the following GitHub Repository Secrets**:

| Secret Name | Required | Description |
| --- | --- | --- |
| `WINDOWS_CERT_PFX_BASE64` | Yes | Base64-encoded `.pfx` certificate |
| `WINDOWS_CERT_PASSWORD` | Yes | Password protecting the `.pfx` file |
| `WINDOWS_TIMESTAMP_URL` | Optional | RFC 3161 SHA-256 TSA URL (defaults to `http://timestamp.digicert.com`) |

---

## Triggering a Release

Push an annotated or lightweight version tag matching `v*`:

```bash
git tag v2.1.0
git push origin v2.1.0
```

GitHub Actions will automatically build, sign, verify, checksum, and publish the release to **GitHub Releases**.

---

## Verifying Released Artifacts

### 1. Verify the Authenticode Signature (PowerShell)

```powershell
$sig = Get-AuthenticodeSignature .\MouseFlowStudio.exe
$sig | Format-List Status, StatusMessage, SignerCertificate, TimeStamperCertificate
```

Confirm that `Status` is `Valid` and `TimeStamperCertificate` is populated. If the Windows SDK `signtool.exe` is installed, you can also run:

```powershell
signtool verify /pa /v .\MouseFlowStudio.exe
```

### 2. Verify SHA-256 Checksums (PowerShell)

Compare the output of `Get-FileHash` against `MouseFlowStudio.exe.sha256`, `MouseFlowStudio-win64.zip.sha256`, or `SHA256SUMS.txt` from the GitHub Release:

```powershell
Get-FileHash .\MouseFlowStudio.exe -Algorithm SHA256
Get-FileHash .\MouseFlowStudio-win64.zip -Algorithm SHA256
```

# 2026-12-01-uv-min-version

Fixes a high-severity security issue: the role installs Python packages with a uv version that trusts a root certificate affected by the eMudhra key compromise.

## 🎯 Problem

An attacker who has a compromised eMudhra key and can intercept a server's traffic can impersonate the Python package index while the role installs MiaRec Web. The role installs packages as root, so a malicious package could take over the server.

---

## 👀 What changes for users

* The role replaces a uv older than 0.13.5 with 0.13.10. The new `miarecweb_uv_min_version` variable sets the minimum.
* The role keeps a uv that meets the minimum. Before, it replaced any version other than `uv_version`, even a newer one. To upgrade a uv that meets the minimum, raise both variables.
* The play fails if `uv_version` is lower than the minimum.

---

## 🐛 Bug details

* **Severity**: high. The impact is critical, but an attacker needs both a compromised key and control of the network path during a package download. Package installation runs for each new MiaRec Web release.
* **Symptom**: none visible. uv accepts the forged certificate.
* **Exposure**: the role has installed packages with uv since #16, merged on 2026-01-07. Its default version was 0.9.22. Workaround: set `uv_version` to 0.13.5 or later.

---

## 💥 Impact

* **Who is affected**: servers with uv older than 0.13.5 in `uv_install_dir`, and playbooks that set `uv_version` lower than 0.13.5. Remove or raise that setting before you deploy.
* **Who is not affected**: servers that already have uv 0.13.5 or later, because the role keeps that version. The playbook must still meet the `uv_version` requirement.
* **Conditions**: `miarecweb_install_uv` must be `true`, the default. Otherwise, the role doesn't check or upgrade uv.

---

## 🔧 Implementation notes

* uv 0.13.4 removes the affected root ([GHSA-hq85-5cpj-mr62](https://github.com/astral-sh/uv/security/advisories/GHSA-hq85-5cpj-mr62)). The minimum is 0.13.5 because that version [also rejects certificate chains that contain the compromised keys](https://github.com/astral-sh/uv/pull/22777).
* This PR doesn't update operating system certificates, or pip and certifi in existing Python environments.

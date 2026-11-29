# 2026-11-29-local-tarball

Lets the role install a MiaRec Web build that isn't published yet, so a package can be tested with the real installation procedure before its release.

## 🎯 Problem

The role installs MiaRec Web only from the download bucket. A package that can't be installed or started is therefore found after it is published, when the role's tests or a deployment pick it up.

The MiaRec Web repository needs to run this role's own test against a freshly built package, before the package is uploaded.

---

## 👀 What changes for users

Operators can set `miarecweb_local_tarball` to the path of a MiaRec Web source package on the machine that runs Ansible. The role copies that file to the server and installs it. It doesn't download anything from the bucket.

Without the variable, the role downloads the package as before.

---

## 💥 Impact

* **Who is affected**: only playbooks that set `miarecweb_local_tarball`.
* **Who is not affected**: every existing deployment. The variable is empty by default, and the download step is unchanged.
* **Conditions**: `miarecweb_version` must be the version of the package in the file. The file itself can have any name. The role stops with a message that says so when the two don't match.

---

## 🔧 Implementation notes

* The package unpacks to a directory named after its version. The role checks for that directory after it unpacks the package, for a downloaded package as well as a local one.
* Only the `default` Molecule scenario takes a local package, through `MOLECULE_MIARECWEB_LOCAL_TARBALL`. The other scenarios keep installing a published release.

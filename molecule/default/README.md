# Molecule test this role

Run Molecule test
```
uv run molecule test
```

Run test with variable example
```
MOLECULE_DISTRO=rockylinux9 MOLECULE_MIARECWEB_VERSION=2026.1.11.210+g63303e2 uv run molecule test
```

Run test with a source package that isn't published
```
MOLECULE_MIARECWEB_VERSION=2026.11.3.42+g1a2b3c4 \
MOLECULE_MIARECWEB_LOCAL_TARBALL=/path/to/dist/miarecweb-2026.11.3.42+g1a2b3c4.tar.gz \
uv run molecule test
```

## Variables
 - `MOLECULE_DISTRO` OS of docker container to test, default `ubuntu2404`
    List of tested distros
    - `ubuntu2204`
    - `ubuntu2404`
    - `rockylinux9`
    - `rhel9`
 - `MOLECULE_MIARECWEB_VERSION` defines variable `miarecweb_version`, default `2026.1.11.210+g63303e2`
 - `MOLECULE_MIARECWEB_LOCAL_TARBALL` defines variable `miarecweb_local_tarball`: the absolute path of a
   miarecweb source package on this machine to install in place of the published one, default empty.
   Set `MOLECULE_MIARECWEB_VERSION` to the version in the file name.
 - `MOLECULE_MIARECWEB_SECRET` defines variable `miarecweb_secret`, default `secret`
 - `MOLECULE_ANSIBLE_VERBOSITY` set verbosity for ansible run, like running "ansible -vvv", values 0-3, default 0

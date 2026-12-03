# ansible-miarecweb
![CI](https://github.com/miarec/ansible-role-miarecweb/actions/workflows/ci.yml/badge.svg?event=push)
Ansible role for installing of MiaRecWeb app.


Role Variables
--------------

- `miarecweb_version`: The version of miarecweb files to install
- `miarecweb_local_tarball`: Path on the Ansible controller of a miarecweb source package to install (default: empty). When set, the role copies this file to the host and doesn't download the package. The file can have any name, but `miarecweb_version` must be the version of the package in it. Use it to install a build that isn't published.
- `miarecweb_upgrade_db`: Option to upgrade database layout during installation (default: yes). This option is useful when multiple web application servers are deployed behind load balancer. When upgrading many web servers, it is enough to run database layout only once. But it is ok to run it multiple times as well.
- `miarecweb_install_apache`: Option to configure apache (default: yes). When using decoupled architecture, set this option to 'yes' for web hosts, and to 'no' for celery worker hosts.
- `miarecweb_install_celeryd`: Option to install celery worker (default: yes). When using decoupled architecture, set this option to 'no' for web hosts, and to 'yes' for celery worker hosts.
- `miarecweb_install_celerybeat`: Option to install celery beat schedulear (default: yes). There should be only one celery beat instance in a cluster. When using multi-server architecture, you need to enable celery beat only on a single host.
- `stop_apache_on_alembic_upgrade`: Stop the apache service before the database layout upgrade, but only if an alembic upgrade is actually required (default: no).
- `stop_celeryd_on_alembic_upgrade`: Stop the celery worker service before the database layout upgrade, but only if an alembic upgrade is actually required (default: no).
- `stop_celerybeat_on_alembic_upgrade`: Stop the celery beat service before the database layout upgrade, but only if an alembic upgrade is actually required (default: no).
- `miarecweb_celery_worker_proc_alive_timeout`: The number of seconds the celery worker waits for a new child process to start before it kills the child (default: 60). Celery's own default, 4 seconds, is too short for MiaRecWeb: the worker stops processing tasks after it recycles its child processes. This value overrides `celery.worker_proc_alive_timeout` in the INI file.
- `miarecweb_db_host`: The PostgreSQL host (default: 127.0.0.1)
- `miarecweb_db_port`: The PostgreSQL port (default: 5432)
- `miarecweb_db_name`: The PostgreSQL database name (default: miarecdb)
- `miarecweb_db_user`: The ostgreSQL database user (default: miarec)
- `miarecweb_db_password`: The PostgreSQL database password (default: password)
- `miarecweb_redis_host`: The Redis host (default: 127.0.0.1)
- `miarecweb_redis_port`: The Redis port (default: 6379)
- `python_version`: The python version to install miarecweb. Caution! The python should be installed in advance
- `python_install_dir`: The location of the installed python files (default is /usr/local)
- `postgresql_version`: The vesion of PostgreSQL to link with. Caution! The PostgreSQL should be installed in advance
- `postgresql_bin_directory`: The location of pg_config binaries
- `miarecweb_install_dir`: The installation directory (default: /opt/miarecweb)
- `miarecweb_log_dir`: The location of log files (default: /var/log/miarecweb)
- `miarecweb_secret`: A secret key used for encrypting secrets in the database
- `miarecweb_health_rate_limit_exempt_networks`: The networks whose requests to `/health` and `/health/ready` aren't rate-limited (default: not set). See [Health check rate limit](#health-check-rate-limit).
- `miarecweb_root_user_login`: The login of the first administrator (default: empty). See [First administrator](#first-administrator).
- `miarecweb_root_user_password`: The initial password of the first administrator (default: empty). Keep it in Ansible Vault or in a protected variable file.
- `miarecweb_root_user_must_change_password`: Require the first administrator to change the password at the first sign-in (default: yes)
- `miarecweb_create_admin_account_enabled`: Whether the page `/create_admin_account` can create the first administrator (default: no when the role creates the first administrator, yes otherwise). See [Setup page](#setup-page).

### Health check rate limit

MiaRec Web limits the requests to `/health` and `/health/ready`, per client address and in total. The total is shared by all web servers of a cluster. A load balancer checks every web server from each of its nodes, so its checks alone can pass the limit, and the load balancer then marks healthy servers as unhealthy. To keep the checks out of the limit, list the networks that they come from in `miarecweb_health_rate_limit_exempt_networks`:

``` yaml
miarecweb_health_rate_limit_exempt_networks:
  - 10.1.0.0/24
  - 10.1.1.0/24
```

The role writes the list to the `health.rate_limit.exempt_networks` setting in `production.ini`. Requests from loopback addresses are always exempt.

| Value | What the role writes | Exempt networks |
|-------|----------------------|-----------------|
| Not set (the default) | Nothing | Loopback and `172.16.0.0/12`, the range of Docker bridge networks |
| A list of networks | The list | Loopback and the listed networks. The list replaces `172.16.0.0/12`, so list that network too to keep it exempt. |
| An empty list (`[]`) | An empty value | Loopback only |

- **Entries:** one IPv4 or IPv6 network in CIDR notation per entry. The role fails when the variable isn't a list, or when an entry contains a comma or a space. MiaRec Web checks the rest: it doesn't start when an entry isn't a network. An address with host bits set, such as `10.1.0.5/24`, isn't a network.
- **Keep the list narrow.** Every request to these two addresses from a listed network skips the limit.
- **Older MiaRec Web versions** don't know the setting and ignore the line: they read only the settings that they know. They exempt loopback and `172.16.0.0/12`, whatever the variable holds.

### First administrator

On a new system, the page `/create_admin_account` lets anyone who can reach the web portal create the root administrator, until the first user exists. To keep that page closed, set `miarecweb_root_user_login` and `miarecweb_root_user_password`. The role then creates the administrator with the `miarec-create-root-user` command, right after the database upgrade. When both variables are empty, the role creates no user.

``` yaml
miarecweb_root_user_login: admin
miarecweb_root_user_password: "{{ vault_miarecweb_root_user_password }}"
```

- **The password is an initial one.** Keep it in Ansible Vault or in a protected variable file, not in a repository. The role hides the command line and the output of the task (`no_log`). The password is an argument of the command, so other users of the host can see it in the process list while the command runs.
- **An existing user is never changed.** When a user with this login exists, the role reports no change. It doesn't reset the password, and a new value of `miarecweb_root_user_password` has no effect.
- **A system that has other users** gets this user as one more root administrator.
- **The role runs the command on one host of the play**, as it does with the database upgrade.
- **Forced password change.** With `miarecweb_root_user_must_change_password: true`, the administrator must change the password at the first sign-in. This needs a MiaRec Web version whose `miarec-create-root-user` command has the `--no-must-change-password` option. With an older version, the role creates the user, can't force the change, and prints a warning. Change the password in the web portal right away.
- **REST API.** A user who must change the password can't use the REST API: every call is answered with a redirect until the password is changed in the web portal. For an account that only automation uses, set `miarecweb_root_user_must_change_password: false`.
- **The setup page is turned off.** When the role creates the first administrator, it also turns the page off in `production.ini`. See [Setup page](#setup-page).

### Setup page

The page `/create_admin_account` is open whenever the system has no user. That is so on a new system, and again when the last user of a system in use is deleted. The first visitor then becomes the root administrator.

`miarecweb_create_admin_account_enabled` turns the page on or off. The role writes the value to the `miarec.create_admin_account_enabled` setting in `production.ini`, and reloads Apache when the line changes.

| `miarecweb_root_user_login` and `miarecweb_root_user_password` | Default of the variable | What the role writes |
|---|---|---|
| Set: the role creates the first administrator | `false` | `miarec.create_admin_account_enabled = false` |
| Empty: the first administrator is created on the page | `true` | `miarec.create_admin_account_enabled = true` |

- **With `false`,** the page answers 403 to every request, also when the system has no user. The sign-in page then says that an operator must create the first administrator on the server. A system that loses its last user stays locked until an operator runs `miarec-create-root-user` on the web host:

  ``` bash
  /opt/miarecweb/current/pyenv/bin/miarec-create-root-user --user admin --password INITIAL_PASSWORD
  ```

- **The command works whatever the value is.** The role's own task that creates the first administrator isn't affected.
- **To override the default,** set the variable. For example, set it to `false` without the two variables above when an operator creates the first administrator with the command by hand. Set it to `true` to keep the page as it was before the variable existed.
- **Older MiaRec Web versions** don't know the setting and ignore the line: they read only the settings that they know. With them, the page is closed only while a user exists, whatever the variable holds. The variable takes effect with a release of miarecweb that has the setting.

Example Playbook
----------------

eg:

``` yaml
    - name: Install miarecweb
      hosts: localhost
      become: yes
      roles:
        - role: ansible-miarecweb
          miarecweb_version: 5.2.0.2119
          python_version: 3.5.3
          postgresql_version: 9.3
```

The above playbook will install miarecweb version 5.2.0.2119.


## Testing

This role uses [Molecule](https://molecule.readthedocs.io/) with Docker for testing.
[uv](https://docs.astral.sh/uv/) is used for dependency management.

### Prerequisites

- Docker
- uv (install via `curl -LsSf https://astral.sh/uv/install.sh | sh`)

### Running Tests

```bash
# Run full test suite (default: ubuntu2404)
uv run molecule test

# Test against specific distro
MOLECULE_DISTRO=ubuntu2404 uv run molecule test
MOLECULE_DISTRO=rockylinux9 uv run molecule test
```

### Running Individual Stages

For development and debugging, you can run individual molecule stages:

```bash
# Create the container
MOLECULE_DISTRO=ubuntu2404 uv run molecule create

# Run preparation tasks (install Python, PostgreSQL, etc.)
MOLECULE_DISTRO=ubuntu2404 uv run molecule prepare

# Run the role (converge)
MOLECULE_DISTRO=ubuntu2404 uv run molecule converge

# Run tests/verification
MOLECULE_DISTRO=ubuntu2404 uv run molecule verify

# Run idempotence check
MOLECULE_DISTRO=ubuntu2404 uv run molecule idempotence

# Destroy the container
MOLECULE_DISTRO=ubuntu2404 uv run molecule destroy

# Login to the container for debugging
MOLECULE_DISTRO=ubuntu2404 uv run molecule login
```

### Available Distros

| Distribution   | Variable Value  |
|----------------|-----------------|
| Ubuntu 22.04   | `ubuntu2204`    |
| Ubuntu 24.04   | `ubuntu2404`    |
| Rocky Linux 8  | `rockylinux8`   |
| Rocky Linux 9  | `rockylinux9`   |
| RHEL 8         | `rhel8`         |
| RHEL 9         | `rhel9`         |

### Testing on RHEL 8 / Rocky Linux 8 / AlmaLinux 8

EL8 distributions require special handling due to Python version incompatibilities with modern Ansible.

#### The Problem

EL8 ships with Python 3.6 as the system Python. This creates a fundamental incompatibility:

1. **ansible-core 2.17+ requires Python 3.7+** on managed nodes to execute modules
2. **The `dnf` Ansible module** needs `python3-dnf` bindings, which only exist for system Python
3. **No `python3.12-dnf` package exists** - dnf bindings are only packaged for system Python

When Ansible runs a module like `dnf`, it transfers Python code to the target and executes it
using the configured interpreter. The module does `import dnf`, which fails if using Python 3.12
because dnf bindings aren't installed for that version.

#### Rejected Solutions

We evaluated several approaches but rejected them to keep the role code clean:

| Approach | Why Rejected |
|----------|--------------|
| Set `ansible_python_interpreter` per-task | Adds noise to role code; requires conditional logic for EL8 |
| Use `command: dnf` instead of module | Not idempotent; poor Ansible practice |
| Install `python3.12-dnf` in Docker images | Package doesn't exist on EL8 |

#### Solution: Pin Ansible to 9.x

We pin Ansible to `<10.0` in `pyproject.toml` to use ansible-core 2.16 (the last version
supporting Python 3.6 on managed nodes). This allows all distros including EL8 to use
the same test command:

```bash
# All distros use the same command
MOLECULE_DISTRO=rockylinux8 uv run molecule test
MOLECULE_DISTRO=rhel8 uv run molecule test
```

**Note:** RHEL 8 reaches end-of-life in 2029. Once EL8 support is dropped, we can
remove the `<10.0` pin and upgrade to newer Ansible versions.

#### Expected Warning

You'll see this warning which can be safely ignored:
```
[WARNING]: Collection community.docker does not support Ansible version 2.16.15
```

This is just metadata validation - the actual module code is compatible.

#### References

- [Jeff Geerling: Newer versions of Ansible don't work with RHEL 8](https://www.jeffgeerling.com/blog/2024/newer-versions-ansible-dont-work-rhel-8)
- [Ansible Forum: Issue with Ansible on Rocky Linux 8.10](https://forum.ansible.com/t/issue-with-ansible-on-rocky-linux-8-10-python-3-12-future-feature-annotations-is-not-defined/41117/2)
- [GitHub Issue #83597: Issue with RHEL 8 system Python for DNF](https://github.com/ansible/ansible/issues/83597)
- [GitHub Issue #84560: DNF package don't use ansible_python_interpreter](https://github.com/ansible/ansible/issues/84560)

### Running Tests in Parallel

By default, Molecule uses a shared ephemeral directory, which prevents running the same
scenario with different `MOLECULE_DISTRO` values in parallel. To run tests in parallel,
set a unique `MOLECULE_EPHEMERAL_DIRECTORY` for each distro:

```bash
# Run default scenario on both distros in parallel
MOLECULE_DISTRO=ubuntu2404 MOLECULE_EPHEMERAL_DIRECTORY="/tmp/molecule-ubuntu2404" uv run molecule test -s default &
MOLECULE_DISTRO=rockylinux9 MOLECULE_EPHEMERAL_DIRECTORY="/tmp/molecule-rockylinux9" uv run molecule test -s default &
wait
```

This works because each process gets its own inventory and state files, avoiding conflicts.

**References:**
- [Molecule CI Documentation](https://docs.ansible.com/projects/molecule/ci/)
- [GitHub Issue #1272 - Parallel testing](https://github.com/ansible/molecule/issues/1272)

### Linting

```bash
uv run ansible-lint
```

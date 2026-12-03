import configparser
import json
import os
import testinfra.utils.ansible_runner

testinfra_hosts = testinfra.utils.ansible_runner.AnsibleRunner(
    os.environ['MOLECULE_INVENTORY_FILE']).get_hosts('all')

miarecweb_version = os.environ.get('MIARECWEB_VERSION')

# The first administrator that converge.yml asks the role to create.
ROOT_USER_LOGIN = "admin"
ROOT_USER_PASSWORD = "initial-password"


def test_directories(host):

    dirs = [
        "/opt/miarecweb/releases/{}".format(miarecweb_version),
        "/var/log/miarecweb",
        "/var/log/miarecweb/celery"
    ]
    for dir in dirs:
        d = host.file(dir)
        assert d.is_directory
        assert d.exists

def test_files(host):
    files = [
        "/opt/miarecweb/releases/{}/production.ini".format(miarecweb_version),
        "/etc/systemd/system/celerybeat.service",
        "/etc/systemd/system/celeryd.service",
        "/var/log/miarecweb/celery/beat.log",
        "/var/log/miarecweb/celery/worker1.log"
    ]

    for file in files:
        f = host.file(file)
        assert f.exists
        assert f.is_file

def test_celery_worker_proc_alive_timeout(host):
    # Celery's default of 4 seconds kills new child processes of the worker before they start.
    # Ask the running worker for its configuration, which shows the value it actually uses.
    result = host.run(
        "/opt/miarecweb/current/pyenv/bin/celery -A miarecweb.celery_app inspect conf --json --timeout 10"
        " --ini-file=/opt/miarecweb/current/production.ini"
    )
    assert result.rc == 0, f"celery inspect conf failed: {result.stdout}{result.stderr}"

    nodes = json.loads(result.stdout.strip().splitlines()[-1])
    assert nodes, "No celery worker replied"
    for node, conf in nodes.items():
        assert conf.get("worker_proc_alive_timeout") == 60.0, f"{node}: {conf.get('worker_proc_alive_timeout')}"

def test_service(host):
    if host.system_info.distribution == "ubuntu":
        services = [
            "celeryd",
            "celerybeat",
            "apache2"
        ]

    else:
        services = [
            "celeryd",
            "celerybeat",
            "httpd"
        ]

    for service in services:
        s = host.service(service)
        assert s.is_enabled
        assert s.is_running

def test_socket(host):
    sockets = [
        "tcp://0.0.0.0:80",
        "tcp://0.0.0.0:443"
    ]
    for socket in sockets:
        s = host.socket(socket)
        assert s.is_listening


def test_health_endpoint(host):
    result = host.run("curl -fsSLk http://localhost/health")
    assert result.rc == 0, f"Health endpoint not reachable: {result.stderr}"

    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise AssertionError(f"Health endpoint response is not valid JSON: {exc}\nResponse: {result.stdout}")

    assert payload.get("status") == "ok", f"Unexpected overall status: {payload}"
    assert payload.get("postgresql") == "ok", f"Unexpected PostgreSQL status: {payload}"
    assert payload.get("redis") == "ok", f"Unexpected Redis status: {payload}"


def test_health_rate_limit_exempt_networks(host):
    """The list of converge.yml is in the application's section of production.ini, on one line."""
    ini = configparser.RawConfigParser()
    ini.read_string(host.file("/opt/miarecweb/current/production.ini").content_string)
    assert ini.get("app:main", "health.rate_limit.exempt_networks") == "10.1.0.0/24 2001:db8:1::/64"


def http_get(host, url, user=None, password=None):
    """Request a page of the portal from the host itself, and return the status and the redirect target."""
    command = "curl -sk -o /dev/null -w %s"
    args = ["%{http_code} %{redirect_url}"]
    if user is not None:
        command += " -u %s"
        args.append(f"{user}:{password}")
    result = host.run(command + " %s", *args, url)
    assert result.rc == 0, f"curl failed: {result.stderr}"
    status, _, redirect_url = result.stdout.partition(" ")
    return int(status), redirect_url


def test_create_admin_account_page_is_closed(host):
    """The setup page lets nobody create an administrator, because the role created the first one."""
    # A page that is open to everybody answers, so the 403 below isn't a general failure of the portal.
    status, _ = http_get(host, "https://localhost/login")
    assert status == 200, f"The sign-in page answered {status}"

    status, _ = http_get(host, "https://localhost/create_admin_account")
    assert status == 403, f"The setup page answered {status}"


def test_setup_page_is_turned_off_in_production_ini(host):
    """The role creates the first administrator in this scenario, so it turns the setup page off, on one line."""
    ini = configparser.RawConfigParser()
    ini.read_string(host.file("/opt/miarecweb/current/production.ini").content_string)
    assert ini.get("app:main", "miarec.create_admin_account_enabled") == "false"


def test_create_root_user_command_finds_the_administrator(host):
    """A second run of the command for the same login changes nothing."""
    result = host.run(
        "/opt/miarecweb/current/pyenv/bin/miarec-create-root-user -u %s -p %s --skip-if-exists",
        ROOT_USER_LOGIN,
        "another-password",
    )
    assert result.rc == 0, f"miarec-create-root-user failed: {result.stderr}"
    assert "User already exists" in result.stdout


def test_first_administrator_signs_in_with_the_initial_password(host):
    """The REST API accepts the login and the initial password of the converge playbook, and no other password."""
    url = "https://localhost/api/v2/users.json"

    # The right password goes first: MiaRec Web delays the sign-ins of a login after failed
    # ones, and a successful sign-in clears the count.
    # A MiaRec Web version that can force the password change accepts the password, and
    # redirects every call to the page that changes it. An older version returns the data.
    status, redirect_url = http_get(host, url, ROOT_USER_LOGIN, ROOT_USER_PASSWORD)
    assert status == 200 or (status == 302 and "/users/update_password" in redirect_url), (
        f"The REST API answered {status} {redirect_url} to the initial password"
    )

    status, _ = http_get(host, url, ROOT_USER_LOGIN, "not-the-password")
    assert status == 401, f"The REST API answered {status} to a wrong password"

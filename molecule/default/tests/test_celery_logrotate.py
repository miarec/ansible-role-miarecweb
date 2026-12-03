"""Rotate the log of a running Celery worker, and check that the worker goes on in the new file.

The logrotate rule of the role renames the log file and creates a new one. It sends no signal
to the worker: the worker's log handler notices that the file at the log's path is another one,
and opens it. The test runs these steps:

1. Wait until the worker has written to its log, because logrotate skips an empty file.
2. Force a rotation with the rule that the role installed.
3. Check that the old file was renamed, not copied, and that the new file has the same owner,
   group, and mode.
4. Wait until the new file has content. Only a process that opened the new file can write it.
5. Remove the rotated files, so that the test can run again on the same day.

The worker writes a few lines every minute, for the periodic tasks that Celery beat sends.

The tls scenario runs this file too. There, the worker runs as a dedicated user, so the file
that logrotate creates as root must be writable by that user.
"""
import os
import time

import testinfra.utils.ansible_runner

testinfra_hosts = testinfra.utils.ansible_runner.AnsibleRunner(
    os.environ['MOLECULE_INVENTORY_FILE']).get_hosts('all')

LOG_DIR = "/var/log/miarecweb/celery"
WORKER_LOG = f"{LOG_DIR}/worker1.log"

# The periodic tasks run every minute. The limit leaves room for a slow machine.
WORKER_WRITES_TIMEOUT_SECONDS = 300


def file_status(host, path):
    """Return the inode, and the owner, group, and mode of a file."""
    result = host.run("stat -c '%%i %%U:%%G:%%a' %s", path)
    assert result.rc == 0, f"stat failed: {result.stderr}"
    inode, ownership = result.stdout.split()
    return inode, ownership


def wait_until_not_empty(host, path):
    deadline = time.monotonic() + WORKER_WRITES_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if host.file(path).size > 0:
            return True
        time.sleep(5)
    return False


def test_celery_worker_writes_to_the_new_log_file_after_rotation(host):
    assert wait_until_not_empty(host, WORKER_LOG), "The worker wrote nothing to its log before the rotation"

    files_before = set(host.file(LOG_DIR).listdir())
    inode_before, ownership_before = file_status(host, WORKER_LOG)

    result = host.run("logrotate --force /etc/logrotate.d/celery")
    try:
        assert result.rc == 0, f"logrotate failed: {result.stdout}{result.stderr}"

        # The old file keeps its inode under a new name. A copy would have another inode.
        found = host.run("find %s -inum %s", LOG_DIR, inode_before)
        rotated = found.stdout.split()
        assert len(rotated) == 1 and rotated[0] != WORKER_LOG, f"The old log file wasn't renamed: {rotated}"

        inode_after, ownership_after = file_status(host, WORKER_LOG)
        assert inode_after != inode_before, "The log's path still names the old file"
        assert ownership_after == ownership_before, "The new log file isn't the worker's to write"

        assert wait_until_not_empty(host, WORKER_LOG), (
            "The worker wrote nothing to the new log file. It may still write to the rotated one."
        )
    finally:
        for name in set(host.file(LOG_DIR).listdir()) - files_before:
            host.run("rm -f %s", f"{LOG_DIR}/{name}")

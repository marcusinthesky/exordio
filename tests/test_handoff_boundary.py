"""Model-free tests for the handoff Docker configuration gate."""

import pytest

pytest.importorskip("pydantic_ai_harness")
from bench.handoff_validation import verify_container_boundary


@pytest.fixture
def inspected_container():
    closure = ["/nix/store/fixture-profile"]
    return {
        "HostConfig": {
            "NetworkMode": "none",
            "Privileged": False,
            "PidMode": "",
            "IpcMode": "private",
        },
        "Mounts": [
            {
                "Type": "bind",
                "Source": closure[0],
                "Destination": closure[0],
                "RW": False,
            },
            {"Type": "tmpfs", "Destination": "/run/pydantic-ai"},
        ],
    }, closure


def test_boundary_accepts_only_the_fixed_read_only_toolchain(inspected_container):
    verify_container_boundary(*inspected_container)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("NetworkMode", "bridge"),
        ("Privileged", True),
        ("PidMode", "host"),
        ("IpcMode", "container:other"),
        ("CapAdd", ["SYS_ADMIN"]),
    ],
)
def test_boundary_rejects_shared_host_resources(inspected_container, key, value):
    inspected, closure = inspected_container
    inspected["HostConfig"][key] = value
    with pytest.raises(ValueError, match="required network and host isolation"):
        verify_container_boundary(inspected, closure)


@pytest.mark.parametrize("change", ["writable", "additional", "missing", "volume"])
def test_boundary_rejects_unexpected_mount_sets(inspected_container, change):
    inspected, closure = inspected_container
    mounts = inspected["Mounts"]
    if change == "writable":
        mounts[0]["RW"] = True
    elif change == "additional":
        mounts.append(mounts[0] | {"Source": "/host/extra", "Destination": "/host/extra"})
    elif change == "missing":
        mounts.pop(0)
    else:
        mounts.append({"Type": "volume"})
    with pytest.raises(ValueError, match="mount|expected Nix closure"):
        verify_container_boundary(inspected, closure)

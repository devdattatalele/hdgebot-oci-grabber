#!/usr/bin/env python3
"""Poll OCI for an Always-Free ARM Ampere A1 instance until capacity opens up.

Reads all credentials and OCIDs from environment variables so it can run safely
in GitHub Actions (secrets) without ever committing them.

Usage (locally):
    export OCI_USER_OCID=...
    export OCI_TENANCY_OCID=...
    export OCI_FINGERPRINT=...
    export OCI_REGION=...
    export OCI_KEY_PATH=/path/to/api_key.pem
    export OCI_SUBNET_OCID=...
    export OCI_IMAGE_OCID=...
    export OCI_AVAILABILITY_DOMAIN="YJny:US-SANJOSE-1-AD-1"
    export OCI_SSH_PUBLIC_KEY="ssh-rsa AAAA..."
    python3 grab_arm.py [--loop] [--interval 90]

In GitHub Actions: cron triggers every N minutes, no --loop needed.
"""
import os
import sys
import time
import argparse
from pathlib import Path

import oci
from oci.core.models import (
    LaunchInstanceDetails,
    InstanceSourceViaImageDetails,
    CreateVnicDetails,
    LaunchInstanceShapeConfigDetails,
)


def env(name: str, default: str | None = None, required: bool = False) -> str:
    val = os.environ.get(name, default)
    if required and not val:
        print(f"FATAL: env var {name} is required but not set", flush=True)
        sys.exit(1)
    return val or ""


# ───────── Configuration via env vars ─────────
OCI_CONFIG = {
    "user": env("OCI_USER_OCID", required=True),
    "fingerprint": env("OCI_FINGERPRINT", required=True),
    "tenancy": env("OCI_TENANCY_OCID", required=True),
    "region": env("OCI_REGION", "us-sanjose-1"),
    "key_file": env("OCI_KEY_PATH", required=True),
}

COMPARTMENT_ID = OCI_CONFIG["tenancy"]
AVAILABILITY_DOMAIN = env("OCI_AVAILABILITY_DOMAIN", required=True)
SUBNET_ID = env("OCI_SUBNET_OCID", required=True)
IMAGE_ID = env("OCI_IMAGE_OCID", required=True)
DISPLAY_NAME = env("OCI_DISPLAY_NAME", "hdgebot-api")
SHAPE = env("OCI_SHAPE", "VM.Standard.A1.Flex")
OCPUS = int(env("OCI_OCPUS", "4"))
MEMORY_GB = int(env("OCI_MEMORY_GB", "24"))
SSH_PUBLIC_KEY = env("OCI_SSH_PUBLIC_KEY", required=True)


def stamp() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


def already_have_one(compute) -> bool:
    instances = compute.list_instances(compartment_id=COMPARTMENT_ID).data
    active = [i for i in instances if i.shape == SHAPE and i.lifecycle_state != "TERMINATED"]
    if active:
        names = ", ".join(f"{i.display_name}({i.lifecycle_state})" for i in active)
        print(f"[{stamp()}] Already have ARM instance(s): {names}", flush=True)
        return True
    return False


def try_launch(compute) -> tuple[bool, str]:
    details = LaunchInstanceDetails(
        availability_domain=AVAILABILITY_DOMAIN,
        compartment_id=COMPARTMENT_ID,
        display_name=DISPLAY_NAME,
        shape=SHAPE,
        shape_config=LaunchInstanceShapeConfigDetails(ocpus=OCPUS, memory_in_gbs=MEMORY_GB),
        source_details=InstanceSourceViaImageDetails(image_id=IMAGE_ID),
        create_vnic_details=CreateVnicDetails(
            subnet_id=SUBNET_ID,
            assign_public_ip=False,
            assign_private_dns_record=True,
        ),
        metadata={"ssh_authorized_keys": SSH_PUBLIC_KEY},
    )
    try:
        result = compute.launch_instance(details).data
        return True, f"SUCCESS — instance OCID: {result.id}"
    except oci.exceptions.ServiceError as e:
        return False, f"{e.code}: {e.message}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--loop", action="store_true", help="Keep retrying every interval")
    parser.add_argument("--interval", type=int, default=90, help="Seconds between retries")
    args = parser.parse_args()

    if not Path(OCI_CONFIG["key_file"]).exists():
        print(f"FATAL: API key file not found at {OCI_CONFIG['key_file']}", flush=True)
        sys.exit(1)

    compute = oci.core.ComputeClient(OCI_CONFIG)

    attempt = 0
    while True:
        attempt += 1
        try:
            if already_have_one(compute):
                print(f"[{stamp()}] Done — instance exists. Exiting.", flush=True)
                return 0

            ok, msg = try_launch(compute)
            if ok:
                print(f"[{stamp()}] {msg}", flush=True)
                return 0

            print(f"[{stamp()}] attempt {attempt}: {msg}", flush=True)
            sleep_for = 600 if "TooManyRequests" in msg else args.interval
        except Exception as e:
            err_kind = type(e).__name__
            print(f"[{stamp()}] attempt {attempt}: TRANSIENT ({err_kind}): {str(e)[:200]}", flush=True)
            sleep_for = args.interval

        if not args.loop:
            return 1
        time.sleep(sleep_for)


if __name__ == "__main__":
    sys.exit(main())

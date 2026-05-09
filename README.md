# hdgebot-oci-grabber

Polls Oracle Cloud Infrastructure every 5 minutes for an Always-Free ARM Ampere A1
instance (4 OCPU + 24GB RAM), claiming one as soon as capacity opens.

Runs as a GitHub Actions cron, so no laptop needs to stay on.

## Required secrets (in repo Settings → Secrets and variables → Actions)

| Secret | Example |
|---|---|
| `OCI_USER_OCID` | `ocid1.user.oc1..aaaaaaaa...` |
| `OCI_TENANCY_OCID` | `ocid1.tenancy.oc1..aaaaaaaa...` |
| `OCI_FINGERPRINT` | `7e:ea:17:c4:2a:28:...` |
| `OCI_REGION` | `us-sanjose-1` |
| `OCI_SUBNET_OCID` | `ocid1.subnet.oc1.us-sanjose-1.aaaaaaaa...` |
| `OCI_IMAGE_OCID` | `ocid1.image.oc1.us-sanjose-1.aaaaaaaa...` |
| `OCI_AVAILABILITY_DOMAIN` | `YJny:US-SANJOSE-1-AD-1` |
| `OCI_SSH_PUBLIC_KEY` | `ssh-rsa AAAA... user@host` |
| `OCI_API_KEY_PEM` | Full contents of your OCI API private key (PKCS1 or PKCS8) |

## When it succeeds

The Action's log will show `SUCCESS — instance OCID: ocid1.instance.oc1...`.
GitHub will email you on workflow success/failure changes.

After success, **disable the workflow** (Actions tab → Disable workflow) so it
doesn't keep trying to create duplicates.

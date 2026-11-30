# A second environment on the same stages and cluster as k3s.example.tfvars: staging, deployed on every
# push to main, with prod promoted to the same image by a manual run (.github/WORKFLOWS.md, Staging and
# prod). Copy k3s.example.tfvars into the environment's TFVARS secret, then change what makes it its own:

# Read the Ignition End User License Agreement before you set this:
# https://inductiveautomation.com/ignition/license
# accept_eula = true

# its own namespace, so it shares the cluster with prod without sharing anything else
namespace = "ignition-staging"
hostname  = "ignition-staging.192.0.2.10.nip.io"

# the release under test; prod's TFVARS moves to the same tag once staging has run it
image_tag = "8.3.10-2.0.1"

# deploy.yml keeps this environment's state as ignition-infra-staging and ignition-config-staging, and
# points the config stage at it. Applying by hand, use those in backend.hcl, and in the config stage
#   infra_state = { secret_suffix = "ignition-infra-staging" }

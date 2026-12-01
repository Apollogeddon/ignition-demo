# The develop stack's `config` service: OpenTofu, the Ignition provider's mirror, and a script that
# applies develop/config to the gateway once it answers, so `docker compose up` needs no OpenTofu on
# the host. The minimal OpenTofu image only carries the binary, to copy into an image of our own.
FROM ghcr.io/opentofu/opentofu:1.13.10-minimal AS tofu

FROM docker.io/library/alpine:3.24
COPY --from=tofu /usr/local/bin/tofu /usr/local/bin/tofu
COPY develop/config/tofurc /etc/tofurc
COPY develop/config/apply.sh /usr/local/bin/apply-config
ENV TF_CLI_CONFIG_FILE=/etc/tofurc \
    TF_IN_AUTOMATION=1
ENTRYPOINT ["apply-config"]

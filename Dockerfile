FROM python:3.13.18-slim-trixie AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && apt-get install -y --no-install-recommends tzdata ca-certificates libffi8 libjpeg62-turbo zlib1g \
    && printf '%s\n' 'deb [signed-by=/usr/share/keyrings/debian-archive-keyring.gpg] https://deb.debian.org/debian trixie-backports main' > /etc/apt/sources.list.d/rab-backports.list \
    && apt-get update \
    && apt-get install -y --no-install-recommends openssh-client/trixie-backports openssh-common/trixie-backports systemd-standalone-sysusers \
    && dpkg --compare-versions "$(dpkg-query -W -f='${Version}' openssh-client)" ge 1:10.6p2-1~bpo13+1 \
    && rm -f /etc/apt/sources.list.d/rab-backports.list \
    && dpkg --compare-versions "$(dpkg-query -W -f='${Version}' libc6)" ge 2.41-12+deb13u6 \
    && dpkg --compare-versions "$(dpkg-query -W -f='${Version}' passwd)" ge 1:4.17.5-0+deb13u1 \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 rab \
    && useradd --uid 10001 --gid rab --home-dir /app --shell /usr/sbin/nologin rab

FROM base AS dependencies
ARG TARGETARCH
ARG TARGETVARIANT

# ARMv7 has no upstream wheels for some of the C extensions.
# Keep the build tools and headers out of the runtime image.
RUN if [ "$TARGETARCH/$TARGETVARIANT" = "arm/v7" ]; then \
        apt-get update \
        && apt-get install -y --no-install-recommends gcc libc6-dev libffi-dev libjpeg62-turbo-dev zlib1g-dev \
        && rm -rf /var/lib/apt/lists/*; \
    fi

COPY requirements.txt .
RUN python -m venv /opt/venv \
    && /opt/venv/bin/python -m pip install --upgrade pip \
    && /opt/venv/bin/python -m pip install --only-binary=cryptography --requirement requirements.txt \
    && /opt/venv/bin/python -m pip check

FROM base AS runtime
ENV PATH="/opt/venv/bin:$PATH"
COPY --from=dependencies /opt/venv /opt/venv

COPY --chown=rab:rab . .
RUN mkdir -p /data /backups /tmp/rab \
    && chown -R rab:rab /app /data /backups /tmp/rab \
    && chmod +x /app/entrypoint.sh /app/scripts/*.sh

USER 10001:10001

EXPOSE 5000 5443

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
  CMD ["python", "/app/scripts/healthcheck.py"]

CMD ["/app/entrypoint.sh"]

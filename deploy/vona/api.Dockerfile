# Pin the runtime including Pipecat and the community edition to the installed release.
FROM ghcr.io/dograh-hq/dograh-api@sha256:415d3423b1c7bc0b6e825ba5a88e12f407cbbba894db993c1f206213b1686bf3
COPY --chown=dograh:dograh api/app.py /app/api/app.py
COPY --chown=dograh:dograh api/services/telephony/providers/twilio/provider.py /app/api/services/telephony/providers/twilio/provider.py

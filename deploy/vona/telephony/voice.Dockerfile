FROM localhost/vona-api:1.55.0-3b2
COPY --chown=dograh:dograh api/app.py /app/api/
COPY --chown=dograh:dograh api/services/telephony/failure_reporting.py /app/api/services/telephony/
COPY --chown=dograh:dograh deploy/vona/telephony/voice_routes.py /app/api/routes/voice_lab.py
COPY --chown=dograh:dograh deploy/vona/telephony/voice_lab.html /app/api/routes/
COPY --chown=dograh:dograh deploy/vona/telephony/voice_policy.py deploy/vona/telephony/voice_live.py deploy/vona/telephony/voice_sip.py deploy/vona/telephony/lab_media.py deploy/vona/telephony/hotel.json deploy/vona/telephony/fixtures.json /app/api/services/pipecat/
RUN python -m compileall -q /app/api/services/pipecat/voice_policy.py /app/api/app.py /app/api/routes/voice_lab.py /app/api/services/telephony/failure_reporting.py /app/api/services/pipecat/voice_live.py /app/api/services/pipecat/voice_sip.py /app/api/services/pipecat/lab_media.py
ARG VONA_REVISION
LABEL org.opencontainers.image.revision=$VONA_REVISION

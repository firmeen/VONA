FROM localhost/vona-api:1.55.0-3a
COPY --chown=dograh:dograh api/constants.py api/logging_config.py /app/api/
COPY --chown=dograh:dograh api/services/telephony/ari_manager.py /app/api/services/telephony/
COPY --chown=dograh:dograh api/services/pipecat/run_pipeline.py deploy/vona/telephony/lab_media.py /app/api/services/pipecat/
RUN python -m compileall -q /app/api/services/pipecat/lab_media.py /app/api/constants.py /app/api/services/telephony/ari_manager.py /app/api/logging_config.py /app/api/services/pipecat/run_pipeline.py

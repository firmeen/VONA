FROM alpine@sha256:f59abe656b692d901e184be3445e084786602108599d2a51d229c0f5a48c71bf
RUN apk add --no-cache asterisk=22.9.0-r0 && \
    for m in chan_websocket res_websocket_client res_ari_channels chan_pjsip res_rtp_asterisk codec_ulaw codec_alaw; do test -f /usr/lib/asterisk/modules/$m.so || exit 1; done
USER asterisk
ENTRYPOINT ["asterisk","-f","-C","/etc/asterisk/asterisk.conf"]

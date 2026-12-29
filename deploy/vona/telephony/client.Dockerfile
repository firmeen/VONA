FROM alpine@sha256:f59abe656b692d901e184be3445e084786602108599d2a51d229c0f5a48c71bf
RUN apk add --no-cache python3=3.14.11-r0 sipp=3.7.7-r0
USER nobody
ENTRYPOINT ["python3","-B","-u","/lab/client.py"]

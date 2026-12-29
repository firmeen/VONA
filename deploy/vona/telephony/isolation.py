"""Read-only tests from the actual PBX network namespace and a SIP-only peer."""
import json
import subprocess
import sys

def inspect(kind, name, field):
    return json.loads(subprocess.check_output(
        ["docker",kind,"inspect","--format","{{json ."+field+"}}",name]))

def container(service):
    return "dograh-local-"+service+"-1"

def networks(service):
    return inspect("container",container(service),"NetworkSettings.Networks")

def check(condition, label):
    if not condition:
        sys.exit("FAILED "+label)
    print("PASSED",label)

for net in ["app-network","voice-link","ari-link","sip-lab"]:
    check(inspect("network","dograh-local_"+net,"Internal"),net+" internal")
blocked = []
for service,port in [("postgres",5432),("redis",6379),("minio",9000),("ui",3010)]:
    net = networks(service)
    check(list(net)==["dograh-local_app-network"],service+" isolated")
    blocked.append((next(iter(net.values()))["IPAddress"],port))
for service in ["asterisk","postgres","redis","minio","ui","api","egress","loopback"]:
    ports = inspect("container",container(service),"HostConfig.PortBindings") or {}
    if service=="loopback":
        check(len(ports)==3 and all(p["HostIp"]=="127.0.0.1" and p["HostPort"] in ("3010","8000","9000")
                                   for v in ports.values() for p in v),"loopback bindings")
    else:
        check(not ports,service+" unpublished")
check(set(networks("asterisk"))=={"dograh-local_sip-lab","dograh-local_ari-link"},"PBX networks")
blocked += [("10.254.73.2",443),("1.1.1.1",443)]
probe = """
import socket
if any(line.split()[1]=='00000000' for line in open('/proc/net/route').readlines()[1:]):
    raise SystemExit('Unexpected default route')
for addr in allowed:
    socket.create_connection(addr,timeout=3).close()
for addr in blocked:
    try:
        socket.create_connection(addr,timeout=1).close()
    except OSError:
        continue
    raise SystemExit('Unexpected route to '+str(addr))
for name in ['postgres','redis','ui','minio','egress','example.org']:
    try:
        socket.gethostbyname(name)
    except OSError:
        continue
    raise SystemExit('Unexpected DNS: '+name)
"""
for net in ("container:"+container("asterisk"),"dograh-local_sip-lab"):
    targets = [("10.254.74.2",8088),("10.254.74.3",8000)]
    sip = net.startswith("dograh-")
    script = "allowed="+repr([] if sip else targets)+"\nblocked="+repr(blocked+(
        targets+[("10.254.75.2",8088)] if sip else []))+"\n"+probe
    result = subprocess.run(["docker","run","--rm","-i","--pull","never","--network",net,
                             "--cap-drop","ALL","--read-only","--entrypoint","python3",
                             "localhost/vona-siptest:3.7.7","-B","-"],input=script.encode(),timeout=60)
    check(result.returncode==0,net+" TCP, DNS and route policy")

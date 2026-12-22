#!/bin/sh
# Regenerate SSH host keys (absent in a freshly built image), authorize the
# benchmarker's key, start the sockperf server pool in the background, then
# start sshd in the foreground.
set -e
ssh-keygen -A

######################## Authorize the benchmarker's key ########################
# bexhoma mounts the SSH key pair of this SUT (bexhoma/ssh.py) at /etc/bexhoma-ssh.
# The mounted file belongs to root and its directory is a Secret volume, which
# sshd's StrictModes refuses, so it is copied into the home of "bench".
SSH_SECRET_DIR="${BEXHOMA_SSH_SECRET_DIR:-/etc/bexhoma-ssh}"
if [ -s "$SSH_SECRET_DIR/authorized_keys" ]; then
    install -o bench -g bench -m 600 "$SSH_SECRET_DIR/authorized_keys" /home/bench/.ssh/authorized_keys
    echo "authorized the SSH key from $SSH_SECRET_DIR"
else
    echo "no SSH key in $SSH_SECRET_DIR: the benchmarker cannot log in (fio and sysbench need it, sockperf and netperf do not)"
fi

######################## Start sockperf server pool ########################
# One UDP and one TCP server per port, so run_sockperf.sh can pick either
# protocol without needing two separate port ranges. Backgrounded with '&';
# sshd (started below) remains the container's foreground/PID-1 process.
mkdir -p /var/log/sockperf
i=0
while [ "$i" -lt "$SOCKPERF_NUM_SERVERS" ]; do
    port=$((SOCKPERF_BASE_PORT + i))
    sockperf server -p "$port" >"/var/log/sockperf/${port}-udp.log" 2>&1 &
    sockperf server -p "$port" --tcp >"/var/log/sockperf/${port}-tcp.log" 2>&1 &
    i=$((i + 1))
done

######################## Start netserver ########################
# One instance is enough: netserver forks a child per incoming test session, so it
# already serves many concurrent netperf clients (each pinned to its own data port
# by run_netperf.sh) without needing a per-connection server pool.
mkdir -p /var/log/netperf
netserver -D -p "$NETPERF_CONTROL_PORT" >/var/log/netperf/netserver.log 2>&1 &

exec /usr/sbin/sshd -D -e

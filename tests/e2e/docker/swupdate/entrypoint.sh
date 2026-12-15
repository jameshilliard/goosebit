#!/bin/sh

echo "${DEVICE_ID:-$(openssl rand -hex 4)}" >/etc/device-id

/usr/bin/supervisord

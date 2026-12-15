# gooseBit Plugin for Forwarded HTTP Header Support

Enables the use of standard Forwarded HTTP headers (RFC 7239). This has
been introduced because uvicorn (in conjunction with gunicorn) does not
support the feature (yet): [uvicorn#2237]

[uvicorn#2237]: https://github.com/encode/uvicorn/issues/2237

## Installation

When using a Docker image, the plugin can be installed as follows:

```dockerfile
FROM upstreamdata/goosebit

USER root

RUN pip install --no-cache-dir goosebit-forwarded-header

USER goosebit
```

## Configuration

Enable the plugin in `goosebit.yaml` (or set the corresponding environment variable):

```yaml
plugins:
  - goosebit_forwarded_header
```

Only loopback proxies are trusted by default. If the reverse proxy connects from another
address, set `GOOSEBIT_FORWARDED_TRUSTED_PROXIES` to its IP address or a comma-separated list
of IP addresses/CIDRs. The proxy must remove any client-supplied `Forwarded` header before
setting its own; otherwise clients could still spoof the original address, scheme, and host.

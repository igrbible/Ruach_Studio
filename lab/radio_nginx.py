"""HERESY 3519 · the Radio's public side in files (heresy: radio/DESIGN.md §9.2, §9.3): the nginx file with the owner's domain in it, the unit of an edge,
and the edge's whole bundle (the tower's one file, the page, the unit, the nginx file, how to put them there), written by the Studio for a server that
knows nothing of the Studio.

    conf(domain, where="edge" | "here" | "elsewhere", port=8000, upstream="") → text      unit(domain) → text      bundle(public folder, domain) → bytes
    radio_nginx.py DOMAIN [WHERE [ADDRESS:PORT]]      prints the file; the address with elsewhere alone: the Studio's machine as nginx's own sees it"""
import io
import re
import sys
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOMAIN = re.compile(r"(?=.{4,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{1,62}")

CONF = r"""# %(domain)s: the Radio of a Ruach Studio, behind nginx (HERESY 3519)
# In events{} of nginx.conf: a listener costs two connections, the page another two; worker_connections 512 is too few, 8192 is right.
map $remote_addr $radio_net {                           # a household on IPv6 is its /64, not one address
  "~^(?<a4>\d+\.\d+\.\d+\.\d+)$"          $a4;
  "~^(?<a6>(?:[0-9a-f]*:){1,4})"          $a6;
  default                                 $remote_addr;
}
limit_conn_zone $radio_net    zone=radio_live:10m;
limit_conn_zone $radio_net    zone=radio_ev:10m;
limit_conn_zone $server_name  zone=radio_all:1m;
limit_conn_zone $server_name  zone=radio_ev_all:1m;
limit_req_zone  $radio_net    zone=radio_req:10m  rate=10r/s;
limit_req_zone  $radio_net    zone=radio_post:10m rate=30r/m;
log_format radio '$time_iso8601 $request_method $uri $status $body_bytes_sent';   # no address and no query is written
# ONLY the radio's own port. Never 7777, 7443, 7780, 7781 or 41870: the Studio lets a neighbour in without a password, and this proxy is one
upstream ruach_radio { server %(upstream)s; }

server {
  listen 443 ssl;
  listen [::]:443 ssl;
  http2 on;                                             # nginx before 1.25.1: strike this line and write «listen 443 ssl http2;»
  server_name %(domain)s;
  ssl_certificate     /etc/letsencrypt/live/%(domain)s/fullchain.pem;
  ssl_certificate_key /etc/letsencrypt/live/%(domain)s/privkey.pem;
  server_tokens off;
  client_max_body_size 1k;
  gzip off;
  access_log /var/log/nginx/radio.log radio;
  error_log  /var/log/nginx/radio-error.log crit;      # a refusal or an upstream's error would write addresses
  limit_conn_status 429;
  limit_req_status 429;
  limit_conn_log_level info;
  limit_req_log_level info;
  proxy_http_version 1.1;
  proxy_set_header Host $host;                         # none of these is set again in a location: one there would drop them all
  proxy_set_header Connection "";
  proxy_set_header Cookie "";
  proxy_set_header X-Forwarded-For $remote_addr;
  proxy_set_header X-Forwarded-Proto https;

  location ~ ^/[a-z0-9-]+/live(-192)?\.mp3$ {
    limit_conn radio_live 50;
    limit_conn radio_all 2000;
    proxy_pass http://ruach_radio;
    proxy_buffering off;
    proxy_force_ranges off;
    chunked_transfer_encoding off;
    proxy_read_timeout 60s;
    send_timeout 30s;
    tcp_nodelay on;
  }
  location = /events {
    limit_req zone=radio_req burst=40 nodelay;
    limit_conn radio_ev 50;
    limit_conn radio_ev_all 2000;
    proxy_pass http://ruach_radio;
    proxy_buffering off;
    proxy_read_timeout 120s;
  }
  location ~ ^/[a-z0-9-]+/(love|wish)$ {
    limit_req zone=radio_post burst=20 nodelay;
    proxy_pass http://ruach_radio;
  }
%(feed)s  location / {
    limit_req zone=radio_req burst=40 nodelay;
    proxy_pass http://ruach_radio;
  }
  # one's own front page instead of ours:  location = / { root /var/www/radio; try_files /index.html =404; }
}
# Port 80 gives the stream, the files for players and the registers' state as they are, and sends everything else to https: a radio in the kitchen knows no
# https, and VLC shows no titles over it. No chunks: an old player would hear their lengths as clicks.
server {
  listen 80;
  listen [::]:80;
  server_name %(domain)s;
  server_tokens off;
  gzip off;
  access_log /var/log/nginx/radio.log radio;
  error_log  /var/log/nginx/radio-error.log crit;
  limit_conn_status 429;
  limit_req_status 429;
  proxy_http_version 1.1;
  proxy_set_header Host $host;
  proxy_set_header Connection "";
  proxy_set_header Cookie "";
  proxy_set_header X-Forwarded-For $remote_addr;
  proxy_set_header X-Forwarded-Proto http;
  location ~ ^/[a-z0-9-]+/live(-192)?\.mp3$ {
    limit_conn radio_live 50;
    limit_conn radio_all 2000;
    proxy_pass http://ruach_radio;
    proxy_buffering off;
    proxy_force_ranges off;
    chunked_transfer_encoding off;
    proxy_read_timeout 60s;
    send_timeout 30s;
    tcp_nodelay on;
  }
  location ~ ^/([a-z0-9-]+/listen\.(m3u|pls)|status-json\.xsl|status\.xsl)$ {
    limit_req zone=radio_req burst=40 nodelay;
    proxy_pass http://ruach_radio;
  }
  location / { return 301 https://$host$request_uri; }
}
"""
FEED = """  location /feed/ {                                    # the Studio's machine calls in here, with its token
    limit_req zone=radio_req burst=40 nodelay;           # eight channels and a question every ten seconds; whoever guesses at the token is slowed down
    client_max_body_size 0;
    client_body_timeout 90s;
    proxy_request_buffering off;
    proxy_buffering off;
    proxy_read_timeout 1h;
    proxy_send_timeout 1h;
    proxy_pass http://ruach_radio;
  }
"""
NO_FEED = "  location /feed/ { return 404; }\n"
UNIT = """# The Radio's edge (HERESY 3519): the tower of a Ruach Studio on a rented server. Python 3.10 or later and nothing else.
#   /opt/ruach-radio/radio_tower.py, /opt/ruach-radio/public/, the token in /etc/ruach-radio.token (chmod 600)
[Unit]
Description=Ruach Radio, the edge of %(domain)s
After=network-online.target
StartLimitIntervalSec=0

[Service]
DynamicUser=yes
StateDirectory=ruach-radio
LoadCredential=token:/etc/ruach-radio.token
ExecStart=/usr/bin/python3 -I /opt/ruach-radio/radio_tower.py --edge --bind 127.0.0.1 --port %(port)d --proxy 127.0.0.1 --seats %(seats)d \\
  --token-file ${CREDENTIALS_DIRECTORY}/token --store /var/lib/ruach-radio --public /opt/ruach-radio/public --wall
Restart=always
RestartSec=2
LimitNOFILE=16384
MemoryMax=1G
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectKernelTunables=yes
ProtectControlGroups=yes
RestrictAddressFamilies=AF_INET AF_INET6
CapabilityBoundingSet=
SystemCallFilter=@system-service @sandbox

[Install]
WantedBy=multi-user.target
"""
HOW = """The Radio's edge for %(domain)s

1. DNS: the name %(domain)s points at this server. A certificate for it:  certbot certonly --webroot … -d %(domain)s
2. As root:
     mkdir -p /opt/ruach-radio && cp -r radio_tower.py public /opt/ruach-radio/
     cp ruach-radio-edge.service /etc/systemd/system/
     cp radio.conf /etc/nginx/conf.d/          (a site of your own beside it stays as it is)
     install -m 600 /dev/stdin /etc/ruach-radio.token      then paste the token the Studio showed, Enter, Ctrl-D
     systemctl daemon-reload && systemctl enable --now ruach-radio-edge
     nginx -t && systemctl reload nginx
3. In the Studio: the Broadcaster, Page, For the world: the name %(domain)s, then Send the station there.
4. From this server these must all fail; if one answers, the server sees more of your home than the radio:
     for p in 7777 7443 7780 7781 41870; do curl -m 3 http://ADDRESS-OF-THE-STUDIO:$p/ && echo "port $p answers"; done
An update of the Studio may bring a newer radio_tower.py and a newer page: copy both (radio_tower.py, public/) over the old ones and restart the unit. The listeners' players come back by themselves.
"""


def conf(domain, where="edge", port=8000, upstream=""):
    domain = str(domain or "").strip().lower()
    if not DOMAIN.fullmatch(domain):
        raise ValueError("a domain's name is wanted: radio.example.org")
    if where not in ("edge", "here", "elsewhere"):
        raise ValueError("where nginx stands: edge, here or elsewhere")
    if where != "elsewhere":
        upstream = f"127.0.0.1:{int(port)}"
    elif not re.fullmatch(r"[A-Za-z0-9.-]+:\d{2,5}|\[[0-9a-fA-F:]+\]:\d{2,5}", upstream or ""):
        raise ValueError("the end of the tunnel to the Studio's machine is wanted: ADDRESS:PORT")
    if upstream.rsplit(":", 1)[-1] in ("7777", "7443", "7780", "7781", "41870"):
        raise ValueError("this is a port of the Studio itself: the radio's own port is wanted")
    return CONF % {"domain": domain, "upstream": upstream, "feed": FEED if where == "edge" else NO_FEED}


def unit(domain, port=8000, seats=1000):
    return UNIT % {"domain": domain, "port": int(port), "seats": int(seats)}


def bundle(public, domain, port=8000, seats=1000):
    """the edge in one .tar.gz; the token is never in it"""
    out = io.BytesIO()
    c = conf(domain, "edge", port)
    with tarfile.open(fileobj=out, mode="w:gz") as t:
        def add(name, data, mode=0o644):
            i = tarfile.TarInfo("ruach-radio-edge/" + name)
            i.size, i.mode = len(data), mode
            t.addfile(i, io.BytesIO(data))
        add("radio_tower.py", (HERE / "radio_tower.py").read_bytes(), 0o755)
        add("radio.conf", c.encode())
        add("ruach-radio-edge.service", unit(domain, port, seats).encode())
        add("HOW.txt", (HOW % {"domain": domain}).encode())
        for p in sorted(Path(public).iterdir()) if Path(public).is_dir() else []:
            if p.is_file() and not p.name.startswith("."):
                add("public/" + p.name, p.read_bytes())
    return out.getvalue()


if __name__ == "__main__":
    print(conf(sys.argv[1] if len(sys.argv) > 1 else "", sys.argv[2] if len(sys.argv) > 2 else "edge", upstream=sys.argv[3] if len(sys.argv) > 3 else ""))      # radio.example.org elsewhere 192.0.2.7:8000

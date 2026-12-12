# rounds-eg.com: the landing page (Compose project rounds-landing). Resolves at request time,
# so the main Nginx still starts while the landing containers are down.
resolver 127.0.0.11 valid=10s ipv6=off;
client_max_body_size 8k;

location /.well-known/acme-challenge/ { root /var/www/certbot; }

location / {
    set $landing http://rounds-landing-web:80;
    proxy_pass $landing;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $remote_addr;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_read_timeout 30s;
}

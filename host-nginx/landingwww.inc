# www.rounds-eg.com: sends visitors to rounds-eg.com.
location /.well-known/acme-challenge/ { root /var/www/certbot; }
location / { return 301 https://rounds-eg.com$request_uri; }

---
name: lets-encrypt
description: setup_letsencrypt refuses without dns_multitenant set, stops nginx before invoking certbot, and on a certbot failure restarts nginx and returns leaving no certificate written; wildcard SSL writes into common_site_config.json instead of any site's config.
triggers: ["setup_letsencrypt", "lets-encrypt", "wildcard-ssl", "dns_multitenant", "certbot", "ssl certificate site broken"]
product: bench
---

# Lets encrypt

## paths

bench/config/lets_encrypt.py — setup_letsencrypt, run_certbot_and_setup_ssl, setup_crontab, get_certbot_path, setup_wildcard_ssl
bench/cli.py — cmd_requires_root
bench/config/nginx.py — ssl_certificate, ssl_certificate_key template inputs

## rules

MUST set dns_multitenant truthy in the bench's config before "bench setup lets-encrypt" or "bench setup wildcard-ssl"; both return immediately, printing that SSL needs DNS Multitenancy, when it is falsy.
MUST register a custom domain with "bench setup add-domain" before requesting lets-encrypt for it; setup_letsencrypt returns naming the missing domain, or that SSL for it already exists, without touching nginx.
MUST expect nginx to stop before certbot runs; on a certbot failure nginx is restarted and the call returns WITHOUT writing any ssl_certificate config.
MUST install certbot on the machine bench runs on; its absence is caught by the same failure path that restarts nginx and reports the problem.
MUST expect a successful run to write ssl_certificate and ssl_certificate_key under /etc/letsencrypt/live/<domain-or-site>/ into the site's config, then regenerate nginx.conf and start nginx.
MUST expect the renewal job to be installed into the ROOT crontab, daily, replacing any prior job sharing its comment.
NEVER expect wildcard SSL to touch any site's config; it writes under a "wildcard" key in common_site_config.json instead.
MUST expect wildcard SSL's certbot call to use manual DNS-challenge mode, which blocks for a manual DNS TXT record unless a --server automation endpoint is supplied.
MUST run "bench setup lets-encrypt", "bench setup wildcard-ssl" and "bench renew-lets-encrypt" as root.

## values

config path: /etc/letsencrypt/configs/<domain-or-site>.cfg
cert path: /etc/letsencrypt/live/<domain-or-site>/{fullchain.pem,privkey.pem}
gate: dns_multitenant truthy in bench conf
renewal job: root crontab, daily, comment "Renew lets-encrypt every month"

## how

nginx.py only ever consumes an ssl_certificate already present in a site's or the wildcard config; it never obtains one. Obtaining one is lets_encrypt.py's job, and it is destructive by default: it stops the live nginx service for the certbot call, and on failure it restarts nginx but leaves the site with no certificate configured — a partial run is a silent no-op rather than a broken state. The dns_multitenant gate is checked before anything else, so the common miss ("You cannot setup SSL without DNS Multitenancy") is a config flag, not a certbot or DNS problem.

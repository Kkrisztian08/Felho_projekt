# Docker Swarm – Többkonténeres Feladatkezelő Alkalmazás

## Architektúra
- **Frontend (`nginx:1.27.0-alpine`):** Statikus webes felület és reverse proxy (`8080`-as port publikálva).
- **Backend (`kkrisz08/swarm-todo-backend:1.0.0`):** Saját Dockerfile-ból épített Python Flask + Gunicorn REST API (2 replikával, healthcheckkel).
- **Adatbázis (`postgres:16.3-alpine`):** Relációs adatbázis tartós `pg_data` volume-mal, jelszókezelés `Docker secret` segítségével, belső `overlay` hálózaton.

## Telepítés lépései
1. `docker swarm init`
2. `"TitkosJelszo123" | docker secret create db_password -`
3. `docker stack deploy -c stack.yml projekt`
4. Külső elérés: `cloudflared tunnel --url http://localhost:8080`

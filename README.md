# Műszaki projektdokumentáció – Többrétegű feladatkezelő Docker Swarm környezetben

**Tantárgy:** Felhő architektúrák és szolgáltatásmenedzsment  
**Készítette:** Kovács Krisztián

---

## 1. A projekt célja és áttekintése

A projekt célja egy modern, mikroszolgáltatás-alapú, hibatűrő és horizontálisan skálázható feladatkezelő (To-Do) webalkalmazás megtervezése, konténerizálása és üzembe helyezése Docker Swarm fürtözési (*orchestration*) környezetben. A rendszer három független szolgáltatásból (frontend, backend, adatbázis) épül fel, biztosítja az adatok perzisztens tárolását, a titkosított hitelesítőadat-kezelést, a belső terheléselosztást, valamint a biztonságos külső elérést publikus IP-cím és tűzfal-portnyitás nélkül.

| Komponens / Erőforrás | Azonosító / Érték | Szerepkör |
| :--- | :--- | :--- |
| **GitHub Repository** | `https://github.com/Kkrisztian08/Felho_projekt` | Forráskód, Dockerfile és `stack.yml` verziókövetése |
| **Docker Hub Image** | `kkrisz08/swarm-todo-backend:1.0.0` | Saját készítésű Python/Flask REST API konténerkép |
| **Frontend Service** | `projekt_frontend` (`nginx:1.27.0-alpine`) | Statikus UI kiszolgálása és reverse proxy (1 replika) |
| **Backend Service** | `projekt_backend` (saját image) | Üzleti logika, REST végpontok, terheléselosztás (2 replika) |
| **Database Service** | `projekt_db` (`postgres:16.3-alpine`) | Relációs adattárolás tartós volume-mal (1 replika) |
| **Külső elérés** | Cloudflare Tunnel (`cloudflared`) | HTTPS kivezetés helyi `localhost:8080` portról |

---

## 2. Rendszerarchitektúra és hálózati felépítés

```text
+-------------------------------------------------------------------------+
|                       KÜLSŐ FELHASZNÁLÓ (Böngésző)                      |
+------------------------------------+------------------------------------+
                                     | HTTPS (Cloudflare Quick Tunnel)
                                     v
+-------------------------------------------------------------------------+
|                     GAZDAGÉP / DOCKER SWARM NODE                        |
|                        Publikált port: *:8080 -> 80                     |
|                                                                         |
|  +-------------------------------------------------------------------+  |
|  |                 OVERLAY HÁLÓZAT (projekt_app_net)                 |  |
|  |                                                                   |  |
|  |   +---------------------------+                                   |  |
|  |   |     projekt_frontend      |  <-- Docker Configs:              |  |
|  |   |   (nginx:1.27.0-alpine)   |      (nginx_conf, index_html)     |  |
|  |   +-------------+-------------+                                   |  |
|  |                 | /api/* (DNS: 127.0.0.11 + Swarm Routing Mesh)   |  |
|  |        +--------+--------+                                        |  |
|  |        v                 v                                        |  |
|  |  +-----------+     +-----------+                                  |  |
|  |  | backend.1 |     | backend.2 |  <-- Docker Secret:              |  |
|  |  |  (Flask)  |     |  (Flask)  |      (/run/secrets/db_password)  |  |
|  |  +-----+-----+     +-----+-----+                                  |  |
|  |        +--------+--------+                                        |  |
|  |                 | PostgreSQL (5432/tcp)                           |  |
|  |                 v                                                 |  |
|  |   +---------------------------+                                   |  |
|  |   |        projekt_db         |  <-- Docker Secret (db_password)  |  |
|  |   |   (postgres:16.3-alpine)  |  <-- Docker Volume (pg_data)      |  |
|  |   +---------------------------+                                   |  |
|  +-------------------------------------------------------------------+  |
+-------------------------------------------------------------------------+
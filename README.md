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

A teljes infrastruktúra a `stack.yml` fájlban deklaratív módon (*Infrastructure as Code*) került definiálásra. A komponensek egy elkülönített, titkosítható `overlay` típusú virtuális hálózaton (`app_net`) kommunikálnak egymással, így kizárólag a frontend szolgáltatás 80-as portja van publikálva a gazdagép `8080`-as portjára.

* **Prezentációs réteg (`projekt_frontend`):** Nginx 1.27.0 Alpine konténer, amely az `index.html` felületet szolgálja ki, az `/api/` kezdetű HTTP kéréseket pedig a Docker Swarm beépített belső DNS-szerverén (`127.0.0.11`) keresztül irányítja tovább a backend szolgáltatás felé.
* **Alkalmazás réteg (`projekt_backend`):** Python 3.11-slim alapú Flask + Gunicorn szerver, amely alapértelmezetten 2 replikában fut. A Swarm belső Routing Mesh mechanizmusa automatikusan (round-robin elven) osztja el a beérkező kéréseket a példányok között. Minden API válasz tartalmazza a kiszolgáló konténer azonosítóját (`hostname`), ami vizuálisan igazolja a terheléselosztást.
* **Adatbázis réteg (`projekt_db`):** PostgreSQL 16.3 Alpine konténer, amely a `tododb` adatbázisban tárolja a feladatokat. A konténer törlése vagy újraindulása esetére a `pg_data` nevű Docker Volume garantálja az adatmegőrzést.

---

## 3. Megvalósítási lépések

### 3.1. Saját Backend Image elkészítése és publikálása
A backend alkalmazás (`backend/app.py`) REST végpontokat (`/api/todos` GET, POST, DELETE és `/api/health` GET) biztosít, és induláskor automatikusan létrehozza a szükséges adatbázistáblát, amennyiben az még nem létezik. A konténerkép kis méretű (58,18 MB) `python:3.11-slim` alapra épült, és feltöltésre került a Docker Hub nyilvános tárhelyére:

```bash
docker build -t kkrisz08/swarm-todo-backend:1.0.0 ./backend
docker push kkrisz08/swarm-todo-backend:1.0.0
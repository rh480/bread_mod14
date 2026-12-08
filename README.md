# Calculations App: BREAD with FastAPI, JWT and PostgreSQL

A secure, tested and containerized web app where registered users can **Browse, Read, Edit, Add and
Delete** their own calculations (addition, subtraction, multiplication, division).


**Docker Hub** | <https://hub.docker.com/r/rh48/601_module14> |

**GitHub repo** | <https://github.com/rh480/bread_mod14> |


---

# Screenshots

GitHub Actions:
![GitHub Actions](/Screenshots/Mod14GitHubActions.png)


Docker:
![Playwright Tests](/Screenshots/Mod14DockerSS.png)

## BREAD Operations:

Adding Calculation:
![Addition Calculation](/Screenshots/Mod14AdditionCalculation.png)

Browse:
![History](/Screenshots/Mod14Browse.png)

Read:
![View Calculation](/Screenshots/Mod14ViewPage.png)

Edit:
![Edit Calculation](/Screenshots/Mod14EditChanges.png)

![Edit Calculation](/Screenshots/Mod14SavedChanges.png)

Delete:
![Delete Calculation](/Screenshots/Mod14Delete.png)

Validation Errors:
![Using letters isn't valid error](/Screenshots/Mod14lettersnotvalid.png)

![Division by 0 error](/Screenshots/Mod14Divisionby0.png)

---

# 📦 Project Setup

---

# 🧩 1. Install Homebrew (Mac Only)

> Skip this step if you're on Windows.

Homebrew is a package manager for macOS.  
You’ll use it to easily install Git, Python, Docker, etc.

**Install Homebrew:**

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

**Verify Homebrew:**

```bash
brew --version
```

If you see a version number, you're good to go.

---

# 🧩 2. Install and Configure Git

## Install Git

- **MacOS (using Homebrew)**

```bash
brew install git
```

- **Windows**

Download and install [Git for Windows](https://git-scm.com/download/win).  
Accept the default options during installation.

**Verify Git:**

```bash
git --version
```

---

## Configure Git Globals

Set your name and email so Git tracks your commits properly:

```bash
git config --global user.name "Your Name"
git config --global user.email "your_email@example.com"
```

Confirm the settings:

```bash
git config --list
```

---

## Generate SSH Keys and Connect to GitHub

> Only do this once per machine.

1. Generate a new SSH key:

```bash
ssh-keygen -t ed25519 -C "your_email@example.com"
```

(Press Enter at all prompts.)

2. Start the SSH agent:

```bash
eval "$(ssh-agent -s)"
```

3. Add the SSH private key to the agent:

```bash
ssh-add ~/.ssh/id_ed25519
```

4. Copy your SSH public key:

- **Mac/Linux:**

```bash
cat ~/.ssh/id_ed25519.pub | pbcopy
```

- **Windows (Git Bash):**

```bash
cat ~/.ssh/id_ed25519.pub | clip
```

5. Add the key to your GitHub account:
   - Go to [GitHub SSH Settings](https://github.com/settings/keys)
   - Click **New SSH Key**, paste the key, save.

6. Test the connection:

```bash
ssh -T git@github.com
```

You should see a success message.

---

# 🧩 3. Clone the Repository

Now you can safely clone the course project:

```bash
git clone https://github.com/rh480/bread_mod14.git
cd bread_mod14
```

---

# 🛠️ 4. Install Python 3.12

## Install Python

- **MacOS (Homebrew)**

```bash
brew install python@3.12
```

- **Windows**

Download and install [Python for Windows](https://www.python.org/downloads/).  
✅ Make sure you **check the box** `Add Python to PATH` during setup.

**Verify Python:**

```bash
python3 --version
```
or
```bash
python --version
```

Python 3.11 or newer is required (the project is built and tested on 3.12).

---

## Create and Activate a Virtual Environment

(Optional but recommended)

```bash
python3.12 -m venv venv
source venv/bin/activate   # Mac/Linux
venv\Scripts\activate.bat  # Windows
```

### Install Required Packages

```bash
pip install -r requirements.txt
playwright install chromium
```

---

# 🐳 5. Docker Setup

Docker is used to run the app together with its PostgreSQL database.

## Install Docker

- [Install Docker Desktop for Mac](https://www.docker.com/products/docker-desktop/)
- [Install Docker Desktop for Windows](https://www.docker.com/products/docker-desktop/)

## Build and Run with Docker Compose

```bash
docker compose up --build
```

| Service | URL |
|---|---|
| App | <http://localhost:8000> |
| API docs (Swagger) | <http://localhost:8000/docs> |
| pgAdmin | <http://localhost:5050> (`admin@example.com` / `admin`) |

Stop everything with `docker compose down` (add `-v` to also delete the database volume).

## Docker Hub

The image is published automatically by GitHub Actions on every push to `main`:

<https://hub.docker.com/r/rh48/601_module14>

```bash
docker pull rh48/601_module14:latest
```

The image needs a reachable PostgreSQL database and JWT secrets, so `docker compose up` above is the
easiest way to run everything together.

---

# 🚀 6. Running the Project

**With Docker (recommended):**

```bash
docker compose up --build
```

Then open <http://localhost:8000/register>, create an account, log in, and use the dashboard to
**Add** a calculation, **Browse** your history, **Read** (View) the details, **Edit** and **Delete**.

---

# 🧪 7. Running the Tests

> **Warning:** the tests drop and recreate every table in the database that `DATABASE_URL` points
> to. The default is the *development* database, so always point it at the test database as shown.

```bash
docker compose up -d db                                   # start PostgreSQL

export DATABASE_URL=postgresql://postgres:postgres@localhost:5432/fastapi_test_db
                                                          # Windows PowerShell: $env:DATABASE_URL="postgresql://..."

pytest tests/unit tests/integration                       # logic, schemas, database
pytest tests/e2e                                          # starts the server, drives a real browser
pytest                                                    # everything, with a coverage report
```

If `fastapi_test_db` does not exist yet, create it once:

```bash
docker compose exec db psql -U postgres -c "CREATE DATABASE fastapi_test_db;"
```

### What is tested

| Level | Location | Covers |
|---|---|---|
| Unit | `tests/unit/` | The add / subtract / multiply / divide functions |
| Integration | `tests/integration/` | Models, schemas, database access, password hashing, JWT, auth dependencies |
| E2E, browser (Playwright) | `tests/e2e/test_fastapi_calculator.py` | Add / browse / read / edit / delete through the UI. **Negative:** invalid input (non-numeric, too few numbers, divide by zero), wrong password, protected pages when logged out, invalid token, another user's calculation, missing and malformed ids |
| E2E, API | `tests/e2e/test_fastapi_calculator.py` | Auth required on every endpoint (401), invalid payloads (422), divide by zero on edit (400), cross-user read/edit/delete (404), malformed ids (400) |

---

# 🔄 8. CI/CD (GitHub Actions)

[`.github/workflows/test.yml`](.github/workflows/test.yml) runs on every push and pull request to `main`:

1. **test:** starts PostgreSQL as a service container, installs dependencies and Chromium, then runs the unit, integration and end-to-end tests.
2. **security:** builds the Docker image and scans it with Trivy (fails on fixable HIGH/CRITICAL findings).
3. **deploy** (pushes to `main` only): logs in to Docker Hub and pushes the image tagged `latest`
   and with the commit SHA.

Required repository secrets (*Settings → Secrets and variables → Actions*):

| Secret | Value |
|---|---|
| `DOCKERHUB_USERNAME` | Your Docker Hub username |
| `DOCKERHUB_TOKEN` | A Docker Hub access token with read/write permission |

---

# 📝 7. Submission Instructions

After finishing your work:

```bash
git add .
git commit -m "Complete Module X"
git push origin main
```

Then submit the GitHub repository link as instructed.

---

# 🔥 Useful Commands Cheat Sheet

| Action                         | Command                                          |
| ------------------------------- | ------------------------------------------------ |
| Install Homebrew (Mac)          | `/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"` |
| Install Git                     | `brew install git` or Git for Windows installer |
| Configure Git Global Username  | `git config --global user.name "Your Name"`      |
| Configure Git Global Email     | `git config --global user.email "you@example.com"` |
| Clone Repository                | `git clone https://github.com/rh480/bread_mod14.git` |
| Create Virtual Environment     | `python3.12 -m venv venv`                        |
| Activate Virtual Environment   | `source venv/bin/activate` / `venv\Scripts\activate.bat` |
| Install Python Packages        | `pip install -r requirements.txt`               |
| Run the App (with database)     | `docker compose up --build`                     |
| Run the Tests                   | `pytest` (with `DATABASE_URL` set to the test database) |
| Pull the Published Image        | `docker pull rh48/601_module14:latest`          |
| Push Code to GitHub             | `git add . && git commit -m "message" && git push` |

---

# 📋 Notes

- Install **Homebrew** first on Mac.
- Install and configure **Git** and **SSH** before cloning.
- Use **Python 3.12** and **virtual environments** for Python projects.
- **Docker** is used to run the app and its database.
- Tests wipe the database in `DATABASE_URL`, so use the test database.

---

# 📎 Quick Links

- [Homebrew](https://brew.sh/)
- [Git Downloads](https://git-scm.com/downloads)
- [Python Downloads](https://www.python.org/downloads/)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- [GitHub SSH Setup Guide](https://docs.github.com/en/authentication/connecting-to-github-with-ssh)
- [Docker Hub image](https://hub.docker.com/r/rh48/601_module14)
- [GitHub repository](https://github.com/rh480/bread_mod14)

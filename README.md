<div align="center">

# 🐾 PetCare Cloud

### Cloud-based animal shelter and adoption management platform

![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-000000?style=for-the-badge&logo=flask&logoColor=white)
![Microsoft Azure](https://img.shields.io/badge/Microsoft_Azure-0078D4?style=for-the-badge&logo=microsoftazure&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)

</div>

---

## 📖 About the Project

PetCare Cloud is a web application designed to help animal shelters manage rescued animals, medical records, veterinarians and adoption workflows.

The application can run entirely on a local machine using JSON files and local storage, or connect to Microsoft Azure services without changing the main codebase.

This repository is published as part of my software development portfolio.

---

## 📸 Screenshots

<p align="center">
  <img src="docs/screenshots/dashboard.png" alt="PetCare dashboard" width="48%">
  <img src="docs/screenshots/animal-details.png" alt="Animal details" width="48%">
</p>

> Screenshots will be added after the public version is fully configured.

---

## ✨ Main Features

- User registration and authentication
- Administrator and standard user roles
- Animal registration and management
- Medical history for each animal
- Veterinarian management
- Adoption status tracking
- Photo and document uploads
- REST API for animal records
- Local or cloud-based persistence
- Local filesystem or Azure Blob Storage
- Infrastructure deployment with Bicep
- Continuous deployment through GitHub Actions

---

## 🏗️ Architecture

```mermaid
flowchart LR
    Client[Browser / REST Client] --> App[Flask Application]

    App --> Repository{Repository Provider}
    Repository --> JSON[Local JSON Files]
    Repository --> Cosmos[Azure Cosmos DB]

    App --> Storage{Storage Provider}
    Storage --> Local[Local Filesystem]
    Storage --> Blob[Azure Blob Storage]

    App --> Function[Azure Function]
```

The persistence and storage providers are selected through environment variables. This allows the same application to run locally or with Azure services.

---

## 🛠️ Tech Stack

| Area | Technologies |
|---|---|
| Backend | Python 3.11, Flask |
| Frontend | HTML5, CSS3, JavaScript |
| Cloud | Azure App Service, Cosmos DB, Blob Storage, Azure Functions |
| Infrastructure | Bicep |
| CI/CD | GitHub Actions |
| Containerization | Docker |
| API | REST |

---

## 📋 Requirements

- Python 3.11 or newer
- `pip`
- Docker, optional
- Microsoft Azure subscription, optional

Azure is only required when using the cloud-backed providers.

---

## ⚙️ Installation

Clone the repository:

```bash
git clone https://github.com/dyzern/petcare-cloud.git
cd petcare-cloud
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it:

```bash
# Windows
.venv\Scripts\activate

# Linux / macOS
source .venv/bin/activate
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

---

## 🔐 Configuration

Create a local environment file:

```bash
cp .env.example .env
```

Update the values according to the environment where the application will run.

| Variable | Description | Default |
|---|---|---|
| `SECRET_KEY` | Flask session secret | Generated locally |
| `ANIMAL_REPOSITORY_PROVIDER` | `json` or `cosmos` | `json` |
| `PHOTO_STORAGE_PROVIDER` | `local` or `blob` | `local` |
| `ANIMALS_FILE` | Animal JSON file | `app/data/animals.json` |
| `VETS_FILE` | Veterinarian JSON file | `app/data/vets.json` |
| `USERS_FILE` | User JSON file | `app/data/users.json` |
| `LOCAL_PHOTOS_DIR` | Local upload directory | `app/static/photos` |
| `COSMOSDB_URL` | Cosmos DB endpoint | — |
| `COSMOSDB_KEY` | Cosmos DB access key | — |
| `COSMOSDB_DATABASE` | Cosmos DB database name | — |
| `BLOB_ACCOUNT_URL` | Blob Storage account URL | — |
| `BLOB_CONNECTION_STRING` | Blob Storage connection string | — |

Never commit `.env`, access keys or production connection strings.

---

## ▶️ Running the Application

### Local mode

```bash
python app.py
```

Open:

```text
http://localhost:5000
```

### Docker

```bash
docker build -t petcare-cloud .
docker run --env-file .env -p 5000:5000 petcare-cloud
```

---

## 👤 Demo Access

The public portfolio version includes fictional demonstration accounts.

| Role | Email | Password |
|---|---|---|
| Administrator | `admin@petcare.pt` | `PetCare123!` |
| User | Defined in demo data | `Demo123!` |

These credentials are intended exclusively for local demonstrations.

---

## 🔌 API Endpoints

| Method | Route | Description |
|---|---|---|
| `GET` | `/api/animals/` | List all animals |
| `POST` | `/api/animals/` | Create an animal |
| `GET` | `/api/animals/<id>` | Retrieve an animal |
| `PATCH` | `/api/animals/<id>` | Update an animal |
| `DELETE` | `/api/animals/<id>` | Delete an animal |
| `POST` | `/api/animals/<id>/medical-records` | Add a medical record |
| `GET` | `/health` | Application health check |

---

## ⚠️ Known Limitations

- Form submissions do not currently include CSRF protection.
- Automated test coverage is still limited.
- The reporting workload in the Azure Function is not yet complete.
- Demo credentials must be disabled or replaced before a real deployment.

---

## 🚀 Future Improvements

- Add CSRF protection
- Expand server-side input validation
- Add automated unit and integration tests
- Complete the Azure Function reporting workflow
- Support PDF document uploads
- Add structured logging and monitoring
- Add role-based permissions for additional shelter workflows

---

## 👤 Author

**Ruben Gonçalves**

This project is published for portfolio and educational purposes.
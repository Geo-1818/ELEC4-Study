# CS-26: Tree Planting Program Monitoring and Survival Rate Report

This repository contains the shared Flask application for Group 10. Ian Sangalang owns the backend scope described in `docs/IAN_MODULE_DOCUMENTATION.md`.

## Backend setup

1. Create a virtual environment:
   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and change the secrets.
3. Initialize and seed the SQLite database:
   ```powershell
   flask --app run.py init-db
   python seed.py
   ```
4. Run the API:
   ```powershell
   python run.py
   ```

The API is available at `http://127.0.0.1:5050/api`. Set `PORT` to override the local development port.

## Development accounts

- Administrator: `admin` / `Admin123!`
- Member: `member` / `Member123!`

Development credentials are only for local demo data. Set `SEED_ADMIN_PASSWORD` and `SEED_MEMBER_PASSWORD` to change them before seeding.

## Tests

```powershell
python -m pytest tests -q
```

## API documentation

See `docs/IAN_MODULE_DOCUMENTATION.md` for endpoint names, JSON formats, authentication, and the survival calculation.

## Frontend

- Start the Flask application with `python run.py`.
- Open `http://127.0.0.1:5050/login`.
- Use the development administrator or member account listed above.
- Frontend ownership and page documentation are recorded in `docs/HEART_MODULE_DOCUMENTATION.md`.

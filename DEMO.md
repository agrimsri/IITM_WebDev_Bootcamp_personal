# Demo Walkthrough

Use this short path for a live demo of the finished Household Services app.

## 1. Start the app

```bash
source .venv/bin/activate
python run.py
```

Open `http://127.0.0.1:5000/`.

## 2. Admin overview

Log in as `admin@example.com` / `admin123`.

- Open Dashboard and show platform counts.
- Open Categories and show active service categories.
- Open Professionals and show approved professionals.
- Open Requests and assign a Pending request to a matching professional.

## 3. Customer journey

Log out, then log in as `customer@example.com` / `customer123`.

- Browse services.
- Create a new request.
- Open My Requests and show the Pending request.
- Open History and show completed/cancelled requests.

## 4. Professional journey

Log out, then log in as `plumber@example.com` / `pro123`.

- Open Dashboard.
- Open My Jobs.
- Accept an Assigned job.
- Start the accepted job.
- Mark the in-progress job complete.
- Open History and show completed jobs.

## 5. Final check

Log back in as the customer and confirm My Requests shows the updated status.

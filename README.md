# Household Services Management System

A beginner-friendly Flask web application for managing household services.
Customers will be able to book services, professionals will be able to accept
work, and admins will manage categories, approvals, users, and service requests.

The project is built step by step in 7 days. Progress of each day is in a separate branch.

## Project Overview

- **Backend:** Flask with the application factory pattern
- **Database:** SQLite with Flask-SQLAlchemy
- **Authentication:** Flask-Login with Werkzeug password hashing
- **Frontend:** Jinja2 templates, Bootstrap 5, and custom CSS
- **Current status:** Day 7 completed

## Setup

Create and activate a virtual environment.

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies.

```bash
pip install -r requirements.txt
```

Run the app.

```bash
python run.py
```

`python run.py` creates the database tables and demo data automatically when
needed.

Open `http://127.0.0.1:5000/` in your browser.

## Demo Accounts

| Role | Email | Password |
|---|---|---|
| Admin | `admin@example.com` | `admin123` |
| Customer | `customer@example.com` | `customer123` |
| Customer | `ravi@example.com` | `customer123` |
| Professional | `plumber@example.com` | `pro123` |
| Professional | `cleaner@example.com` | `pro123` |

## Feature Summary

- Role-based login for admins, customers, and professionals
- Admin category management, approvals, suspensions, blacklists, and assignment
- Customer service browsing, booking, request tracking, cancellation, and history
- Professional job dashboard, job lifecycle actions, profile editing, and history
- Server-side search and filtering using standard HTML forms
- SQLite demo data seeded automatically through `run.py`

## Day-Wise Progress

### Day 1 - Project Skeleton, Environment, and Database Models

Day 1 sets up the base structure of the application. The app can now start,
render a landing page, and create the SQLite database tables.

What has been achieved:

- Created the Flask application structure inside `app/`.
- Added an application factory in `app/__init__.py`.
- Added shared Flask extensions in `app/extensions.py`.
- Added configuration in `app/config.py`.
- Created SQLAlchemy models for:
  - `User`
  - `Customer`
  - `Professional`
  - `ServiceCategory`
  - `ServiceRequest`
- Added the main route for `/` in `app/routes/main.py`.
- Added Bootstrap-based templates:
  - `app/templates/base.html`
  - `app/templates/index.html`
- Added custom CSS in `app/static/css/style.css`.
- Added `run.py`, which creates missing database tables before starting the app.
- Added `.gitignore` rules for virtual environments, cache files, `.env`, and
  the local `instance/` database folder.
- Added pinned Python dependencies in `requirements.txt`.

How to verify Day 1:

```bash
python run.py
```

Expected result:

- The Flask app starts successfully.
- The landing page opens at `http://127.0.0.1:5000/`.
- The local database file is created at `instance/app.db`.
- The database contains these tables: `user`, `customer`, `professional`,
  `service_category`, and `service_request`.

### Day 2 - Authentication and Role-Based Access

Day 2 adds registration, login, logout, role-based redirects, and simple
dashboard stubs for each role.

What has been achieved:

- Added Flask-Login user loading and login configuration.
- Updated `User` to inherit from `UserMixin`.
- Added `set_password()` and `check_password()` helpers using Werkzeug hashing.
- Added customer registration at `/auth/register/customer`.
- Added professional registration at `/auth/register/professional`.
- Professional accounts are created with `approval_status="pending"` and cannot
  log in until approved.
- Added login at `/auth/login`.
- Added logout at `/auth/logout`.
- Added role-based dashboard stubs:
  - `/admin/dashboard`
  - `/customer/dashboard`
  - `/professional/dashboard`
- Added simple role checks inside each dashboard route.
- Added dynamic navbar links for logged-in and logged-out users.
- Added automatic admin creation inside `run.py`.

How to verify Day 2:

```bash
python run.py
```

Default admin:

- Email: `admin@example.com`
- Password: `admin123`

Expected result:

- A customer can register and is redirected to the customer dashboard.
- A professional can register but must wait for admin approval before login.
- The default admin can log in and reach the admin dashboard.
- A logged-in customer is blocked from manually opening the admin dashboard.

### Day 3 - Admin Module

Day 3 adds the admin module. Admin users can now manage service categories,
approve professionals, suspend users, and view service requests.

What has been achieved:

- Added an `admin` blueprint in `app/routes/admin.py`.
- Moved the admin dashboard into the admin blueprint.
- Added dashboard statistics for:
  - total customers
  - total professionals
  - pending professional approvals
  - active service requests
  - completed service requests
- Added service category management:
  - list categories
  - add categories
  - edit categories
  - activate or deactivate categories
- Added professional management:
  - view professionals
  - approve pending professionals
  - reject pending professionals
  - suspend or restore professionals
  - blacklist or unblacklist professionals
- Added customer management:
  - view customers
  - suspend or restore customer login access
- Added a read-only admin service request list.
- Added reusable status badges for admin tables.

How to verify Day 3:

```bash
python run.py
```

Login as the default admin:

- Email: `admin@example.com`
- Password: `admin123`

Expected result:

- Admin can open `/admin/dashboard`.
- Admin can add, edit, deactivate, and reactivate a service category.
- Admin can approve a pending professional, allowing that professional to log in.
- Admin can suspend a customer, blocking that customer at login.
- Admin dashboard counts update after admin actions.

### Day 4 - Customer Module

Day 4 adds the customer module. Customers can now browse active services,
search/filter categories, create service requests, view their own requests, and
cancel requests that are still pending.

What has been achieved:

- Added a `customer` blueprint in `app/routes/customer.py`.
- Moved the customer dashboard into the customer blueprint.
- Added customer dashboard statistics for:
  - active requests
  - completed requests
  - cancelled requests
- Added service browsing at `/customer/browse`.
- Added server-side search by service name.
- Added server-side category filtering through query parameters.
- Added new service request creation at `/customer/requests/new`.
- Prefilled the request address from the customer profile.
- Added "My Requests" at `/customer/requests`.
- Added status badges and assigned professional display in the request table.
- Added cancel action for requests with `status="pending"`.
- Kept customer route protection simple with visible role checks.

How to verify Day 4:

```bash
python run.py
```

Expected result:

- A customer can log in and open `/customer/dashboard`.
- A customer can search for a service, such as `plumb`, from `/customer/browse`.
- A customer can create a request and see it listed as Pending in "My Requests".
- The Cancel button appears only for pending requests.
- Cancelling a pending request changes its status to Cancelled.

### Day 5 - Professional Module

Day 5 adds the professional module and the job lifecycle. Admins can assign
pending requests to approved professionals, and professionals can move jobs
through the work states.

What has been achieved:

- Added a `professional` blueprint in `app/routes/professional.py`.
- Moved the professional dashboard into the professional blueprint.
- Added admin assignment on `/admin/requests`.
- Assignment only shows approved, active, non-suspended professionals from the
  same service category as the request.
- Added professional dashboard statistics for:
  - assigned jobs
  - in-progress jobs
  - completed jobs
- Added "My Jobs" at `/professional/requests`.
- Added job actions:
  - accept assigned job
  - reject assigned job
  - start accepted job
  - complete in-progress job
- Rejecting a job unassigns the professional and returns the request to Pending.
- Added customer contact details to the professional job table.
- Added professional profile view/edit at `/professional/profile`.
- Kept service category fixed after approval so category eligibility remains
  admin-controlled.

How to verify Day 5:

```bash
python run.py
```

Expected result:

- Admin can assign a pending request to an approved matching professional.
- Assigned professional can see the request in "My Jobs".
- Professional can Accept, Start Job, and Mark Complete.
- Professional can Reject an assigned job, which returns it to Pending.
- Customer "My Requests" reflects live status changes.

### Day 6 - Search, Validation, and Status Rules

Day 6 adds search, filtering, validation, and history views. The app now gives
each role better ways to find records and protects common bad inputs.

What has been achieved:

- Added admin search/filter for professionals by name, email, and approval status.
- Added admin search/filter for customers by name, email, and account status.
- Added admin search/filter for requests by customer, professional, service,
  description, or status.
- Added professional job filtering by status and requested date range.
- Added simple email validation during registration.
- Added duplicate email handling for both customer and professional registration.
- Added past-date validation for new customer service requests.
- Added category deactivation protection when active requests exist.
- Added customer service history at `/customer/history`.
- Added professional completed job history at `/professional/history`.
- Kept validation in plain Python with flash messages, so the code remains easy
  for first-time builders to read.

How to verify Day 6:

```bash
python run.py
```

Expected result:

- Admin can find a professional by partial name or email.
- Admin can filter requests by status.
- Registering with an invalid or duplicate email shows a clear error.
- Creating a request with a past date is rejected.
- Customer history shows only Completed and Cancelled requests.
- Professional history shows only Completed jobs.

### Day 7 - Polish and Final Review

Day 7 turns the app into a demo-ready project. It improves the UI consistency,
adds useful sample data, and documents how to walk through the finished system.

What has been achieved:

- Added role-colored navbar accents for admin, customer, professional, and public views.
- Improved shared panel, table, form, and button styling.
- Expanded automatic demo seeding inside `run.py`.
- Added five realistic service categories.
- Added demo customers and approved professionals.
- Added sample requests across every major status:
  - pending
  - assigned
  - accepted
  - in progress
  - completed
  - cancelled
- Confirmed dependencies are pinned in `requirements.txt`.
- Added demo accounts to the README.
- Added `DEMO.md` with a simple walkthrough script.

How to verify Day 7:

```bash
python run.py
```

Expected result:

- The app starts with demo data available.
- Admin can inspect categories, users, and requests.
- Customer and professional demo accounts can log in.
- The end-to-end flow is demoable from booking through completion.

## Database Note

The app uses SQLite. When `python run.py` starts, it creates missing tables in
`instance/app.db` from the models in `app/models.py`. It also seeds demo data
if the matching records do not already exist.

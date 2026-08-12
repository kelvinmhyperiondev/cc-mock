# Climb Credit mock API

This small Flask application imitates the Climb Credit applications endpoint used
by VLE. It contains synthetic data only.

## Run locally

Create an isolated environment from this directory:

```bash
cd ~/climb-credit-mock
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python app.py
```

The endpoint will be available at:

```text
http://127.0.0.1:5000/api/v1/applications
```

Check it with:

```bash
curl \
  "http://127.0.0.1:5000/api/v1/applications?page=1&limit=2&sort_by=LAST_UPDATED&sort_direction=DESC"
```

The data is loaded from `applications.json` on every request. Its synthetic
records reproduce the full object shape observed in the real Climb Credit data.
Edit that file to add applications or simulate status changes. Use ISO UTC
timestamps such as `2026-08-12T09:30:00.000Z`.

## Connect a local VLE

The VLE appends `/v1/applications`, so store the URL without that suffix:

```python
from external.models import KeyValueStore

KeyValueStore.set(
    "climb_credit_api_base_url",
    "http://127.0.0.1:5000/api",
)
```

The mock currently accepts requests without validating `API-KEY`. The VLE still
sends its configured header, so do not point production at this service or send
a real Climb Credit API key to a publicly hosted mock.

## Host it

Deploy this directory as a standalone Python web service with:

- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn --bind 0.0.0.0:$PORT app:app`

After deployment, if the public endpoint is
`https://climb-mock.example.com/api/v1/applications`, set the KeyValueStore value
to `https://climb-mock.example.com/api`.

## Exercise the polling lifecycle

1. In devel only, empty `ClimbCreditApplicationState` and run the poll. All mock
   records should be baselined without notifications.
2. Change an existing record's status and set `lastUpdatedDate` to the current UTC
   time.
3. Run the poll again. VLE should detect the transition and notify the configured
   test Chat space.

Avoid the `ASKED TO RE-APPLY WITH A CO-BORROWER` status until test email routing
is safe: that status also triggers the applicant email workflow.

## Run mock API tests

```bash
cd ~/climb-credit-mock
.venv/bin/python -m unittest -v test_app.py
```

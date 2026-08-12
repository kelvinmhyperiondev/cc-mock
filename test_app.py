import json
import tempfile
import unittest
from pathlib import Path

from app import DEFAULT_DATA_FILE, create_app


class ClimbCreditMockApiTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.data_file = Path(self.temporary_directory.name) / "applications.json"
        self.data_file.write_text(
            json.dumps(
                [
                    self.application("OLDER", "2026-08-10T08:00:00Z"),
                    self.application("NEWER", "2026-08-11T08:00:00Z"),
                ]
            ),
            encoding="utf-8",
        )
        app = create_app(data_file=self.data_file, api_key="test-key")
        app.config["TESTING"] = True
        self.client = app.test_client()

    def tearDown(self):
        self.temporary_directory.cleanup()

    @staticmethod
    def application(reference, last_updated):
        return {
            "application": {
                "ref": reference,
                "status": "CURRENTLY PROCESSING",
                "applicationSubmissionDate": last_updated,
                "lastUpdatedDate": last_updated,
            },
            "customer": {
                "firstName": "Test",
                "lastName": "Applicant",
                "email": f"{reference.lower()}@example.com",
            },
        }

    def test_endpoint_is_available_without_api_key(self):
        response = self.client.get("/api/v1/applications")

        self.assertEqual(response.status_code, 200)

    def test_sorts_and_paginates_applications(self):
        response = self.client.get(
            "/api/v1/applications",
            headers={"API-KEY": "test-key"},
            query_string={
                "page": 1,
                "limit": 1,
                "sort_by": "LAST_UPDATED",
                "sort_direction": "DESC",
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["data"]["results"][0]["application"]["ref"], "NEWER")
        self.assertEqual(payload["data"]["nextPage"], 2)
        self.assertEqual(payload["data"]["totalRecords"], 2)

    def test_default_fixture_matches_actual_record_shape(self):
        records = json.loads(DEFAULT_DATA_FILE.read_text(encoding="utf-8"))
        expected_statuses = {
            "Application approved & accepted",
            "Application approved, pending acceptance",
            "Application incomplete",
            "Asked to re-apply with a co-borrower",
            "Currently processing",
            "Declined to proceed with loan",
            "Loan fully funded",
            "Pre-approved",
        }
        expected_top_level_fields = {
            "_id",
            "application",
            "campus",
            "customer",
            "funding",
            "product",
            "program",
            "refund",
            "repayment",
            "school",
        }
        expected_application_fields = {
            "applicationSubmissionDate",
            "autopayInitiallySetup",
            "hasCoBorrower",
            "initialAutopaySetupDate",
            "lastUpdatedDate",
            "note",
            "ref",
            "source",
            "status",
            "subSource",
        }

        for record in records:
            self.assertEqual(set(record), expected_top_level_fields)
            self.assertEqual(
                set(record["application"]),
                expected_application_fields,
            )
            self.assertTrue(record["customer"]["email"].endswith("@example.com"))

        self.assertEqual(len(records), 8)
        self.assertEqual(
            {record["application"]["status"] for record in records},
            expected_statuses,
        )


if __name__ == "__main__":
    unittest.main()

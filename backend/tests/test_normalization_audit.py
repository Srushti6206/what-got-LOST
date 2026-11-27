"""Table-driven audit of DBMS normalization comparison behavior."""
import unittest

from main import compare_explanations


PAIRS = [
    (
        "all four concepts absent in both explanations",
        "Normalization ka purpose database ko properly organize karna hota hai. Isse tables structured rehte hain.",
        "Normalization organizes data into properly structured tables.",
        {"normalization": "preserved", "database_organization": "preserved"},
    ),
    (
        "all preserved, different wording",
        "Normalisation database ko organise karti hai, same information ki copies kam karti hai, aur update anomalies se bachati hai.",
        "Normalization structures database tables, reduces redundant records, and prevents update anomalies.",
        {"normalization": "preserved", "database_organization": "preserved", "data_redundancy": "preserved", "update_anomalies": "preserved"},
    ),
    (
        "all preserved, direct equivalents",
        "Normalisation database tables ko structure karta hai, data redundancy kam karta hai aur update anomalies prevent karta hai.",
        "Normalization organises tables in a database, reduces duplicate data, and avoids update anomalies.",
        {"normalization": "preserved", "database_organization": "preserved", "data_redundancy": "preserved", "update_anomalies": "preserved"},
    ),
    (
        "duplicate data and update anomaly omitted",
        "Normalisation ka main purpose database mein duplicate data ko reduce karna hota hai. Agar same information multiple places pe store hogi toh update anomaly ho sakti hai.",
        "Normalisation is a process of organising data in a database. It helps structure tables properly.",
        {"normalization": "preserved", "database_organization": "added_in_english", "data_redundancy": "missing", "update_anomalies": "missing"},
    ),
    (
        "update anomaly alone omitted",
        "Normalization organises database tables, reduces redundant records, and avoids update anomalies.",
        "Normalisation structures data and removes repeated records.",
        {"normalization": "preserved", "database_organization": "preserved", "data_redundancy": "preserved", "update_anomalies": "missing"},
    ),
    (
        "update consequence partially explained",
        "Same information multiple places mein ho toh update anomaly ho sakti hai.",
        "Repeated records can lead to inconsistencies when values are edited.",
        {"data_redundancy": "preserved", "update_anomalies": "partially_preserved"},
    ),
    (
        "organization partially explained",
        "Normalisation database tables ko organise karti hai.",
        "Normalization structures.",
        {"normalization": "preserved", "database_organization": "partially_preserved"},
    ),
    (
        "redundancy relation partially explained",
        "Normalization reduces duplicate data.",
        "Normalization is related to data redundancy.",
        {"normalization": "preserved", "data_redundancy": "partially_preserved"},
    ),
    (
        "redundancy direction distorted",
        "Normalisation duplicate data ko reduce karti hai.",
        "Normalization increases duplicate data.",
        {"normalization": "preserved", "data_redundancy": "distorted"},
    ),
    (
        "update anomaly direction distorted",
        "Normalization prevents update anomalies.",
        "Normalization causes update anomalies.",
        {"normalization": "preserved", "update_anomalies": "distorted"},
    ),
    (
        "factually wrong source is faithfully repeated",
        "Normalisation duplicate data increase karti hai.",
        "Normalization creates duplicate data.",
        {"normalization": "preserved", "data_redundancy": "preserved"},
    ),
    (
        "factually wrong source differs from English account",
        "Normalisation duplicate data increase karti hai.",
        "Normalization reduces data redundancy.",
        {"normalization": "preserved", "data_redundancy": "distorted"},
    ),
    (
        "same records and stale-copy Hinglish equivalent",
        "Database mein same customer record baar baar ho toh data redundancy hoti hai. Address update karne par update anomaly ho sakti hai.",
        "Duplicate customer records are data redundancy. Changing an address can leave stale copies, an update anomaly.",
        {"data_redundancy": "preserved", "update_anomalies": "preserved"},
    ),
    (
        "one example carries all four classifications",
        "Normalisation database tables ko organise karti hai, duplicate data reduce karti hai, aur update anomalies prevent karti hai.",
        "Normalization names this process. It increases duplicate data. Repeated data can make editing inconsistent.",
        {"normalization": "preserved", "database_organization": "missing", "data_redundancy": "distorted", "update_anomalies": "partially_preserved"},
    ),
]


class NormalizationAuditTests(unittest.TestCase):
    def test_thirteen_hinglish_english_pairs(self) -> None:
        for name, hinglish, english, expected in PAIRS:
            with self.subTest(pair=name):
                result = compare_explanations(hinglish, english)
                actual = {item["key"]: item["status"] for item in result["concepts"]}
                expected_complete = {
                    "normalization": "not_introduced",
                    "database_organization": "not_introduced",
                    "data_redundancy": "not_introduced",
                    "update_anomalies": "not_introduced",
                }
                expected_complete.update(expected)
                self.assertEqual(actual, expected_complete)

                # Every non-preserved classification is visible to the legacy
                # UI through `missing`, with a human-readable explanation.
                reportable_issues = [
                    item for item in result["concepts"]
                    if item["status"] in ("missing", "partially_preserved", "distorted")
                ]
                for item in reportable_issues:
                    self.assertTrue(item["explanation"], f"{name}: {item['key']} has no explanation")
                    self.assertTrue(any(item["concept"] in line for line in result["missing"]))


if __name__ == "__main__":
    unittest.main()

"""Regression tests for concept-level comparison and the stable HTTP contract."""
import unittest

from fastapi.testclient import TestClient

from main import app, compare_explanations, normalize


class ConceptComparisonTests(unittest.TestCase):
    def test_normalisation_example_finds_preserved_and_missing_ideas(self) -> None:
        result = compare_explanations(
            "Normalisation ka main purpose database mein duplicate data ko reduce karna hota hai. "
            "Agar same information multiple places pe store hogi toh update anomaly ho sakti hai.",
            "Normalisation is a process of organising data in a database. It helps structure tables properly.",
        )
        states = {item["key"]: item["status"] for item in result["concepts"]}
        self.assertEqual(states["normalization"], "preserved")
        self.assertEqual(states["database_organization"], "added_in_english")
        self.assertEqual(states["data_redundancy"], "missing")
        self.assertEqual(states["update_anomalies"], "missing")
        self.assertEqual(
            set(result["shared"]),
            {"Database normalization"},
        )
        self.assertTrue(any("duplicate data" in item.lower() and "does not include" in item.lower() for item in result["missing"]))
        self.assertTrue(any("update anomalies" in item.lower() and "repeated copies" in item.lower() for item in result["missing"]))

    def test_duplicate_information_matches_data_redundancy_across_languages(self) -> None:
        result = compare_explanations(
            "Database mein ek hi information baar baar alag tables mein rakhna data redundancy hai.",
            "Data redundancy means storing duplicate information in several tables.",
        )
        states = {item["key"]: item["status"] for item in result["concepts"]}
        self.assertEqual(states["data_redundancy"], "preserved")
        self.assertEqual(result["shared"], ["Reducing duplicate data (data redundancy)"])
        self.assertEqual(result["missing"], [])

    def test_related_but_incomplete_update_idea_is_partial(self) -> None:
        result = compare_explanations(
            "Same information multiple places mein ho toh update anomaly ho sakti hai.",
            "Repeated records can lead to inconsistencies when values are edited.",
        )
        states = {item["key"]: item["status"] for item in result["concepts"]}
        self.assertEqual(states["update_anomalies"], "partially_preserved")
        update_result = next(item for item in result["concepts"] if item["key"] == "update_anomalies")
        self.assertIn("leaves out a key part", update_result["explanation"])

    def test_contradiction_is_reported_as_distorted_not_missing(self) -> None:
        result = compare_explanations(
            "Normalisation ka purpose duplicate data ko reduce karna hai.",
            "Normalization increases duplicate data.",
        )
        states = {item["key"]: item["status"] for item in result["concepts"]}
        self.assertEqual(states["normalization"], "preserved")
        self.assertEqual(states["data_redundancy"], "distorted")
        self.assertEqual(result["score"], 25)

    def test_target_only_concepts_are_reported_as_added_in_english(self) -> None:
        result = compare_explanations(
            "Database normalisation helps organise tables.",
            "Database normalisation organises tables and prevents update anomalies.",
        )
        states = {item["key"]: item["status"] for item in result["concepts"]}
        self.assertEqual(states["update_anomalies"], "added_in_english")
        self.assertEqual(len(states), 4)
        self.assertTrue(any("not introduced in the Hinglish" in item["explanation"] for item in result["concepts"] if item["key"] == "update_anomalies"))

    def test_isolated_devanagari_keyword_is_not_enough_to_preserve_a_concept(self) -> None:
        result = compare_explanations("डुप्लिकेट", "Normalization reduces data redundancy.")
        states = {item["key"]: item["status"] for item in result["concepts"]}
        self.assertEqual(states["data_redundancy"], "added_in_english")

        anomaly_only = compare_explanations("अनॉमली", "Normalization prevents update anomalies.")
        anomaly_states = {item["key"]: item["status"] for item in anomaly_only["concepts"]}
        self.assertEqual(anomaly_states["update_anomalies"], "added_in_english")


class AnalysisApiTests(unittest.TestCase):
    def test_response_keeps_existing_fields_and_adds_concept_statuses(self) -> None:
        client = TestClient(app)
        response = client.post(
            "/analyze",
            json={"hinglish": "Normalisation duplicate data reduce karti hai.", "english": "Normalization reduces data redundancy."},
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue({"score", "shared", "missing", "feedback"}.issubset(body))
        self.assertIn("concepts", body)
        self.assertEqual(body["score"], 50)
        self.assertEqual(len(body["concepts"]), 4)

    def test_two_concepts_in_both_and_two_not_introduced_scores_fifty_percent(self) -> None:
        result = compare_explanations(
            "Normalization ka purpose database ko properly organize karna hota hai. Isse tables structured rehte hain.",
            "Normalization organizes data into properly structured tables.",
        )
        states = {item["key"]: item["status"] for item in result["concepts"]}
        self.assertEqual(states, {
            "normalization": "preserved",
            "database_organization": "preserved",
            "data_redundancy": "not_introduced",
            "update_anomalies": "not_introduced",
        })
        self.assertEqual(result["score"], 50)
        self.assertEqual(len(result["concepts"]), 4)
        self.assertEqual(result["missing"], [])
        for item in result["concepts"]:
            if item["status"] == "not_introduced":
                self.assertIn("not lost between languages", item["explanation"])

    def test_fixed_rubric_reports_all_four_concepts_present(self) -> None:
        result = compare_explanations(
            "Normalisation database ko organise karti hai, same information ki copies kam karti hai, aur update anomalies se bachati hai.",
            "Normalization structures database tables, reduces redundant records, and prevents update anomalies.",
        )
        self.assertEqual([item["status"] for item in result["concepts"]], ["preserved"] * 4)
        self.assertEqual(result["score"], 100)

    def test_added_in_english_concept_counts_toward_english_coverage(self) -> None:
        result = compare_explanations(
            "Normalization organizes database tables.",
            "Normalization organizes database tables and prevents update anomalies.",
        )
        states = {item["key"]: item["status"] for item in result["concepts"]}
        self.assertEqual(states["update_anomalies"], "added_in_english")
        self.assertEqual(result["score"], 75)

    def test_one_partially_covered_concept_earns_half_credit(self) -> None:
        result = compare_explanations(
            "Normalization organizes database tables.",
            "Normalization organizes database tables. Duplication.",
        )
        states = {item["key"]: item["status"] for item in result["concepts"]}
        self.assertEqual(states["data_redundancy"], "added_in_english")
        self.assertEqual(result["score"], 63)

    def test_omitting_topic_keeps_normalization_default(self) -> None:
        client = TestClient(app)
        old_request = {"hinglish": "Normalisation duplicate data reduce karti hai.", "english": "Normalization reduces data redundancy."}
        default = client.post("/analyze", json=old_request)
        explicit = client.post("/analyze", json={**old_request, "topic": "normalization"})
        self.assertEqual(default.status_code, 200)
        self.assertEqual(default.json(), explicit.json())
        self.assertEqual([item["key"] for item in default.json()["concepts"]], [
            "normalization", "database_organization", "data_redundancy", "update_anomalies",
        ])

    def test_unknown_topic_is_rejected(self) -> None:
        response = TestClient(app).post("/analyze", json={
            "hinglish": "A transaction is all or nothing.",
            "english": "A transaction is all or nothing.",
            "topic": "operating_systems",
        })
        self.assertEqual(response.status_code, 422)


class AcidComparisonTests(unittest.TestCase):
    HINGLISH = (
        "Atomicity mein transaction all or nothing hota hai. "
        "Consistency mein transaction constraints satisfy karke valid state rakhta hai. "
        "Isolation mein concurrent transactions one at a time jaise run hote hain aur interfere nahi karte. "
        "Durability mein committed transaction changes crash ke baad bhi persist rehte hain."
    )
    ENGLISH = (
        "A transaction is all-or-nothing. Transactions satisfy database constraints and leave a valid state. "
        "Concurrent transactions behave as if they run one at a time. "
        "Committed transactions persist after a crash."
    )
    MANUAL_HINGLISH = (
        "Transaction में atomicity का मतलब है कि bank transfer के दोनों steps साथ होंगे, "
        "अगर एक fail हुआ, तो पूरा transaction rollback होगा। "
        "Consistency ensure करती है कि transaction के बाद database constraints valid रहें। "
        "Isolation में concurrent transactions एक-दूसरे के incomplete changes नहीं देखते। "
        "Durability का मतलब है commit के बाद data crash के बाद भी saved रहता है।"
    )
    MANUAL_ENGLISH = (
        "Atomicity means both steps of a bank transfer succeed together or the transaction rolls back. "
        "Isolation ensures concurrent transactions do not see each other's incomplete changes."
    )

    def test_manual_bank_transfer_example_preserves_atomicity_and_isolation(self) -> None:
        result = compare_explanations(self.MANUAL_HINGLISH, self.MANUAL_ENGLISH, topic="acid_properties")
        states = {item["key"]: item["status"] for item in result["concepts"]}
        self.assertEqual(states, {
            "atomicity": "preserved",
            "consistency": "missing",
            "isolation": "preserved",
            "durability": "missing",
        })

    def test_all_four_acid_concepts_are_preserved_from_semantic_evidence(self) -> None:
        response = TestClient(app).post("/analyze", json={
            "topic": "acid_properties", "hinglish": self.HINGLISH, "english": self.ENGLISH,
        })
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual([item["key"] for item in body["concepts"]], ["atomicity", "consistency", "isolation", "durability"])
        self.assertEqual([item["status"] for item in body["concepts"]], ["preserved"] * 4)
        self.assertEqual(body["score"], 100)

    def test_property_names_without_transaction_meaning_are_not_preserved(self) -> None:
        result = compare_explanations(
            "Atomicity, consistency, isolation, and durability are ACID properties.",
            "Atomicity, consistency, isolation, and durability are important.",
            topic="acid_properties",
        )
        self.assertEqual([item["status"] for item in result["concepts"]], ["not_introduced"] * 4)
        self.assertEqual(result["score"], 0)

    def test_acid_missing_not_introduced_and_added_in_english(self) -> None:
        missing = compare_explanations(self.HINGLISH, "ACID properties are useful.", topic="acid_properties")
        self.assertEqual([item["status"] for item in missing["concepts"]], ["missing"] * 4)

        absent = compare_explanations("We studied databases.", "Database systems store information.", topic="acid_properties")
        self.assertEqual([item["status"] for item in absent["concepts"]], ["not_introduced"] * 4)

        added = compare_explanations(
            "We studied database transactions.",
            "A transaction either completes all operations or rolls them back.",
            topic="acid_properties",
        )
        self.assertEqual([item["status"] for item in added["concepts"]], ["added_in_english", "not_introduced", "not_introduced", "not_introduced"])
        self.assertEqual(added["score"], 25)

    def test_acid_partial_and_distorted_classifications(self) -> None:
        partial = compare_explanations(
            "Atomicity means transactions are all or nothing.",
            "A transaction can roll back.",
            topic="acid_properties",
        )
        self.assertEqual(partial["concepts"][0]["status"], "partially_preserved")

        distorted = compare_explanations(
            "Atomicity means a transaction is all or nothing.",
            "A transaction can partially commit even when another operation fails.",
            topic="acid_properties",
        )
        self.assertEqual(distorted["concepts"][0]["status"], "distorted")

    def test_isolation_negation_is_not_misread_as_a_contradiction(self) -> None:
        result = compare_explanations(
            "Concurrent transactions never interfere with each other.",
            "Concurrent transactions never interfere with each other.",
            topic="acid_properties",
        )
        self.assertEqual(result["concepts"][2]["status"], "preserved")

    def test_topics_are_isolated_in_analysis_results(self) -> None:
        acid = compare_explanations(self.HINGLISH, self.ENGLISH, topic="acid_properties")
        normalization = compare_explanations(self.HINGLISH, self.ENGLISH, topic="normalization")
        acid_keys = {item["key"] for item in acid["concepts"]}
        normalization_keys = {item["key"] for item in normalization["concepts"]}
        self.assertEqual(acid_keys, {"atomicity", "consistency", "isolation", "durability"})
        self.assertEqual(normalization_keys, {"normalization", "database_organization", "data_redundancy", "update_anomalies"})


class TopicRetryApiTests(unittest.TestCase):
    client = TestClient(app)
    context = "We are practicing database transactions and ACID properties."

    def retry(self, concept_key: str, answer: str | None = None, topic: str = "acid_properties") -> object:
        payload: dict[str, object] = {"topic": topic, "concept_key": concept_key, "original_hinglish": self.context}
        if answer is not None:
            payload["retry_answer"] = answer
        response = self.client.post("/retry", json=payload)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def test_acid_retry_uses_selected_topics_guide_and_assessment(self) -> None:
        guide = self.retry("durability")
        self.assertIn("committed transaction", guide["explanation"])
        success = self.retry("durability", "Committed transaction changes persist after a crash.")
        self.assertEqual(success["result"]["outcome"], "successful")
        partial = self.retry("durability", "Durability applies to committed transactions.")
        self.assertEqual(partial["result"]["outcome"], "partially_communicated")
        missing = self.retry("durability", "Transactions organize database tables.")
        self.assertEqual(missing["result"]["outcome"], "still_missing")

    def test_each_acid_concept_has_a_topic_specific_successful_retry(self) -> None:
        answers = {
            "atomicity": "If any operation fails, the whole transaction is rolled back and nothing takes effect.",
            "consistency": "Transactions must satisfy database constraints and leave the database in a valid state.",
            "isolation": "Concurrent transactions behave like they run one at a time and do not interfere.",
            "durability": "Once a transaction commits, its changes stay saved even after a crash.",
        }
        for concept_key, answer in answers.items():
            with self.subTest(concept=concept_key):
                response = self.retry(concept_key, answer)
                self.assertEqual(response["result"]["outcome"], "successful")

    def test_retry_rejects_unknown_topic_and_wrong_topic_concept(self) -> None:
        wrong_topic = self.client.post("/retry", json={
            "topic": "acid_properties", "concept_key": "data_redundancy", "original_hinglish": self.context,
        })
        unknown_topic = self.client.post("/retry", json={
            "topic": "unknown", "concept_key": "atomicity", "original_hinglish": self.context,
        })
        self.assertEqual(wrong_topic.status_code, 404)
        self.assertEqual(unknown_topic.status_code, 422)

    def test_old_normalization_retry_request_defaults_to_normalization(self) -> None:
        response = self.client.post("/retry", json={
            "concept_key": "data_redundancy", "original_hinglish": self.context,
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn("duplicate", response.json()["explanation"])


class DevanagariComparisonTests(unittest.TestCase):
    HINDI_TRANSCRIPT = (
        "नॉर्मलाइजेशन का मैं प्रयपज डेटाबेस में डुप्लिकेट डाटा को रिड्यूस करना होता है "
        "अगर सम इन्फॉर्मेशन मल्टिपल प्लेस पर स्टोर होगी तो अपडेट अनोमली हो सकती है"
    )
    ENGLISH = "Normalization is the process of organizing data in our database. It helps structure tables properly."

    def test_exact_browser_transcript_matches_expected_concepts(self) -> None:
        result = compare_explanations(self.HINDI_TRANSCRIPT, self.ENGLISH)
        states = {item["key"]: item["status"] for item in result["concepts"]}
        self.assertEqual(states, {
            "normalization": "preserved",
            "database_organization": "added_in_english",
            "data_redundancy": "missing",
            "update_anomalies": "missing",
        })
        self.assertEqual(result["score"], 50)
        missing_concepts = {item["concept"] for item in result["concepts"] if item["status"] == "missing"}
        self.assertEqual(missing_concepts, {
            "Reducing duplicate data (data redundancy)",
            "Preventing update anomalies",
        })
        self.assertEqual(len(result["missing"]), 2)
        self.assertTrue(any("Preventing update anomalies" in message for message in result["missing"]))
        self.assertTrue(all("does not include" in message for message in result["missing"]))

    def test_common_devanagari_variants_normalize_to_same_concept_phrases(self) -> None:
        text = "नॉर्मलाइज़ेशन डेटाबेस में डुप्लीकेट डेटा कम करना और अपडेट एनॉमली"
        normalized = normalize(text)
        self.assertIn("normalization", normalized)
        self.assertIn("database", normalized)
        self.assertIn("duplicate data", normalized)
        self.assertIn("reduce", normalized)
        self.assertIn("update anomaly", normalized)

    def test_devanagari_with_two_shared_ideas_marks_the_other_two_not_introduced(self) -> None:
        result = compare_explanations(
            "नॉर्मलाइजेशन डेटाबेस को ऑर्गनाइज करती है और टेबल्स स्ट्रक्चर्ड रखती है।",
            "Normalization organizes data into properly structured tables.",
        )
        states = {item["key"]: item["status"] for item in result["concepts"]}
        self.assertEqual(states, {
            "normalization": "preserved",
            "database_organization": "preserved",
            "data_redundancy": "not_introduced",
            "update_anomalies": "not_introduced",
        })
        self.assertEqual(result["score"], 50)

    def test_equivalent_devanagari_and_roman_explanations_are_preserved(self) -> None:
        hindi = "नॉर्मलाइजेशन डेटाबेस टेबल्स को ऑर्गनाइज करती है और डुप्लिकेट डाटा कम करती है।"
        english = "Normalization organizes database tables and reduces duplicate data."
        result = compare_explanations(hindi, english)
        states = {item["key"]: item["status"] for item in result["concepts"]}
        self.assertEqual(states["normalization"], "preserved")
        self.assertEqual(states["database_organization"], "preserved")
        self.assertEqual(states["data_redundancy"], "preserved")
        self.assertEqual(states["update_anomalies"], "not_introduced")
        self.assertEqual(len(states), 4)
        self.assertEqual(result["score"], 75)


class RetryApiTests(unittest.TestCase):
    client = TestClient(app)
    original_hinglish = "Normalisation ka purpose duplicate data kam karna hai aur update anomaly samjhana hai."

    def submit_retry(self, key: str, answer: str) -> dict[str, object]:
        response = self.client.post("/retry", json={
            "concept_key": key,
            "original_hinglish": self.original_hinglish,
            "retry_answer": answer,
        })
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_successful_data_redundancy_retry(self) -> None:
        body = self.submit_retry(
            "data_redundancy",
            "Normalization reduces duplicate data by avoiding repeated copies of the same information.",
        )
        self.assertEqual(body["result"]["outcome"], "successful")
        self.assertFalse(body["result"]["copied_example"])

    def test_partial_retry_only_names_data_redundancy(self) -> None:
        body = self.submit_retry("data_redundancy", "Normalization refers to data redundancy.")
        self.assertEqual(body["result"]["outcome"], "partially_communicated")

    def test_unsuccessful_retry_omits_selected_concept(self) -> None:
        body = self.submit_retry("data_redundancy", "Normalization organizes related database tables.")
        self.assertEqual(body["result"]["outcome"], "still_missing")

    def test_update_anomaly_success_requires_the_repeated_data_update_relationship(self) -> None:
        body = self.submit_retry(
            "update_anomalies",
            "The same fact is stored in several rows; when one copy is updated and the others are not, values become inconsistent. That is an update anomaly.",
        )
        self.assertEqual(body["result"]["outcome"], "successful")

        name_only = self.submit_retry("update_anomalies", "Update anomaly.")
        self.assertEqual(name_only["result"]["outcome"], "partially_communicated")

    def test_copied_example_does_not_count_and_the_student_can_retry_again(self) -> None:
        guide = self.client.post("/retry", json={
            "concept_key": "data_redundancy",
            "original_hinglish": self.original_hinglish,
        }).json()
        copied = self.submit_retry("data_redundancy", guide["example_sentence"])
        self.assertEqual(copied["result"]["outcome"], "still_missing")
        self.assertTrue(copied["result"]["copied_example"])

        own_words = self.submit_retry("data_redundancy", "Normalization reduces duplicated information in tables.")
        self.assertEqual(own_words["result"]["outcome"], "successful")

    def test_roman_hinglish_and_devanagari_retries_are_supported(self) -> None:
        roman = self.submit_retry("data_redundancy", "Normalisation se duplicate data kam hota hai.")
        self.assertEqual(roman["result"]["outcome"], "successful")

        devanagari = self.submit_retry("data_redundancy", "नॉर्मलाइजेशन डुप्लिकेट डाटा को रिड्यूस करती है।")
        self.assertEqual(devanagari["result"]["outcome"], "successful")

        hindi_update = self.submit_retry(
            "update_anomalies",
            "same information मल्टिपल प्लेस में store है। एक जगह अपडेट करने पर अलग values हो सकती हैं, इसे अपडेट अनोमली कहते हैं।",
        )
        self.assertEqual(hindi_update["result"]["outcome"], "successful")


if __name__ == "__main__":
    unittest.main()

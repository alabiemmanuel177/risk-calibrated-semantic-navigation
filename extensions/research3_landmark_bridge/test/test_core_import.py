import unittest


class LandmarkBridgeImportTest(unittest.TestCase):
    def test_installed_core_exposes_versioned_contract(self) -> None:
        from research3_landmark_bridge.core import OBSERVATION_SCHEMA_VERSION

        self.assertEqual(OBSERVATION_SCHEMA_VERSION, "semantic-observation/v1")


if __name__ == "__main__":
    unittest.main()

import unittest

import boto3
from botocore.stub import Stubber

from aws_quota.check import ALL_CHECKS
from aws_quota.check.quota_check import QuotaScope, get_service_quota
from aws_quota.exceptions import NotImplementedInFavourOfCloudWatch


class KmsQuotaTests(unittest.TestCase):
    def test_reads_applied_signing_limits_and_leaves_usage_to_cloudwatch(self):
        session = boto3.Session(
            region_name="us-west-2",
            aws_access_key_id="testing",
            aws_secret_access_key="testing",
        )
        get_service_quota.cache_clear()
        self.addCleanup(get_service_quota.cache_clear)
        checks = {check.key: check for check in ALL_CHECKS}
        cases = (
            ("kms_cryptographic_operations_rsa_request_rate", "L-2AC98190", 2400),
            ("kms_cryptographic_operations_ecc_request_rate", "L-DC14942D", 3200),
        )
        for key, quota_code, limit in cases:
            with self.subTest(key=key):
                check = checks[key](session)
                self.assertEqual(check.scope, QuotaScope.REGION)
                with Stubber(check.sq_client) as stubber:
                    stubber.add_response(
                        "get_service_quota",
                        {"Quota": {"Value": float(limit)}},
                        {"ServiceCode": "kms", "QuotaCode": quota_code},
                    )
                    self.assertEqual(check.maximum, limit)
                    stubber.assert_no_pending_responses()

                with self.assertRaises(NotImplementedInFavourOfCloudWatch):
                    _ = check.current

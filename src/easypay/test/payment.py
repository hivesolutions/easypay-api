#!/usr/bin/python
# -*- coding: utf-8 -*-

# Hive Easypay API
# Copyright (c) 2008-2024 Hive Solutions Lda.
#
# This file is part of Hive Easypay API.
#
# Hive Easypay API is free software: you can redistribute it and/or modify
# it under the terms of the Apache License as published by the Apache
# Foundation, either version 2.0 of the License, or (at your option) any
# later version.
#
# Hive Easypay API is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# Apache License for more details.
#
# You should have received a copy of the Apache License along with
# Hive Easypay API. If not, see <http://www.apache.org/licenses/>.

__author__ = "João Magalhães <joamag@hive.pt>"
""" The author(s) of the module """

__copyright__ = "Copyright (c) 2008-2024 Hive Solutions Lda."
""" The copyright for the module """

__license__ = "Apache License, Version 2.0"
""" The license for the module """

import unittest

import appier

import easypay


class PaymentTest(unittest.TestCase):

    def setUp(self):
        self.urls = []
        self.paid = []
        self.payment_status = "paid"

        self.api = easypay.APIv2(account_id="account_id", key="key")
        self.api.get = self._get
        self.api.bind("paid", lambda payment: self.paid.append(payment))

        payment = dict(
            method="mb",
            identifier="identifier",
            key="key",
            amount=10.0,
            currency="EUR",
            warning=None,
            cancel=None,
        )

        self.api.set_payment(payment)

    def test_details_payment(self):
        details = self.api.details_payment("identifier")

        self.assertEqual(details["id"], "identifier")
        self.assertEqual(details["payment_status"], "paid")
        self.assertEqual(self.urls, [self.api.base_url + "single/identifier"])

    def test_notify_payment(self):
        self.api.notify_payment(dict(type="capture", status="success", id="identifier"))

        self.assertEqual(self.urls, [self.api.base_url + "single/identifier"])
        self.assertEqual(len(self.paid), 1)
        self.assertEqual(self.paid[0]["identifier"], "identifier")
        self.assertEqual(self.paid[0]["key"], "key")
        self.assertEqual(self.api.get_payment("identifier"), None)

        # a repeated notification (Easypay may deliver it more than once)
        # finds no pending payment and is ignored without asking Easypay
        self.api.notify_payment(dict(type="capture", status="success", id="identifier"))

        self.assertEqual(len(self.urls), 1)
        self.assertEqual(len(self.paid), 1)

    def test_notify_payment_invalid(self):
        for data in (
            None,
            [],
            "capture",
            dict(),
            dict(type="capture"),
            dict(status="success"),
            dict(type="authorisation", status="success", id="identifier"),
            dict(type="capture", status="failed", id="identifier"),
            dict(type="refund", status="success", id="identifier"),
            dict(type="capture", status="success"),
            dict(type="capture", status="success", id=None),
            dict(type="capture", status="success", id=1),
            dict(type="capture", status="success", id=["identifier"]),
            dict(type="capture", status="success", id=dict(id="identifier")),
        ):
            self.assertEqual(self.api.notify_payment(data), None)

        self.assertEqual(self.urls, [])
        self.assertEqual(self.paid, [])
        self.assertNotEqual(self.api.get_payment("identifier"), None)

    def test_notify_payment_unknown(self):
        for id in ("unknown", "", "../config", "identifier/../config"):
            self.api.notify_payment(dict(type="capture", status="success", id=id))

        self.assertEqual(self.urls, [])
        self.assertEqual(self.paid, [])
        self.assertNotEqual(self.api.get_payment("identifier"), None)

    def test_notify_payment_not_paid(self):
        for payment_status in ("pending", "authorised", "failed", "deleted", None):
            self.payment_status = payment_status

            self.assertRaises(
                appier.SecurityError,
                lambda: self.api.notify_payment(
                    dict(type="capture", status="success", id="identifier")
                ),
            )

        self.assertEqual(len(self.urls), 5)
        self.assertEqual(self.paid, [])
        self.assertNotEqual(self.api.get_payment("identifier"), None)

        # once Easypay states that the payment has been paid (eg: in a
        # retry of the notification) the payment is marked as paid
        self.payment_status = "paid"
        self.api.notify_payment(dict(type="capture", status="success", id="identifier"))

        self.assertEqual(len(self.paid), 1)
        self.assertEqual(self.api.get_payment("identifier"), None)

    def _get(self, url, **kwargs):
        self.urls.append(url)
        details = dict(id="identifier", value=10.0, currency="EUR")
        if self.payment_status:
            details["payment_status"] = self.payment_status
        return details

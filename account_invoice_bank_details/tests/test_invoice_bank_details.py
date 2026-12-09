from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestInvoiceBankDetails(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Odoo 19 only posts invoices with a trusted company bank account
        cls.env.user.group_ids |= cls.env.ref("account.group_validate_bank_account")
        cls.bank_account = cls.env["res.partner.bank"].create(
            {
                "acc_number": "BANKDETAILS-1234",
                "partner_id": cls.env.company.partner_id.id,
                "allow_out_payment": True,
            }
        )

    def _render(self, invoice):
        return (
            self.env["ir.actions.report"]
            ._render_qweb_html("account.report_invoice", invoice.ids)[0]
            .decode()
        )

    def _invoice(self, payment_term=False):
        invoice = self.init_invoice(
            "out_invoice", amounts=[100.0], post=False, partner=self.partner_a
        )
        invoice.invoice_payment_term_id = payment_term
        invoice.partner_bank_id = self.bank_account
        invoice.action_post()
        return invoice

    def test_bank_details_without_payment_term(self):
        html = self._render(self._invoice())
        self.assertIn("Payment information:", html)
        self.assertIn("BANKDETAILS-1234", html)

    def test_bank_details_with_payment_term_note(self):
        term = self.env["account.payment.term"].create(
            {
                "name": "Term with note",
                "note": "<p>Pay within 30 days</p>",
                "line_ids": [(0, 0, {"value": "percent", "value_amount": 100})],
            }
        )
        html = self._render(self._invoice(term))
        self.assertIn("Pay within 30 days", html)
        self.assertIn("Payment information:", html)
        self.assertEqual(html.count("Payment information:"), 1)

import datetime
import unittest
from unittest.mock import patch

from erpnext_custom.tariff import (
    _make_search_params,
    _parse_search_results,
    _parse_tariff_details,
)


class TestTariffParsing(unittest.TestCase):
    def test_search_results_extract_only_same_site_detail_links(self):
        page = """
        <table id="exapleTable">
            <tbody>
                <tr>
                    <td><a href="https://sirevuce.aduanas.gob.do/Home/Details/719?Trades=1">09012119</a></td>
                    <td>Caf&eacute; tostado</td>
                    <td>- - Los dem&aacute;s</td>
                    <td><a href="/Home/Details/719?Trades=1">Ver</a></td>
                </tr>
                <tr>
                    <td><a href="/Home/Details/718?Trades=1">09012111</a></td>
                    <td>Caf&eacute; org&aacute;nico</td>
                    <td>- - Org&aacute;nico</td>
                    <td><a href="/Home/Details/718?Trades=1">Ver</a></td>
                </tr>
                <tr>
                    <td><a href="https://example.com/Home/Details/999">99999999</a></td>
                    <td>Entrada externa</td>
                    <td>No válida</td>
                </tr>
            </tbody>
        </table>
        """

        self.assertEqual(
            _parse_search_results(page),
            [
                {
                    "detail_id": "719",
                    "code": "09012119",
                    "category": "Café tostado",
                    "description": "- - Los demás",
                },
                {
                    "detail_id": "718",
                    "code": "09012111",
                    "category": "Café orgánico",
                    "description": "- - Orgánico",
                },
            ],
        )

    def test_details_parse_dga_tax_labels_and_values(self):
        page = """
        <h5>C&oacute;digo:</h5><p>84713000</p>
        <h5>Descripci&oacute;n:</h5><p>Computadoras digitales</p>
        <h5>Categor&iacute;a:</h5><p>Máquinas automáticas</p>
        <h5>Gravamen:</h5><p>0%</p>
        <h5>ITBIS :</h5><p>18%</p>
        <h5>Selectivo Espec&iacute;fico:</h5><p>0</p>
        <h5>Selectivo Ad Valorem:</h5><p>0%</p>
        """

        with patch(
            "erpnext_custom.tariff.now_datetime",
            return_value=datetime.datetime(2026, 12, 9, 9, 30),
        ):
            details = _parse_tariff_details(page, "6115")

        self.assertEqual(details["code"], "84713000")
        self.assertEqual(details["duty_rate"], "0%")
        self.assertEqual(details["itbis_rate"], "18%")
        self.assertEqual(details["isc_specific_rate"], "0")
        self.assertEqual(details["isc_ad_valorem_rate"], "0%")
        self.assertEqual(
            details["source_url"],
            "https://sirevuce.aduanas.gob.do/Home/Details/6115?Trades=1",
        )

    def test_search_uses_dga_code_or_description_parameters(self):
        self.assertEqual(
            _make_search_params("84713000"),
            {"inputArancel": "84713000", "Trades": "1"},
        )
        self.assertEqual(
            _make_search_params("café"),
            {"TagIdSelect2": "café", "Trades": "1"},
        )


if __name__ == "__main__":
    unittest.main()
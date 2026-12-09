import re
import unicodedata
from html.parser import HTMLParser
from urllib.parse import urlencode

import frappe
import requests
from frappe import _
from frappe.utils import now_datetime


DGA_BASE_URL = "https://sirevuce.aduanas.gob.do"
DGA_SEARCH_PATH = "/Home/Report"
DGA_IMPORT_TRADE = "1"
DGA_MAX_RESULTS = 30
DGA_MAX_RESPONSE_SIZE = 2 * 1024 * 1024
DGA_TIMEOUT = (5, 20)


def setup_tariff_custom_fields():
    from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

    create_custom_fields(
        {
            "Item": [
                {
                    "fieldname": "custom_tariff_section",
                    "label": _("Clasificación arancelaria e impuestos (DGA)"),
                    "fieldtype": "Section Break",
                    "insert_after": "custom_selling_price",
                },
                {
                    "fieldname": "custom_material_composition",
                    "label": _("Material o composición para búsqueda"),
                    "fieldtype": "Small Text",
                    "insert_after": "custom_tariff_section",
                    "description": _(
                        "Describe materiales, composición, uso u otras características "
                        "para buscar coincidencias en SIREVUCE."
                    ),
                },
                {
                    "fieldname": "custom_tariff_code",
                    "label": _("Partida arancelaria DGA"),
                    "fieldtype": "Data",
                    "insert_after": "custom_material_composition",
                    "read_only": 1,
                    "no_copy": 1,
                },
                {
                    "fieldname": "custom_tariff_category",
                    "label": _("Categoría arancelaria DGA"),
                    "fieldtype": "Small Text",
                    "insert_after": "custom_tariff_code",
                    "read_only": 1,
                    "no_copy": 1,
                },
                {
                    "fieldname": "custom_tariff_description",
                    "label": _("Descripción arancelaria DGA"),
                    "fieldtype": "Small Text",
                    "insert_after": "custom_tariff_category",
                    "read_only": 1,
                    "no_copy": 1,
                },
                {
                    "fieldname": "custom_tariff_duty_rate",
                    "label": _("Gravamen arancelario"),
                    "fieldtype": "Data",
                    "insert_after": "custom_tariff_description",
                    "read_only": 1,
                    "no_copy": 1,
                },
                {
                    "fieldname": "custom_itbis_rate",
                    "label": _("ITBIS de importación"),
                    "fieldtype": "Data",
                    "insert_after": "custom_tariff_duty_rate",
                    "read_only": 1,
                    "no_copy": 1,
                },
                {
                    "fieldname": "custom_isc_specific_rate",
                    "label": _("ISC específico"),
                    "fieldtype": "Data",
                    "insert_after": "custom_itbis_rate",
                    "read_only": 1,
                    "no_copy": 1,
                },
                {
                    "fieldname": "custom_isc_ad_valorem_rate",
                    "label": _("ISC ad valorem"),
                    "fieldtype": "Data",
                    "insert_after": "custom_isc_specific_rate",
                    "read_only": 1,
                    "no_copy": 1,
                },
                {
                    "fieldname": "custom_tariff_last_checked",
                    "label": _("Fecha de consulta DGA"),
                    "fieldtype": "Datetime",
                    "insert_after": "custom_isc_ad_valorem_rate",
                    "read_only": 1,
                    "no_copy": 1,
                },
                {
                    "fieldname": "custom_tariff_source_url",
                    "label": _("Fuente oficial DGA"),
                    "fieldtype": "Data",
                    "options": "URL",
                    "insert_after": "custom_tariff_last_checked",
                    "read_only": 1,
                    "no_copy": 1,
                },
            ]
        },
        update=True,
    )
    frappe.clear_cache(doctype="Item")


class _TariffResultsParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_results_table = False
        self.table_depth = 0
        self.in_row = False
        self.in_cell = False
        self.current_row = None
        self.current_cell = []
        self.results = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "table":
            self.table_depth += 1
            self.in_results_table = True
        elif self.in_results_table and tag == "tr":
            self.in_row = True
            self.current_row = {"detail_id": None, "cells": []}
        elif self.in_row and tag == "td":
            self.in_cell = True
            self.current_cell = []
        elif self.in_cell and tag == "a":
            match = re.match(
                r"^(?:https://sirevuce\.aduanas\.gob\.do)?/Home/Details/(\d+)(?:\?|$)",
                attributes.get("href", ""),
                re.IGNORECASE,
            )
            if match:
                self.current_row["detail_id"] = match.group(1)

    def handle_data(self, data):
        if self.in_cell:
            self.current_cell.append(data)

    def handle_endtag(self, tag):
        if tag == "td" and self.in_cell:
            self.current_row["cells"].append(" ".join("".join(self.current_cell).split()))
            self.in_cell = False
        elif tag == "tr" and self.in_row:
            cells = self.current_row["cells"]
            if self.current_row["detail_id"] and len(cells) >= 3:
                self.results.append(
                    {
                        "detail_id": self.current_row["detail_id"],
                        "code": cells[0],
                        "category": cells[1],
                        "description": cells[2],
                    }
                )
            self.current_row = None
            self.in_row = False
        elif tag == "table" and self.table_depth:
            self.table_depth -= 1
            self.in_results_table = self.table_depth > 0


class _TariffDetailsParser(HTMLParser):
    LABELS = {
        "codigo": "code",
        "descripcion": "description",
        "categoria": "category",
        "gravamen": "duty_rate",
        "itbis": "itbis_rate",
        "selectivo especifico": "isc_specific_rate",
        "selectivo ad valorem": "isc_ad_valorem_rate",
    }

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_heading = False
        self.in_value = False
        self.heading_parts = []
        self.value_parts = []
        self.pending_label = None
        self.values = {}

    def handle_starttag(self, tag, attrs):
        if tag == "h5":
            self.in_heading = True
            self.heading_parts = []
        elif tag == "p" and self.pending_label:
            self.in_value = True
            self.value_parts = []

    def handle_data(self, data):
        if self.in_heading:
            self.heading_parts.append(data)
        elif self.in_value:
            self.value_parts.append(data)

    def handle_endtag(self, tag):
        if tag == "h5" and self.in_heading:
            label = _normalize_label("".join(self.heading_parts))
            self.pending_label = self.LABELS.get(label)
            self.in_heading = False
        elif tag == "p" and self.in_value:
            if self.pending_label:
                self.values[self.pending_label] = " ".join(
                    "".join(self.value_parts).split()
                )
            self.pending_label = None
            self.in_value = False


def _normalize_label(label):
    normalized = unicodedata.normalize("NFD", label.strip().lower())
    normalized = "".join(char for char in normalized if not unicodedata.combining(char))
    return normalized.rstrip(": ")


def _make_search_params(query):
    query = " ".join(str(query or "").split())
    if re.fullmatch(r"\d{4,8}", query):
        return {"inputArancel": query, "Trades": DGA_IMPORT_TRADE}
    if len(query) < 3:
        frappe.throw(_("Escribe al menos 3 caracteres o un código arancelario de 4 a 8 dígitos."))
    return {"TagIdSelect2": query, "Trades": DGA_IMPORT_TRADE}


def _official_search_url(params):
    return f"{DGA_BASE_URL}{DGA_SEARCH_PATH}?{urlencode(params)}"


def _get_item(item_code, permission_type):
    if not item_code:
        frappe.throw(_("Debes seleccionar un artículo."))
    item = frappe.get_doc("Item", item_code)
    item.check_permission(permission_type)
    return item


def _request_dga(path, params=None):
    url = f"{DGA_BASE_URL}{path}"
    try:
        response = requests.get(
            url,
            params=params,
            headers={"User-Agent": "ERPNext-Custom/0.0.1"},
            timeout=DGA_TIMEOUT,
            allow_redirects=False,
        )
        if response.is_redirect:
            return None, _(
                "SIREVUCE redirigió la solicitud; verifica la consulta directamente en el portal oficial."
            )
        response.raise_for_status()
        if len(response.content) > DGA_MAX_RESPONSE_SIZE:
            return None, _("La respuesta de SIREVUCE excede el tamaño permitido.")
        return response.text, None
    except requests.RequestException:
        return None, _(
            "No fue posible conectar con SIREVUCE desde este servidor. "
            "Puedes abrir la consulta oficial y verificarla manualmente."
        )


def _parse_search_results(page):
    parser = _TariffResultsParser()
    parser.feed(page)
    unique_results = []
    seen = set()
    for result in parser.results:
        if result["detail_id"] in seen:
            continue
        seen.add(result["detail_id"])
        unique_results.append(result)
    return unique_results


def _parse_tariff_details(page, detail_id):
    parser = _TariffDetailsParser()
    parser.feed(page)
    values = parser.values
    required = (
        "code",
        "description",
        "category",
        "duty_rate",
        "itbis_rate",
        "isc_specific_rate",
        "isc_ad_valorem_rate",
    )
    if any(field not in values for field in required):
        frappe.throw(
            _("SIREVUCE no devolvió todos los datos arancelarios esperados; no se guardó información.")
        )

    values.update(
        {
            "detail_id": detail_id,
            "source_url": f"{DGA_BASE_URL}/Home/Details/{detail_id}?Trades={DGA_IMPORT_TRADE}",
            "last_checked": now_datetime().strftime("%Y-%m-%d %H:%M:%S"),
        }
    )
    return values


def _get_dga_tariff_details(detail_id):
    detail_id = str(detail_id or "").strip()
    if not re.fullmatch(r"\d{1,12}", detail_id):
        frappe.throw(_("La referencia de la partida no es válida."))

    page, error = _request_dga(
        f"/Home/Details/{detail_id}", {"Trades": DGA_IMPORT_TRADE}
    )
    if error:
        return {
            "unavailable": True,
            "message": error,
            "official_url": (
                f"{DGA_BASE_URL}/Home/Details/{detail_id}?Trades={DGA_IMPORT_TRADE}"
            ),
        }
    return _parse_tariff_details(page, detail_id)


@frappe.whitelist()
def search_dga_tariff(item_code, query):
    _get_item(item_code, "read")
    query = " ".join(str(query or "").split())
    if len(query) > 160:
        frappe.throw(_("La búsqueda no puede exceder 160 caracteres."))

    params = _make_search_params(query)
    page, error = _request_dga(DGA_SEARCH_PATH, params)
    if error:
        return {
            "unavailable": True,
            "message": error,
            "official_url": _official_search_url(params),
            "matches": [],
        }

    matches = _parse_search_results(page)
    return {
        "matches": matches[:DGA_MAX_RESULTS],
        "limited": len(matches) > DGA_MAX_RESULTS,
        "official_url": _official_search_url(params),
    }


@frappe.whitelist()
def get_dga_tariff_details(item_code, detail_id):
    _get_item(item_code, "read")
    return _get_dga_tariff_details(detail_id)


@frappe.whitelist()
def save_dga_tariff_classification(item_code, detail_id):
    item = _get_item(item_code, "write")
    details = _get_dga_tariff_details(detail_id)
    if details.get("unavailable"):
        return details

    frappe.db.set_value(
        "Item",
        item.name,
        {
            "custom_tariff_code": details["code"],
            "custom_tariff_category": details["category"],
            "custom_tariff_description": details["description"],
            "custom_tariff_duty_rate": details["duty_rate"],
            "custom_itbis_rate": details["itbis_rate"],
            "custom_isc_specific_rate": details["isc_specific_rate"],
            "custom_isc_ad_valorem_rate": details["isc_ad_valorem_rate"],
            "custom_tariff_last_checked": details["last_checked"],
            "custom_tariff_source_url": details["source_url"],
        },
        update_modified=True,
    )
    return details
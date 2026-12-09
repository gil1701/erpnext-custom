import frappe
from frappe import _
from frappe.utils import flt, nowdate


STOCK_UPDATE_EVENT = "erpnext_custom_stock_qty_updated"
SELLING_PRICE_UPDATE_EVENT = "erpnext_custom_selling_price_updated"


def setup_custom_fields():
    from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

    create_custom_fields(
        {
            "Item": [
                {
                    "fieldname": "custom_available_qty",
                    "label": _("Cantidad disponible"),
                    "fieldtype": "Float",
                    "insert_after": "is_stock_item",
                    "read_only": 1,
                    "no_copy": 1,
                    "precision": "6",
                    "description": _(
                        "Existencia física actual sumada en todos los almacenes; "
                        "no incluye cantidades proyectadas."
                    ),
                },
                {
                    "fieldname": "custom_selling_price",
                    "label": _("Precio de venta"),
                    "fieldtype": "Currency",
                    "insert_after": "custom_available_qty",
                    "read_only": 1,
                    "no_copy": 1,
                    "precision": "2",
                    "in_list_view": 1,
                    "description": _(
                        "Precio vigente de la lista de precios de venta predeterminada."
                    ),
                },
            ]
        },
        update=True,
    )
    from erpnext_custom.tariff import setup_tariff_custom_fields

    setup_tariff_custom_fields()
    frappe.clear_cache(doctype="Item")
    frappe.enqueue(
        "erpnext_custom.stock.backfill_item_available_qty",
        queue="long",
        enqueue_after_commit=True,
    )


def after_install():
    setup_custom_fields()
    from frappe.utils.scheduler import enable_scheduler

    enable_scheduler()


def _get_item_available_qty(item_code):
    if not item_code:
        return 0.0

    result = frappe.db.sql(
        """
        SELECT COALESCE(SUM(actual_qty), 0)
        FROM `tabBin`
        WHERE item_code = %s
        """,
        (item_code,),
        as_list=True,
    )
    return flt(result[0][0]) if result else 0.0


@frappe.whitelist()
def get_item_available_qty(item_code):
    if not item_code:
        return 0.0

    if not frappe.has_permission("Item", "read", doc=item_code):
        frappe.throw(_("No tienes permiso para consultar este artículo."), frappe.PermissionError)

    return _get_item_available_qty(item_code)


def set_item_available_qty(doc, method=None):
    if doc.name and not doc.is_new():
        doc.custom_available_qty = _get_item_available_qty(doc.name)


def backfill_item_available_qty():
    frappe.db.sql(
        """
        UPDATE `tabItem` AS item
        LEFT JOIN (
            SELECT item_code, SUM(actual_qty) AS available_qty
            FROM `tabBin`
            GROUP BY item_code
        ) AS bin ON bin.item_code = item.name
        SET item.custom_available_qty = COALESCE(bin.available_qty, 0)
        WHERE item.custom_available_qty IS NULL
            OR item.custom_available_qty != COALESCE(bin.available_qty, 0)
        """
    )
    update_item_selling_prices()
    frappe.db.commit()
    frappe.publish_realtime(STOCK_UPDATE_EVENT, {"refresh_all": True})


def update_item_selling_prices(item_codes=None):
    if item_codes is not None:
        item_codes = sorted(set(item_codes or []))
        if not item_codes:
            return

    item_filter = ""
    values = {}
    if item_codes is not None:
        item_filter = "WHERE item.name IN %(item_codes)s"
        values["item_codes"] = tuple(item_codes)

    selling_price_list = frappe.db.get_single_value(
        "Selling Settings", "selling_price_list"
    )
    if selling_price_list:
        values.update({"price_list": selling_price_list, "today": nowdate()})
        frappe.db.sql(
            f"""
            UPDATE `tabItem` AS item
            SET item.custom_selling_price = COALESCE(
                (
                    SELECT price.price_list_rate
                    FROM `tabItem Price` AS price
                    WHERE price.item_code = item.name
                        AND price.price_list = %(price_list)s
                        AND price.selling = 1
                        AND (price.valid_from IS NULL OR price.valid_from <= %(today)s)
                        AND (price.valid_upto IS NULL OR price.valid_upto >= %(today)s)
                        AND IFNULL(price.customer, '') = ''
                        AND IFNULL(price.supplier, '') = ''
                        AND (
                            price.uom = item.stock_uom
                            OR price.uom IS NULL
                            OR price.uom = ''
                        )
                    ORDER BY
                        CASE WHEN price.uom = item.stock_uom THEN 0 ELSE 1 END,
                        price.valid_from DESC,
                        price.modified DESC
                    LIMIT 1
                ),
                0
            )
            {item_filter}
            """,
            values,
        )
    else:
        frappe.db.sql(
            f"""
            UPDATE `tabItem`
            SET custom_selling_price = 0
            {item_filter.replace('item.name', 'name')}
            """,
            values,
        )

    update_data = (
        {"item_codes": item_codes}
        if item_codes is not None
        else {"refresh_all": True}
    )
    frappe.publish_realtime(
        SELLING_PRICE_UPDATE_EVENT,
        update_data,
        after_commit=True,
    )


def publish_item_price_update(doc, method=None):
    item_codes = {doc.get("item_code")} if doc.get("item_code") else set()
    previous_doc = doc.get_doc_before_save()
    if previous_doc and previous_doc.get("item_code"):
        item_codes.add(previous_doc.get("item_code"))

    if item_codes:
        frappe.enqueue(
            "erpnext_custom.stock.update_item_selling_prices",
            queue="short",
            enqueue_after_commit=True,
            item_codes=sorted(item_codes),
        )


def publish_selling_settings_update(doc, method=None):
    frappe.enqueue(
        "erpnext_custom.stock.update_item_selling_prices",
        queue="long",
        enqueue_after_commit=True,
    )


def update_item_available_qty(item_codes):
    item_codes = sorted(set(item_codes or []))
    if not item_codes:
        return

    frappe.db.sql(
        """
        UPDATE `tabItem` AS item
        LEFT JOIN (
            SELECT item_code, SUM(actual_qty) AS available_qty
            FROM `tabBin`
            WHERE item_code IN %(item_codes)s
            GROUP BY item_code
        ) AS bin ON bin.item_code = item.name
        SET item.custom_available_qty = COALESCE(bin.available_qty, 0)
        WHERE item.name IN %(item_codes)s
        """,
        {"item_codes": tuple(item_codes)},
    )
    frappe.publish_realtime(
        STOCK_UPDATE_EVENT,
        {"item_codes": item_codes},
        after_commit=True,
    )


def publish_stock_qty_update(doc, method=None):
    item_codes = sorted(
        {
            row.item_code
            for row in (doc.get("items") or [])
            if row.get("item_code")
        }
    )
    if item_codes:
        frappe.enqueue(
            "erpnext_custom.stock.update_item_available_qty",
            queue="short",
            enqueue_after_commit=True,
            item_codes=item_codes,
        )
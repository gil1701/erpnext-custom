app_name = "erpnext_custom"
app_title = "ERPNext Custom"
app_publisher = "ERPNext Custom"
app_description = "Personalizaciones de ERPNext mantenidas fuera del núcleo"
app_email = "admin@example.com"
app_license = "MIT"

after_install = "erpnext_custom.stock.setup_custom_fields"
after_migrate = "erpnext_custom.stock.setup_custom_fields"

doctype_js = {"Item": "public/js/item.js"}
doctype_list_js = {"Item": "public/js/item_list.js"}

doc_events = {
    "Delivery Note": {
        "on_submit": "erpnext_custom.stock.publish_stock_qty_update",
        "on_cancel": "erpnext_custom.stock.publish_stock_qty_update",
    },
    "POS Invoice": {
        "on_submit": "erpnext_custom.stock.publish_stock_qty_update",
        "on_cancel": "erpnext_custom.stock.publish_stock_qty_update",
    },
    "Purchase Invoice": {
        "on_submit": "erpnext_custom.stock.publish_stock_qty_update",
        "on_cancel": "erpnext_custom.stock.publish_stock_qty_update",
    },
    "Purchase Receipt": {
        "on_submit": "erpnext_custom.stock.publish_stock_qty_update",
        "on_cancel": "erpnext_custom.stock.publish_stock_qty_update",
    },
    "Sales Invoice": {
        "on_submit": "erpnext_custom.stock.publish_stock_qty_update",
        "on_cancel": "erpnext_custom.stock.publish_stock_qty_update",
    },
    "Stock Entry": {
        "on_submit": "erpnext_custom.stock.publish_stock_qty_update",
        "on_cancel": "erpnext_custom.stock.publish_stock_qty_update",
    },
    "Stock Reconciliation": {
        "on_submit": "erpnext_custom.stock.publish_stock_qty_update",
        "on_cancel": "erpnext_custom.stock.publish_stock_qty_update",
    },
    "Subcontracting Receipt": {
        "on_submit": "erpnext_custom.stock.publish_stock_qty_update",
        "on_cancel": "erpnext_custom.stock.publish_stock_qty_update",
    },
    "Item": {
        "onload": "erpnext_custom.stock.set_item_available_qty",
    },
    "Item Price": {
        "on_update": "erpnext_custom.stock.publish_item_price_update",
        "on_trash": "erpnext_custom.stock.publish_item_price_update",
    },
    "Selling Settings": {
        "on_update": "erpnext_custom.stock.publish_selling_settings_update",
    },
}
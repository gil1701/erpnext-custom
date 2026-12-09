const STOCK_UPDATE_EVENT = "erpnext_custom_stock_qty_updated";

function refresh_available_qty(frm, item_code) {
    frappe.call({
        method: "erpnext_custom.stock.get_item_available_qty",
        args: { item_code: item_code },
    }).then((response) => {
        if (frm.doc.name !== item_code || response.message == null) {
            return;
        }

        frm.doc.custom_available_qty = response.message;
        frm.refresh_field("custom_available_qty");
    });
}

if (!frappe.erpnext_custom_stock_qty_listener) {
    frappe.realtime.on(STOCK_UPDATE_EVENT, (data) => {
        const frm = cur_frm;
        if (
            !frm ||
            frm.doctype !== "Item" ||
            !data ||
            !data.item_codes ||
            data.item_codes.indexOf(frm.doc.name) === -1
        ) {
            return;
        }

        refresh_available_qty(frm, frm.doc.name);
    });
    frappe.erpnext_custom_stock_qty_listener = true;
}
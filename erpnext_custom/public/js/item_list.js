(() => {
    const STOCK_UPDATE_EVENT = "erpnext_custom_stock_qty_updated";
    const SELLING_PRICE_UPDATE_EVENT = "erpnext_custom_selling_price_updated";

    if (!frappe.erpnext_custom_item_list_listener) {
        const refresh_item_list = (data) => {
            const listview = cur_list;
            if (
                !listview ||
                listview.doctype !== "Item" ||
                !data ||
                (!data.refresh_all && (!data.item_codes || !data.item_codes.length))
            ) {
                return;
            }

            listview.refresh();
        };

        frappe.realtime.on(STOCK_UPDATE_EVENT, refresh_item_list);
        frappe.realtime.on(SELLING_PRICE_UPDATE_EVENT, refresh_item_list);
        frappe.erpnext_custom_item_list_listener = true;
    }
})();